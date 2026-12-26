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
        doc = self.client.get("/api/draft/0").json()["doc"]
        citations = []
        ids = {}
        for i,s in enumerate(doc["sources"]):
            citations.append(dict(type="url_citation",start_index=i,end_index=i+1,url=s.pop("url")))
            s.pop("checked")
            ids[s["id"]] = s["id"] = f"S{i+1}"
        for scene in doc["scenes"]:
            scene["refs"] = [ids[r] for r in scene["refs"]]
        def response(text,annotations):
            return {"status":"completed","output":[{"type":"message","content":[
                {"type":"output_text","text":text,"annotations":annotations}]}]}
        self.post.return_value.status_code=200
        self.post.return_value.json.side_effect=[response("abcd",citations), response(json.dumps(doc),[])]
        r=self.generate()
        self.assertEqual(r.status_code,200,r.text[:100])
        self.assertEqual(self.post.call_count,2)
        self.assertEqual(self.post.call_args_list[0].kwargs["json"]["max_tool_calls"],3)
        self.assertEqual(self.client.get("/api/draft/1").json()["doc"],r.json()["doc"])
        self.assertEqual(len(self.client.get("/api/desk").json()["history"]),1)

    def test_missing_citations(self):
        with self.assertRaises(desk.HTTPException):
            desk.evidence([{"text":"No evidence"}])
