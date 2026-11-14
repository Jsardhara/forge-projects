"""End-to-end CLI behaviour on saved payloads: exit codes, text and JSON."""

import contextlib
import io
import json
import os
import tempfile
import unittest

import fixtures as fx
from xconfirm.cli import main

CORROBORATED_HITS = [
    fx.hn_hit("FAA halts flights nationwide in ground stop", "https://www.nbcnews.com/x", points=1450, object_id="1"),
]


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(argv)
    return code, out.getvalue()


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.hn = fx.write_json(
            self.tmp.name,
            "hn_front.json",
            fx.hn_payload(CORROBORATED_HITS + [
                fx.hn_hit("Kindle Colorsoft review roundup", "https://www.techcrunch.com/k", points=12, object_id="2"),
            ]),
        )
        self.feed = fx.write_text(self.tmp.name, "cnn.xml", fx.rss([{
            "title": "FAA halts flights nationwide in ground stop",
            "link": "https://www.cnn.com/2026/11/13/x",
            "pubDate": "Sat, 14 Nov 2026 03:00:00 +0000",
        }], channel_title="CNN"))

    def test_corroborated_run_exits_zero(self):
        code, out = run([self.hn, self.feed, "--run-date", "2026-11-14"])
        self.assertEqual(code, 0)
        self.assertIn("CORROBORATED", out)
        self.assertIn("2 outlets", out)

    def test_single_source_only_exits_one(self):
        only = fx.write_json(self.tmp.name, "solo.json", fx.hn_payload(CORROBORATED_HITS))
        code, out = run([only, "--run-date", "2026-11-14"])
        self.assertEqual(code, 1)
        self.assertIn("SINGLE_SOURCE", out)

    def test_stale_payload_exits_two(self):
        stale = fx.write_json(self.tmp.name, "stale.json", fx.hn_payload([
            fx.hn_hit("Old story about a thing", "https://a.com/x", created_at="2026-11-12T01:00:00Z")]))
        code, out = run([stale, "--run-date", "2026-11-14"])
        self.assertEqual(code, 2)
        self.assertIn("UNMEASURED", out)

    def test_json_is_valid_and_self_describing(self):
        code, out = run([self.hn, self.feed, "--run-date", "2026-11-14", "--json"])
        doc = json.loads(out)
        self.assertEqual(doc["exit_code"], code)
        self.assertEqual(doc["run_date"], "2026-11-14")
        self.assertEqual(doc["summary"]["CORROBORATED"], 1)
        self.assertTrue(doc["payloads"])
        cluster = [c for c in doc["clusters"] if c["state"] == "CORROBORATED"][0]
        self.assertEqual(cluster["outlets"], ["cnn.com", "nbcnews.com"])
        self.assertIn("items", cluster)
        self.assertEqual(cluster["max_points"], 1450)
        self.assertTrue(cluster["hot"])
        self.assertIn("links", cluster)

    def test_missing_payload_is_a_clean_error_not_a_traceback(self):
        code, out = run([self.hn, "/nope/missing.json", "--run-date", "2026-11-14"])
        self.assertEqual(code, 2)
        self.assertIn("missing.json", out)

    def test_wp_naive_dates_need_declared_offset(self):
        wp = fx.write_json(self.tmp.name, "tc.json", [
            fx.wp_post("FAA halts flights nationwide ground stop", "https://techcrunch.com/x")])
        code, out = run([wp, "--run-date", "2026-11-14"])
        self.assertEqual(code, 2)
        self.assertIn("naive", out.lower())
        code, out = run([wp, "--run-date", "2026-11-14", "--naive-offset", "-300"])
        self.assertEqual(code, 1)

    def test_regime_flags_are_reported(self):
        code, out = run([self.hn, self.feed, "--run-date", "2026-11-14", "--json",
                         "--min-shared", "3", "--hot-threshold", "100"])
        doc = json.loads(out)
        self.assertEqual(doc["config"]["min_shared"], 3)
        self.assertEqual(doc["config"]["hot_threshold"], 100)

    def test_no_payloads_is_a_usage_error(self):
        code, out = run([])
        self.assertEqual(code, 2)

    def test_quiet_suppresses_text_but_not_exit_code(self):
        code, out = run([self.hn, self.feed, "--run-date", "2026-11-14", "--quiet"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def test_text_report_names_provenance(self):
        code, out = run([self.hn, self.feed, "--run-date", "2026-11-14"])
        self.assertIn("hn_front.json", out)
        self.assertIn("cnn.xml", out)

    def test_the_same_story_in_two_payloads_is_counted_once(self):
        dup = fx.write_json(self.tmp.name, "hn_new.json", fx.hn_payload(CORROBORATED_HITS))
        code, out = run([self.hn, dup, "--run-date", "2026-11-14", "--json"])
        doc = json.loads(out)
        self.assertEqual(doc["summary"]["duplicates"], 1)
        # the feed copy of the same article is the SAME item: one outlet, not two
        self.assertEqual(doc["clusters"][0]["item_count"], 1)
        self.assertEqual(doc["summary"]["CORROBORATED"], 0)
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
