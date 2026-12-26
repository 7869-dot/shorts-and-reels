"""One AI Art production slot. CLI runs only against offline fixtures."""
import argparse
import hashlib
import json
import random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import yaml
from remote import CRITIC, parse_review, render_body, review_body, video_data

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "runtime"
OUTPUT_MICRO_USD = 12 * (2 * 1931 * 3 + 8688 * 15)


def connect(folder=RUNTIME):
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "studio.sqlite", timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY CHECK(id=1), stopped INTEGER);
    INSERT OR IGNORE INTO control VALUES(1,0);
    CREATE TABLE IF NOT EXISTS runs(day TEXT PRIMARY KEY, arm TEXT, state TEXT,
        winner TEXT, estimate INTEGER);
    CREATE TABLE IF NOT EXISTS steps(day TEXT, name TEXT, state TEXT, result TEXT,
        PRIMARY KEY(day,name));
    CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP,
        day TEXT, event TEXT);
    """)
    return db


def stopped(db):
    return db.execute("SELECT stopped FROM control WHERE id=1").fetchone()[0] != 0


def stop(db):
    db.execute("UPDATE control SET stopped=1")
    db.execute("INSERT INTO events(event) VALUES('global stop')")


def backup(db, folder):
    directory = folder / "backups"
    directory.mkdir(exist_ok=True)
    name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f.sqlite")
    target = directory / name
    copy = sqlite3.connect(target)
    try:
        db.backup(copy)
        if copy.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("backup failed integrity check")
    finally:
        copy.close()
    return target


def assign(index):
    block, offset = divmod(index, 5)
    slot = random.Random(f"art-v1-{block}").randrange(5)
    return "experiment" if offset == slot else "control"


def candidates(day, arm):
    cfg = yaml.safe_load((ROOT / "ai_art.yaml").read_text(encoding="utf8"))
    rng = random.Random(day)
    opening = cfg["openings"][int(arm == "experiment")]
    for title, scene in rng.sample(cfg["ideas"], 2):
        yield title, (f"{opening}. {scene}. Palette: {rng.choice(cfg['palettes'])}. "
                      "Original abstract art. Clear motion in first two seconds. "
                      "Seamless loop. Synchronized tactile ASMR sounds only. "
                      "No music, text, speech, logos, people or strobing.")


def step(db, day, name, work):
    if stopped(db):
        raise RuntimeError("stopped")
    db.execute("INSERT INTO steps VALUES(?,?,'started',NULL)", (day, name))
    result = work()
    db.execute("UPDATE steps SET state='done',result=? WHERE day=? AND name=?",
               (json.dumps(result), day, name))
    return result


def run(db, day, request, folder):
    db.execute("BEGIN IMMEDIATE")
    try:
        if stopped(db):
            raise RuntimeError("stopped")
        index = db.execute("SELECT count(*) FROM runs").fetchone()[0]
        arm = assign(index)
        db.execute("INSERT INTO runs VALUES(?,?,'running',NULL,?)",
                   (day, arm, OUTPUT_MICRO_USD))
        db.commit()
    except Exception:
        db.rollback()
        raise

    def evaluate(label, title, prompt, final=False):
        body = render_body(prompt, final)
        step(db, day, label + ".plan", lambda: body)
        def render():
            data = video_data(request("interactions", body))
            path = folder / f"{day}-{label}.fixture"
            with path.open("xb") as file:
                file.write(data)
            return {"sha256": hashlib.sha256(data).hexdigest(), "file": path.name}
        artifact = step(db, day, label + ".render", render)
        def review():
            data = (folder / artifact["file"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != artifact["sha256"]:
                raise ValueError("changed artifact")
            return parse_review(request(f"models/{CRITIC}:generateContent",
                                        review_body(title, data)))
        return step(db, day, label + ".review", review)

    try:
        ranked = [(evaluate(f"draft{i}", title, prompt), title, prompt)
                  for i, (title, prompt) in enumerate(candidates(day, arm))]
        score, title, prompt = max(ranked)
        state = "rejected"
        if score >= 85 and evaluate("final", title, prompt, True) >= 85:
            state = "dry_run_complete"
        if stopped(db):
            raise RuntimeError("stopped")
        db.execute("UPDATE runs SET state=?,winner=? WHERE day=?",
                   (state, title if state != "rejected" else None, day))
        return state
    except Exception as exc:
        db.execute("UPDATE runs SET state='quarantined' WHERE day=?", (day,))
        db.execute("INSERT INTO events(day,event) VALUES(?,?)", (day, type(exc).__name__))
        raise


class Fixture:
    """Simulated responses. Never contacts Google or produces playable video."""
    def __init__(self, scores=(79, 92, 89)):
        self.scores = iter(scores)
        self.requests = []

    def __call__(self, path, body):
        self.requests.append(path)
        if path == "interactions":
            import base64
            token = b"TESTftyp" + hashlib.sha256(json.dumps(body).encode()).digest()
            return {"status": "completed", "outputs": [
                {"type": "video", "data": base64.b64encode(token).decode()}]}
        result = {"score": next(self.scores), "safe": True, "matches": True}
        return {"candidates": [{"finishReason": "STOP", "content": {
            "parts": [{"text": json.dumps(result)}]}}]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["dry-run", "stop", "status", "backup"])
    args = parser.parse_args()
    db = connect()
    if args.operation == "stop":
        stop(db)
    elif args.operation == "backup":
        print(backup(db, RUNTIME))
    elif args.operation == "dry-run":
        day = datetime.now(timezone.utc).date().isoformat()
        if db.execute("SELECT 1 FROM runs WHERE day=?", (day,)).fetchone():
            print("Today's UTC slot already reserved. No repeat submission.")
        else:
            print(run(db, day, Fixture(), RUNTIME))
    print("Offline simulation only. Stopped:", stopped(db))
    for row in db.execute("SELECT * FROM runs ORDER BY day DESC LIMIT 5"):
        print(dict(row))
    db.close()
