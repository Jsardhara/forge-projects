"""CLI contract: exit codes, formats, and the coverage ledger surviving to the output."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout

from fixtures import clean_corpus, farm_corpus, tempdir, write_payload

from starcohort.cli import main


class TestExitCodes(unittest.TestCase):

    def setUp(self):
        self.dir = tempdir()
        self.farm = write_payload(self.dir, "farm.json", farm_corpus())
        self.clean = write_payload(self.dir, "clean.json", clean_corpus())

    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()

    def test_clean_corpus_exits_zero(self):
        code, out = self.run_cli([self.clean])
        self.assertEqual(code, 0)
        self.assertIn("CLEAR", out)

    def test_farm_corpus_fails_the_gate(self):
        code, out = self.run_cli([self.farm])
        self.assertEqual(code, 1)
        self.assertIn("FLAG", out)
        self.assertIn("SC-001", out)

    def test_unreadable_payload_exits_two(self):
        code, out = self.run_cli([os.path.join(self.dir, "missing.json")])
        self.assertEqual(code, 2)
        self.assertIn("could not measure", out.lower())

    def test_exit_two_outranks_exit_one(self):
        code, _ = self.run_cli([os.path.join(self.dir, "missing.json"),
                                "--prior", self.farm])
        self.assertEqual(code, 2)

    def test_fail_on_flag_lets_a_warn_only_corpus_pass(self):
        # 6 zero-fork rows (60% of a 10-row cohort, so SC-001 stays silent) sitting
        # on the corpus floor, band spanning the whole corpus (so SC-002 stays
        # silent). The only finding is SC-004 pinning -> WARN.
        items = []
        for i in range(6):
            items.append({"full_name": "t/%d" % i, "stargazers_count": 1200 + i * 60,
                          "forks_count": 0, "open_issues_count": 0,
                          "created_at": "2026-11-06T00:00:00Z"})
        for i in range(4):
            items.append({"full_name": "honest/%d" % i,
                          "stargazers_count": 1200 + i * 75, "forks_count": 3,
                          "open_issues_count": 1,
                          "created_at": "2026-11-06T00:00:00Z"})
        path = write_payload(self.dir, "warn.json", items)
        code, out = self.run_cli([path, "--fail-on", "FLAG"])
        self.assertEqual(code, 0)
        self.assertIn("WARN", out)
        code, _ = self.run_cli([path, "--fail-on", "WARN"])
        self.assertEqual(code, 1)


class TestJsonFormat(unittest.TestCase):

    def setUp(self):
        self.dir = tempdir()
        self.farm = write_payload(self.dir, "farm.json", farm_corpus())
        self.prior = write_payload(self.dir, "prior.json", farm_corpus()[:18])

    def report(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(argv)
        return json.loads(buf.getvalue())

    def test_json_is_valid_and_carries_the_verdict(self):
        doc = self.report([self.farm, "--format", "json"])
        self.assertEqual(doc["verdict"], "FLAG")
        self.assertEqual(doc["tool"], "starcohort")
        self.assertIn("findings", doc)

    def test_json_carries_the_coverage_ledger(self):
        doc = self.report([self.farm, "--prior", self.prior, "--format", "json"])
        cov = doc["coverage"]
        self.assertTrue(cov["prior_supplied"])
        self.assertEqual(cov["total"], 36)
        self.assertEqual(cov["unmeasurable"], 18)
        self.assertAlmostEqual(cov["unmeasurable_ratio"], 0.5, places=6)

    def test_json_marks_coverage_unknown_without_a_prior(self):
        doc = self.report([self.farm, "--format", "json"])
        self.assertFalse(doc["coverage"]["prior_supplied"])
        self.assertIsNone(doc["coverage"]["unmeasurable_ratio"])

    def test_json_lists_every_cohort_with_its_band(self):
        doc = self.report([self.farm, "--format", "json"])
        days = [c["day"] for c in doc["cohorts"]]
        self.assertEqual(days, sorted(days))
        first = [c for c in doc["cohorts"] if c["day"] == "2026-11-06"][0]
        self.assertEqual(first["size"], 30)
        self.assertEqual(first["core_size"], 26)
        self.assertTrue(first["pinned"])

    def test_json_records_the_source_path(self):
        doc = self.report([self.farm, "--format", "json"])
        self.assertEqual(doc["source"], os.path.abspath(self.farm))


class TestTextFormat(unittest.TestCase):

    def setUp(self):
        self.dir = tempdir()
        self.farm = write_payload(self.dir, "farm.json", farm_corpus())

    def test_text_names_the_pinned_count_as_a_lower_bound(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main([self.farm])
        out = buf.getvalue()
        self.assertIn(">=26", out)

    def test_text_states_the_coverage_ledger(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main([self.farm])
        self.assertIn("coverage:", buf.getvalue())

    def test_text_without_a_prior_says_so_rather_than_printing_zero(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main([self.farm])
        out = buf.getvalue()
        self.assertIn("no prior", out)

    def test_text_states_the_measured_ledger_when_a_prior_is_given(self):
        prior = write_payload(self.dir, "prior.json", farm_corpus()[:18])
        buf = io.StringIO()
        with redirect_stdout(buf):
            main([self.farm, "--prior", prior])
        out = buf.getvalue()
        self.assertIn("measurable 18/36", out)
        self.assertIn("unmeasurable 18/36", out)

    def test_text_prints_a_plain_count_when_the_cohort_is_not_pinned(self):
        items = [{"full_name": "t/%d" % i, "stargazers_count": 1200 + i * 60,
                  "forks_count": 0, "open_issues_count": 0,
                  "created_at": "2026-11-06T00:00:00Z"} for i in range(6)]
        items.append({"full_name": "floor/row", "stargazers_count": 100,
                      "forks_count": 9, "open_issues_count": 0,
                      "created_at": "2026-11-05T00:00:00Z"})
        path = write_payload(self.dir, "unpinned.json", items)
        buf = io.StringIO()
        with redirect_stdout(buf):
            main([path])
        out = buf.getvalue()
        self.assertIn("zero-fork 6", out)
        self.assertNotIn(">=6", out)

    def test_text_reports_rows_that_carry_no_creation_date(self):
        items = farm_corpus() + [{"full_name": "nodate/x", "stargazers_count": 1,
                                  "forks_count": 0, "open_issues_count": 0,
                                  "created_at": ""}]
        path = write_payload(self.dir, "undated.json", items)
        buf = io.StringIO()
        with redirect_stdout(buf):
            main([path])
        self.assertIn("carry no creation date", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
