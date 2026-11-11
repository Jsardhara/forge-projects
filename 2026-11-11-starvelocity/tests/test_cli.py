"""End-to-end behaviour of the command line.

Every test here drives `main(argv)` against files on disk and asserts on the exit
code, because the exit code is the contract a CI gate depends on: 2 means "I could
not measure this" and must never be flattened into 1 ("something is wrong") or 0
("all clear").
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from fixtures import (
    LATER_AT,
    PRIOR_AT,
    clean_pair,
    farm_pair,
    make_item,
    make_payload,
)

from starvelocity.cli import main


class CliCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="starvelocity-test-")
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for name in os.listdir(self.dir):
            os.unlink(os.path.join(self.dir, name))
        os.rmdir(self.dir)

    def write(self, name, payload):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
        return path

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def base_args(self, prior, later, *extra):
        return (self.write("prior.json", prior), self.write("later.json", later),
                "--old-at", PRIOR_AT, "--new-at", LATER_AT) + extra


class ExitCodeTest(CliCase):
    def test_clean_pair_exits_zero(self):
        code, out, _ = self.run_cli(*self.base_args(*clean_pair()))
        self.assertEqual(code, 0)
        self.assertIn("CLEAR", out)

    def test_farm_pair_exits_one_and_names_the_drip(self):
        code, out, _ = self.run_cli(*self.base_args(*farm_pair()))
        self.assertEqual(code, 1)
        self.assertIn("SV-001", out)
        self.assertIn("FLAG", out)
        self.assertIn("+292", out)

    def test_fail_on_never_exits_zero_on_a_dirty_pair(self):
        code, _, _ = self.run_cli(*self.base_args(*farm_pair(), "--fail-on", "never"))
        self.assertEqual(code, 0)

    def test_missing_timestamps_exit_two_and_name_the_flag(self):
        prior, later = farm_pair()
        code, _, err = self.run_cli(self.write("p.json", prior),
                                    self.write("l.json", later))
        self.assertEqual(code, 2)
        self.assertIn("--old-at", err)

    def test_reverse_timestamps_exit_two(self):
        code, _, err = self.run_cli(
            self.write("p.json", farm_pair()[0]), self.write("l.json", farm_pair()[1]),
            "--old-at", LATER_AT, "--new-at", PRIOR_AT)
        self.assertEqual(code, 2)
        self.assertIn("UNMEASURED", err)

    def test_short_interval_exits_two(self):
        code, _, err = self.run_cli(*self.base_args(*clean_pair()),
                                    "--old-at", "2026-11-11T05:30:00Z")
        self.assertEqual(code, 2)
        self.assertIn("interval", err)

    def test_insufficient_overlap_exits_two(self):
        prior = make_payload([make_item("a/1", 100), make_item("b/2", 200)])
        later = make_payload([make_item("a/1", 150), make_item("c/3", 260)])
        code, _, err = self.run_cli(*self.base_args(prior, later))
        self.assertEqual(code, 2)
        self.assertIn("overlap", err)

    def test_overlap_floor_can_be_lowered(self):
        prior = make_payload([make_item("a/1", 100), make_item("b/2", 200)])
        later = make_payload([make_item("a/1", 120, forks=2),
                              make_item("c/3", 260)])
        code, out, _ = self.run_cli(*self.base_args(prior, later, "--min-common", "1"))
        self.assertEqual(code, 0)
        self.assertIn("CLEAR", out)

    def test_missing_file_exits_two(self):
        code, _, err = self.run_cli(os.path.join(self.dir, "nope.json"),
                                    self.write("l.json", farm_pair()[1]),
                                    "--old-at", PRIOR_AT, "--new-at", LATER_AT)
        self.assertEqual(code, 2)
        self.assertIn("nope.json", err)

    def test_bad_json_exits_two(self):
        path = os.path.join(self.dir, "broken.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{not json")
        code, _, err = self.run_cli(path, self.write("l.json", farm_pair()[1]),
                                    "--old-at", PRIOR_AT, "--new-at", LATER_AT)
        self.assertEqual(code, 2)
        self.assertIn("broken.json", err)

    def test_wrong_shape_exits_two(self):
        code, _, err = self.run_cli(self.write("p.json", {"message": "rate limited"}),
                                    self.write("l.json", farm_pair()[1]),
                                    "--old-at", PRIOR_AT, "--new-at", LATER_AT)
        self.assertEqual(code, 2)
        self.assertIn("items", err)


class ReportTest(CliCase):
    def test_json_report_is_machine_readable(self):
        code, out, _ = self.run_cli(*self.base_args(*farm_pair(), "--format", "json"))
        self.assertEqual(code, 1)
        report = json.loads(out)
        self.assertEqual(report["verdict"], "FLAG")
        self.assertEqual(report["summary"]["counts"]["FLAG"], 5)
        self.assertEqual(len(report["summary"]["flagged_repos"]), 4)
        self.assertAlmostEqual(report["pair"]["interval_hours"], 24.0)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("SV-001", codes)
        self.assertIn("SV-005", codes)

    def test_json_records_churn_and_interval_provenance(self):
        prior = make_payload([make_item("a/1", 100), make_item("old/x", 900)])
        later = make_payload([make_item("a/1", 150, forks=2),
                              make_item("new/y", 900)])
        code, out, _ = self.run_cli(*self.base_args(prior, later, "--format", "json",
                                                   "--min-common", "1"))
        report = json.loads(out)
        self.assertEqual(report["pair"]["only_prior"], ["old/x"])
        self.assertEqual(report["pair"]["only_later"], ["new/y"])
        self.assertEqual(report["pair"]["timestamp_source"], "cli")

    def test_text_report_shows_per_repo_deltas(self):
        code, out, _ = self.run_cli(*self.base_args(*farm_pair()))
        self.assertIn("+292", out)
        self.assertIn("hacker/drip-a", out)
        self.assertIn("per day", out)

    def test_quiet_flag_suppresses_the_table_but_not_the_verdict(self):
        code, out, _ = self.run_cli(*self.base_args(*farm_pair(), "--quiet"))
        self.assertEqual(code, 1)
        self.assertIn("FLAG", out)
        self.assertNotIn("per day", out)


if __name__ == "__main__":
    unittest.main()