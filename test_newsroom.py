import json
import unittest
from datetime import date, timedelta
from unittest.mock import patch
import newsroom as n


class DeskTests(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((n.ROOT / "pilot.json").read_text(encoding="utf8"))
        self.today = date(2026, 12, 26)

    def test_pilot(self):
        text = n.compile_pack(self.doc, self.today)
        self.assertEqual(text, (n.ROOT / "pilot.md").read_text(encoding="utf8"))
        self.assertIn("08:27", text)

    def test_costs(self):
        def dollars(rate, seconds):
            return round(rate * 12 * seconds / 1_000_000, 2)
        self.assertEqual([dollars(r, 480) for r in (8688,5792,1931)], [50.04,33.36,11.12])
        self.assertEqual([dollars(8688,s) for s in (45,120,180)], [4.69,12.51,18.77])

    def test_missing_source(self):
        self.doc["scenes"][0]["refs"] = ["missing"]
        with self.assertRaises(ValueError):
            n.compile_pack(self.doc, self.today)

    def test_length(self):
        self.doc["scenes"][0]["voice"] = "Brief."
        with self.assertRaises(ValueError):
            n.compile_pack(self.doc, self.today)

    def test_old_evidence(self):
        self.assertIn("Recheck A", n.compile_pack(self.doc, self.today + timedelta(days=8)))

    def test_future_source(self):
        with self.assertRaises(ValueError):
            n.compile_pack(self.doc, self.today - timedelta(days=1))

    def test_feed(self):
        sample = b"<rss><channel><item><title>AI lab</title><link>https://example.org</link><pubDate>Fri, 25 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"
        self.assertEqual(len(list(n.headlines(sample, self.today))), 1)
        self.assertFalse(list(n.headlines(sample, self.today + timedelta(days=20))))

    def test_offline(self):
        with patch("newsroom.fetch", side_effect=TimeoutError):
            text, count = n.research("", self.today)
            self.assertEqual(count, 0)
            self.assertIn("Unavailable", text)

    def test_writer(self):
        self.assertIn("AI chips", n.brief("AI chips"))
