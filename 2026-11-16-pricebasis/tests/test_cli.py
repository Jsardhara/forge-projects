"""CLI: exit codes that a cron job can branch on."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest

import fixtures
from pricebasis.cli import run


class CliCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="pb-cli-")

    def sheet_path(self, filename, rows, **kw):
        return fixtures.write_json(self.dir, filename, fixtures.sheet(rows, **kw))

    def invoke(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = run(argv)
        return code, out.getvalue(), err.getvalue()


class TestCompare(CliCase):
    def test_an_unchanged_sheet_exits_zero(self):
        rows = [fixtures.row("m1", input=3e-06, output=1.5e-05)]
        old = self.sheet_path("old.json", rows)
        new = self.sheet_path("new.json", rows)
        code, out, _ = self.invoke(["compare", "--old", old, "--new", new])
        self.assertEqual(code, 0)
        self.assertIn("CLEAR", out)

    def test_a_price_change_exits_one_and_names_the_rule(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=3.0)])
        new = self.sheet_path("new.json", [fixtures.row("m1", input=1.5)])
        code, out, _ = self.invoke(["compare", "--old", old, "--new", new])
        self.assertEqual(code, 1)
        self.assertIn("PB-002", out)

    def test_a_unit_switch_alone_does_not_alert(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=0.015)],
                              unit="per_1k_tokens")
        new = self.sheet_path("new.json", [fixtures.row("m1", input=15.0)],
                              unit="per_1m_tokens")
        code, out, _ = self.invoke(["compare", "--old", old, "--new", new])
        self.assertEqual(code, 0)
        self.assertIn("CLEAR", out)

    def test_a_missing_file_exits_two_and_names_the_path(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=3.0)])
        missing = os.path.join(self.dir, "gone.json")
        code, _, err = self.invoke(["compare", "--old", old, "--new", missing])
        self.assertEqual(code, 2)
        self.assertIn(missing, err)

    def test_two_different_sheets_exit_two_and_suggest_the_flag(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=3.0)], name="a")
        new = self.sheet_path("new.json", [fixtures.row("m1", input=3.0)], name="b")
        code, _, err = self.invoke(["compare", "--old", old, "--new", new])
        self.assertEqual(code, 2)
        self.assertIn("--sheet-name", err)

    def test_sheet_name_stamps_both_sides(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=3.0)], name="a")
        new = self.sheet_path("new.json", [fixtures.row("m1", input=1.5)], name="b")
        code, _, _ = self.invoke(["compare", "--old", old, "--new", new,
                                  "--sheet-name", "vendor"])
        self.assertEqual(code, 1)

    def test_json_output_is_parseable_and_complete(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=3.0)])
        new = self.sheet_path("new.json", [fixtures.row("m1", input=1.5)])
        code, out, _ = self.invoke(["compare", "--old", old, "--new", new,
                                    "--format", "json"])
        payload = json.loads(out)
        self.assertEqual(code, 1)
        for key in ("sheet", "old_fetched_at", "new_fetched_at", "summary",
                    "rows", "findings", "verdict"):
            self.assertIn(key, payload)
        self.assertEqual(payload["verdict"]["exit_code"], 1)

    def test_the_workload_flag_puts_a_cost_per_task_in_the_output(self):
        old = self.sheet_path("old.json", [
            fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0)])
        new = self.sheet_path("new.json", [
            fixtures.row("m1", input=3.0, cached_input=0.15, output=15.0)])
        code, out, _ = self.invoke([
            "compare", "--old", old, "--new", new,
            "--workload", "input=20000,cached_input=80000,output=8000",
        ])
        self.assertEqual(code, 1)
        self.assertIn("per task", out)
        self.assertIn("0.2040", out)

    def test_a_malformed_workload_spec_exits_two(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=3.0)])
        new = self.sheet_path("new.json", [fixtures.row("m1", input=3.0)])
        code, _, err = self.invoke(["compare", "--old", old, "--new", new,
                                    "--workload", "input=lots"])
        self.assertEqual(code, 2)
        self.assertIn("workload", err)

    def test_the_changelog_flag_writes_one_event(self):
        old = self.sheet_path("old.json", [fixtures.row("m1", input=3.0)])
        new = self.sheet_path("new.json", [fixtures.row("m1", input=1.5)])
        log = os.path.join(self.dir, "log.jsonl")
        code, out, _ = self.invoke(["compare", "--old", old, "--new", new,
                                    "--changelog", log, "--date", "2026-11-16"])
        self.assertEqual(code, 1)
        self.assertIn("changelog: 1 appended", out)
        with open(log, encoding="utf-8") as handle:
            self.assertEqual(len(handle.read().splitlines()), 1)

    def test_the_alias_flag_makes_a_rename_continuous(self):
        old = self.sheet_path("old.json", [fixtures.row("fable-5", input=3.0)])
        new = self.sheet_path("new.json", [fixtures.row("gpt-5.6-sol", input=3.0)])
        code, out, _ = self.invoke(["compare", "--old", old, "--new", new,
                                    "--alias", "fable-5=gpt-5.6-sol"])
        self.assertEqual(code, 1)
        self.assertIn("PB-006", out)
        self.assertNotIn("PB-004", out)


class TestNormalize(CliCase):
    def test_text_output_has_one_row_per_model(self):
        path = self.sheet_path("s.json", [
            fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0),
            fixtures.row("m2", input=1.0, output=4.0),
        ])
        code, out, _ = self.invoke(["normalize", "--sheet", path])
        self.assertEqual(code, 0)
        self.assertIn("USD/1M", out)
        self.assertIn("3.0000", out)
        self.assertIn("0.3000", out)

    def test_json_output_carries_the_normalized_values(self):
        path = self.sheet_path("s.json", [fixtures.row("m1", input=0.003)],
                               unit="per_1k_tokens")
        code, out, _ = self.invoke(["normalize", "--sheet", path, "--format", "json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["rows"][0]["usd_per_1m"]["input"], 3.0)
        self.assertEqual(payload["rows"][0]["declared_unit"], "per_1k_tokens")

    def test_an_unmeasurable_row_exits_two(self):
        path = self.sheet_path("s.json", [fixtures.row("m1", input=3.0)], unit=None)
        code, out, _ = self.invoke(["normalize", "--sheet", path])
        self.assertEqual(code, 2)
        self.assertIn("UNMEASURED", out)

    def test_a_litellm_payload_is_detected_and_normalized(self):
        path = fixtures.write_json(self.dir, "l.json", {
            "openai/gpt-x": fixtures.litellm_entry(provider="openai", input=2.5e-06),
        })
        code, out, _ = self.invoke(["normalize", "--sheet", path, "--format", "json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["rows"][0]["usd_per_1m"]["input"], 2.5)


class TestUsage(unittest.TestCase):
    def test_no_subcommand_is_a_usage_error(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = run([])
        self.assertEqual(code, 2)

    def test_an_unknown_subcommand_is_a_usage_error(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = run(["frobnicate"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
