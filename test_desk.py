import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

import desk


class Studio(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(dir=desk.ROOT)
        self.addCleanup(t.cleanup)
        self.enterContext(patch.object(desk, "OUT", Path(t.name)))
        self.enterContext(patch.object(desk, "KEY", "test-key"))
        self.links = self.enterContext(patch("desk.discover",return_value={"S1":"https://example.com","S2":"https://example.org"}))
        self.post = self.enterContext(patch("desk.httpx.post"))
        self.client = self.enterContext(TestClient(desk.app, base_url=desk.ORIGIN))
        self.topic = {"topic": "The price of AI video", "approved": True}

    def generate(self):
        return self.client.post("/api/write", json=self.topic, headers={"Origin":desk.ORIGIN})

    def test_preview(self):
        for page in ("/", "/api/desk", "/assets/desk.css", "/assets/desk.js", "/api/draft/0"):
            r = self.client.get(page)
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("test-key", r.text)
        self.assertEqual(self.client.get("/assets/desk.py").status_code, 404)
        self.post.assert_not_called()

    def test_approval(self):
        self.assertEqual(self.client.post("/api/write",json=self.topic).status_code,403)
        self.topic["approved"] = False
        self.assertEqual(self.generate().status_code,403)
        self.post.assert_not_called()

    def test_no_key(self):
        with patch.object(desk, "KEY", ""):
            self.assertEqual(self.generate().status_code,409)
        self.post.assert_not_called()

    def test_limit(self):
        with patch.object(desk, "CAP", 0):
            self.assertEqual(self.generate().status_code,429)
        self.post.assert_not_called()

    def test_api_error(self):
        self.post.return_value.status_code = 401
        self.assertEqual(self.generate().status_code,502)
        self.assertEqual(self.post.call_count,1)
        self.assertEqual(self.client.get("/api/desk").json()["remaining"],39)

    def test_untrusted_link(self):
        for link in ("file:///keys", "http://example.org", "https://127.0.0.1/",
                     "https://x@example.org", "javascript:alert(1)"):
            self.assertFalse(desk.valid_url(link))

    def test_generation(self):
        self.enterContext(patch.object(desk,"TEMPORARY",True))
        self.assertTrue(self.client.get("/api/desk").json()["temporary"])
        self.assertEqual(self.generate().status_code,403)
        self.post.assert_not_called()
        self.topic["free_project_confirmed"]=True
        doc = self.client.get("/api/draft/0").json()["doc"]
        citations = []
        ids = {}
        for i,s in enumerate(doc["sources"]):
            url = s.pop("url")
            self.links.return_value[f"S{i+1}"]=url
            citations.append(dict(urlRetrievalStatus="URL_RETRIEVAL_STATUS_SUCCESS",retrievedUrl=url))
            s.pop("checked")
            ids[s["id"]] = s["id"] = f"S{i+1}"
        for scene in doc["scenes"]:
            scene["refs"] = [ids[r] for r in scene["refs"]]
        def response(text,annotations):
            return {"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":text}]},
                     "urlContextMetadata":{"urlMetadata":annotations}}]}
        self.post.return_value.status_code=200
        self.post.return_value.json.side_effect=[response("abcd",citations), response(json.dumps(doc),[])]
        r=self.generate()
        self.assertEqual(r.status_code,200,r.text[:100])
        self.assertEqual(self.post.call_count,2)
        first, second = self.post.call_args_list
        self.assertIn("gemini-3.5-flash-lite:generateContent",first.args[0])
        self.assertEqual(first.kwargs["headers"]["x-goog-api-key"], "test-key")
        self.assertNotIn("test-key",str(first.kwargs["json"]))
        self.assertNotIn("tools",second.kwargs["json"])
        self.assertIn("responseJsonSchema",second.kwargs["json"]["generationConfig"])
        self.assertEqual(self.post.call_args_list[0].kwargs["json"]["tools"],[{"url_context":{}}])
        self.assertEqual(self.client.get("/api/draft/1").json()["doc"],r.json()["doc"])
        self.assertEqual(len(self.client.get("/api/desk").json()["history"]),1)

    def test_missing_citations(self):
        with self.assertRaises(desk.HTTPException):
            desk.evidence({}, {})

    def test_rejected_articles(self):
        links=self.links.return_value
        meta=[{"retrievedUrl":links["S1"],"urlRetrievalStatus":"URL_RETRIEVAL_STATUS_SUCCESS"},
              {"retrievedUrl":links["S2"],"urlRetrievalStatus":"URL_RETRIEVAL_STATUS_PAYWALL"},
              {"retrievedUrl":"https://other.org","urlRetrievalStatus":"URL_RETRIEVAL_STATUS_SUCCESS"}]
        with self.assertRaises(desk.HTTPException):
            desk.evidence({"urlContextMetadata":{"urlMetadata":meta}},links)

    def test_no_search_results_no_model_calls(self):
        self.links.return_value={}
        self.assertEqual(self.generate().status_code,422)
        self.post.assert_not_called()

    def test_block_key_as_topic(self):
        self.topic["topic"]="AIza"+"X"*30
        self.assertEqual(self.generate().status_code,422)
        self.links.assert_not_called()
        self.post.assert_not_called()
