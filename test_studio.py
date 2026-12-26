import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import studio
import remote


class TestStudio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=studio.ROOT)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = studio.connect(self.root)
        self.addCleanup(self.db.close)
        self.day = "2026-12-26"
        guard = patch("remote.HTTPSConnection", side_effect=AssertionError("network"))
        guard.start()
        self.addCleanup(guard.stop)

    def execute(self, request):
        return studio.run(self.db, self.day, request, self.root)

    def test_tournament(self):
        fixture = studio.Fixture()
        self.assertEqual(self.execute(fixture), "dry_run_complete")
        self.assertEqual(fixture.requests.count("interactions"), 3)
        plans = dict(self.db.execute("SELECT name,result FROM steps WHERE name LIKE '%.plan'"))
        import json
        final = json.loads(plans["final.plan"])
        self.assertEqual(final["input"], json.loads(plans["draft1.plan"])["input"])
        self.assertEqual(final["response_format"], {"type": "video", "aspect_ratio": "9:16",
                                                     "resolution": "1080p", "duration": "15s"})
        self.assertEqual(studio.OUTPUT_MICRO_USD, 1702872)

    def test_duplicate(self):
        self.execute(studio.Fixture())
        second = studio.Fixture()
        with self.assertRaises(sqlite3.IntegrityError):
            self.execute(second)
        self.assertFalse(second.requests)

    def test_no_winner(self):
        fixture = studio.Fixture([84, 70])
        self.assertEqual(self.execute(fixture), "rejected")
        self.assertEqual(len(fixture.requests), 4)

    def test_final_rejected(self):
        self.assertEqual(self.execute(studio.Fixture([85, 90, 84])), "rejected")

    def test_interruption(self):
        def interrupt(*args):
            studio.stop(self.db)
            return studio.Fixture()(*args)
        with self.assertRaisesRegex(RuntimeError, "stopped"):
            self.execute(interrupt)
        other = studio.connect(self.root)
        self.addCleanup(other.close)
        self.assertTrue(studio.stopped(other))
        self.assertEqual(other.execute("SELECT count(*) FROM steps").fetchone()[0], 2)

    def test_timeout_quarantined(self):
        def timeout(*args):
            raise TimeoutError("private")
        with self.assertRaises(TimeoutError):
            self.execute(timeout)
        self.assertEqual(self.db.execute("SELECT state FROM runs").fetchone()[0], "quarantined")
        self.assertNotIn("private", "".join(self.db.iterdump()))
        other = studio.connect(self.root)
        self.addCleanup(other.close)
        with self.assertRaises(sqlite3.IntegrityError):
            studio.run(other, self.day, studio.Fixture(), self.root)

    def test_invalid_media(self):
        with self.assertRaises(ValueError):
            remote.video_data({"status": "completed", "outputs": []})

    def test_experiment_split(self):
        for i in range(0, 100, 5):
            self.assertEqual([studio.assign(x) for x in range(i, i+5)].count("experiment"), 1)

    def test_reject_invented_score(self):
        with self.assertRaises(ValueError):
            self.execute(studio.Fixture([101]))

    def test_dashboard(self):
        from fastapi.testclient import TestClient
        from dashboard import create_app
        url = "http://127.0.0.1:8000"
        with TestClient(create_app(self.root), base_url=url) as client:
            self.assertIn("Stop all runs", client.get("/").text)
            self.assertFalse(client.get("/api/status").json()["stopped"])
            self.assertEqual(client.post("/api/stop").status_code, 403)
            headers = {"origin": url, "x-views": "stop"}
            self.assertEqual(client.post("/api/stop", headers=headers).status_code, 200)
            self.assertTrue(client.get("/api/status").json()["stopped"])

    def test_backup(self):
        self.execute(studio.Fixture())
        studio.stop(self.db)
        copy = sqlite3.connect(studio.backup(self.db, self.root))
        self.addCleanup(copy.close)
        self.assertTrue(studio.stopped(copy))
        self.assertEqual(copy.execute("SELECT count(*) FROM runs").fetchone()[0], 1)
