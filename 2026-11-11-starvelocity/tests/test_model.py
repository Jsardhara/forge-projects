"""Snapshot parsing and timestamp handling.

The rule under test throughout: an absent measurement is `None`, never `0`. A repo
whose star count was not returned must never be scored as an unpopular one, and a
payload whose shape is wrong must raise, never read as an empty (clean) corpus.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from fixtures import make_item, make_payload

from starvelocity.model import (
    ParseError,
    TimestampError,
    load_snapshot,
    parse_payload,
    parse_timestamp,
)


class ParsePayloadTest(unittest.TestCase):
    def test_reads_fields_off_a_search_result(self):
        snap = parse_payload(make_payload([
            make_item("owner/name", 773, forks=0, issues=2, created="2026-11-06",
                      description="pre-activated installer", topics=("crack",)),
        ]))
        self.assertEqual(len(snap.repos), 1)
        repo = snap.repos[0]
        self.assertEqual(repo.full_name, "owner/name")
        self.assertEqual(repo.stars, 773)
        self.assertEqual(repo.forks, 0)
        self.assertEqual(repo.open_issues, 2)
        self.assertEqual(repo.created, "2026-11-06")
        self.assertEqual(repo.topics, ("crack",))
        self.assertEqual(repo.owner, "owner")

    def test_missing_star_count_is_none_not_zero(self):
        item = make_item("owner/blank", 0)
        del item["stargazers_count"]
        repo = parse_payload(make_payload([item])).repos[0]
        self.assertIsNone(repo.stars)

    def test_boolean_star_count_is_not_an_int(self):
        item = make_item("owner/odd", 0)
        item["stargazers_count"] = True
        self.assertIsNone(parse_payload(make_payload([item])).repos[0].stars)

    def test_created_is_truncated_to_a_day(self):
        item = make_item("owner/when", 10)
        item["created_at"] = "2026-11-06T12:34:56Z"
        self.assertEqual(parse_payload(make_payload([item])).repos[0].created,
                         "2026-11-06")

    def test_skips_non_dict_items_without_hiding_them(self):
        payload = make_payload([make_item("a/b", 1), "not a repo", None])
        snap = parse_payload(payload)
        self.assertEqual(len(snap.repos), 1)
        self.assertEqual(snap.skipped, 2)

    def test_skips_items_with_no_full_name(self):
        item = make_item("a/b", 1)
        item["full_name"] = ""
        snap = parse_payload(make_payload([item]))
        self.assertEqual(snap.repos, ())
        self.assertEqual(snap.skipped, 1)

    def test_missing_optional_objects_do_not_raise(self):
        item = make_item("a/b", 1)
        item.pop("owner")
        item.pop("license")
        item.pop("topics")
        repo = parse_payload(make_payload([item])).repos[0]
        self.assertEqual(repo.owner, "")
        self.assertEqual(repo.license_spdx, "")
        self.assertEqual(repo.topics, ())

    def test_total_count_and_incomplete_are_carried(self):
        snap = parse_payload(make_payload([], total_count=1910417, incomplete=True))
        self.assertEqual(snap.total_count, 1910417)
        self.assertTrue(snap.incomplete)

    def test_not_a_dict_raises(self):
        with self.assertRaises(ParseError):
            parse_payload([make_item("a/b", 1)])

    def test_no_items_list_raises(self):
        with self.assertRaises(ParseError):
            parse_payload({"total_count": 5, "message": "rate limited"})

    def test_items_not_a_list_raises(self):
        with self.assertRaises(ParseError):
            parse_payload({"items": {"0": make_item("a/b", 1)}})

    def test_snapshot_records_its_source(self):
        snap = parse_payload(make_payload([]), source="/tmp/x.json")
        self.assertEqual(snap.source, "/tmp/x.json")


class LoadSnapshotTest(unittest.TestCase):
    def _write(self, text):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8")
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_loads_a_real_file(self):
        path = self._write(json.dumps(make_payload([make_item("a/b", 42)])))
        snap = load_snapshot(path)
        self.assertEqual(snap.repos[0].stars, 42)
        self.assertEqual(snap.source, path)

    def test_bad_json_raises_parse_error_not_json_error(self):
        path = self._write("{not json")
        with self.assertRaises(ParseError):
            load_snapshot(path)

    def test_missing_file_raises_parse_error(self):
        with self.assertRaises(ParseError):
            load_snapshot("/nonexistent/definitely/not/here.json")

    def test_wrong_shape_raises_parse_error(self):
        path = self._write(json.dumps({"message": "API rate limit exceeded"}))
        with self.assertRaises(ParseError):
            load_snapshot(path)


class TimestampTest(unittest.TestCase):
    def test_parses_zulu_iso(self):
        self.assertEqual(parse_timestamp("2026-11-11T05:36:00Z").hour, 5)

    def test_parses_explicit_offset(self):
        self.assertEqual(parse_timestamp("2026-11-11T05:36:00+00:00").hour, 5)

    def test_parses_seconds_omitted(self):
        self.assertEqual(parse_timestamp("2026-11-11T05:36Z").minute, 36)

    def test_rejects_a_bare_date(self):
        # A bare date cannot establish an interval; guessing midnight would
        # silently shift every per-day figure by up to 24 h.
        with self.assertRaises(TimestampError):
            parse_timestamp("2026-11-11")

    def test_rejects_prose(self):
        with self.assertRaises(TimestampError):
            parse_timestamp("yesterday")

    def test_rejects_empty(self):
        with self.assertRaises(TimestampError):
            parse_timestamp("")


if __name__ == "__main__":
    unittest.main()