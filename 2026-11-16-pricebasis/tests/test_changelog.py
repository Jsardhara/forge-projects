"""The changelog: a dated event, written once."""

from __future__ import annotations

import json
import os
import tempfile
import unittest

import fixtures
from pricebasis.changelog import ChangelogError, append_changelog, read_changelog
from pricebasis.diff import compare
from pricebasis.sheet import load_native


def snap(rows, **kw):
    return load_native(fixtures.sheet(rows, **kw))


class TestAppend(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="pb-log-")
        self.path = os.path.join(self.dir, "prices.jsonl")

    def test_one_event_per_changed_token_class(self):
        result = compare(
            snap([fixtures.row("m1", input=3.0, output=15.0)]),
            snap([fixtures.row("m1", input=1.5, output=7.5)]),
        )
        written = append_changelog(self.path, "2026-11-16", result)
        self.assertEqual(written, 2)
        events = read_changelog(self.path)
        self.assertEqual([e["token_class"] for e in events], ["input", "output"])
        self.assertEqual(events[0]["old_usd_per_1m"], 3.0)
        self.assertEqual(events[0]["new_usd_per_1m"], 1.5)
        self.assertEqual(events[0]["date"], "2026-11-16")
        self.assertEqual(events[0]["kind"], "CHANGED")

    def test_a_retired_model_is_one_row_level_event(self):
        result = compare(snap([fixtures.row("m1", input=3.0), fixtures.row("m2", input=1.0)]),
                         snap([fixtures.row("m1", input=3.0)]))
        self.assertEqual(append_changelog(self.path, "2026-11-16", result), 1)
        event = read_changelog(self.path)[0]
        self.assertEqual(event["kind"], "RETIRED")
        self.assertEqual(event["model"], "m2")
        self.assertIsNone(event["token_class"])

    def test_a_rebase_is_one_event_with_no_numbers(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=6.0, tier="above:200000")]))
        self.assertEqual(append_changelog(self.path, "2026-11-16", result), 1)
        event = read_changelog(self.path)[0]
        self.assertEqual(event["kind"], "REBASED")
        self.assertIsNone(event["new_usd_per_1m"])
        self.assertIsNone(event["pct"])

    def test_a_rename_records_the_previous_id(self):
        result = compare(snap([fixtures.row("fable-5", input=3.0)]),
                         snap([fixtures.row("gpt-5.6-sol", input=3.0)]),
                         aliases={"fable-5": "gpt-5.6-sol"})
        append_changelog(self.path, "2026-11-16", result)
        event = read_changelog(self.path)[0]
        self.assertEqual(event["kind"], "RENAMED")
        self.assertEqual(event["old_model"], "fable-5")
        self.assertEqual(event["model"], "gpt-5.6-sol")

    def test_an_unchanged_sheet_writes_nothing(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=3.0)]))
        self.assertEqual(append_changelog(self.path, "2026-11-16", result), 0)
        self.assertFalse(os.path.exists(self.path))

    def test_running_the_same_diff_twice_appends_nothing_the_second_time(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=1.5)])
        first = append_changelog(self.path, "2026-11-16", compare(old, new))
        with open(self.path, "rb") as handle:
            before = handle.read()
        second = append_changelog(self.path, "2026-11-16", compare(old, new))
        with open(self.path, "rb") as handle:
            after = handle.read()
        self.assertEqual((first, second), (1, 0))
        self.assertEqual(before, after)

    def test_a_repeat_reports_how_many_were_already_present(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=1.5)])
        append_changelog(self.path, "2026-11-16", compare(old, new))
        self.assertEqual(append_changelog(self.path, "2026-11-16", compare(old, new)), 0)

    def test_a_different_day_is_a_separate_event(self):
        old = snap([fixtures.row("m1", input=3.0)])
        new = snap([fixtures.row("m1", input=1.5)])
        append_changelog(self.path, "2026-11-16", compare(old, new))
        self.assertEqual(append_changelog(self.path, "2026-11-17", compare(old, new)), 1)

    def test_events_are_one_json_object_per_line(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=1.5)]))
        append_changelog(self.path, "2026-11-16", result)
        with open(self.path, encoding="utf-8") as handle:
            lines = [line for line in handle.read().splitlines() if line.strip()]
        self.assertEqual(len(lines), 1)
        self.assertIsInstance(json.loads(lines[0]), dict)


class TestRead(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="pb-log2-")
        self.path = os.path.join(self.dir, "prices.jsonl")

    def test_a_missing_file_reads_as_empty(self):
        self.assertEqual(read_changelog(self.path), [])

    def test_blank_lines_are_skipped(self):
        fixtures.write_text(self.dir, "prices.jsonl", '{"a": 1}\n\n   \n{"a": 2}\n')
        self.assertEqual(len(read_changelog(self.path)), 2)

    def test_a_malformed_line_names_its_line_number(self):
        fixtures.write_text(self.dir, "prices.jsonl", '{"a": 1}\n{oops\n')
        with self.assertRaises(ChangelogError) as caught:
            read_changelog(self.path)
        self.assertIn("line 2", str(caught.exception))

    def test_a_non_object_line_is_refused(self):
        fixtures.write_text(self.dir, "prices.jsonl", "[1, 2]\n")
        with self.assertRaises(ChangelogError):
            read_changelog(self.path)


if __name__ == "__main__":
    unittest.main()
