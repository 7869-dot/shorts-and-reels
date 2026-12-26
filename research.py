"""Source discovery for Gemini URL Context. No requests to arbitrary user hosts."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
import re
from urllib.parse import urlsplit
from xml.etree.ElementTree import ParseError

import httpx

from newsroom import FEEDS, headlines, fetch

STOP = set("a about an and are as at big can companies do does for from how i in is it its "
           "latest make me new of on or our script state tech the their this to video "
           "what when where which who why will with would write you your".split())


def valid_url(url):
    try:
        p = urlsplit(url)
        return (p.scheme == "https" and p.username is None and p.port in (None,443)
                and bool(re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", p.hostname or ""))
                and not p.hostname.endswith((".local",".internal",".localhost"))
                and len(url) < 650 and not any(c.isspace() or c == "\\" for c in url))
    except (ValueError, AttributeError):
        return False


def search(query, day):
    start = datetime.combine(day-timedelta(days=120),datetime.min.time(),timezone.utc)
    try:
        r = httpx.get("https://hn.algolia.com/api/v1/search_by_date", params={
            "query":query,"tags":"story","hitsPerPage":30,"restrictSearchableAttributes":"title",
            "numericFilters":f"created_at_i>{int(start.timestamp())}"}, timeout=10)
        r.raise_for_status()
        return [(h["created_at"][:10],h["title"],h["url"]) for h in r.json()["hits"]
                if h.get("url") and h.get("title")]
    except (httpx.HTTPError,ValueError,KeyError,TypeError):
        return []


def feed(url, day):
    try:
        return list(headlines(fetch(url), day))
    except (OSError, ValueError, ParseError):
        return []


def discover(topic, day):
    words = list(dict.fromkeys(w for w in re.findall(r"[a-z0-9]+",topic.lower())
                               if w not in STOP and len(w)>1))
    if not words:
        return {}
    terms = [" ".join(words[:4]), " ".join(words[:2]), words[0]]
    if len(words)>2:
        terms.append(words[-1])
    with ThreadPoolExecutor(max_workers=7) as pool:
        tasks = [pool.submit(search,q,day) for q in dict.fromkeys(terms)]
        tasks += [pool.submit(feed,url,day) for url in FEEDS.values()]
    ranked = []
    for task in tasks:
        for published,title,url in task.result():
            if not valid_url(url) or published > day.isoformat():
                continue
            tokens = set(re.findall(r"[a-z0-9]+",title.lower()))
            score = sum(1 for w in words if w in tokens or w.rstrip("s") in tokens)
            if score:
                ranked.append((score,published,url))
    seen = set()
    links = {}
    for _,_,url in sorted(ranked,reverse=True):
        host = urlsplit(url).hostname.removeprefix("www.")
        if host not in seen:
            seen.add(host)
            links[f"S{len(links)+1}"] = url
        if len(links)==6:
            break
    return links
