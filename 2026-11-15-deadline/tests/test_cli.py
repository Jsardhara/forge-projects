import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from deadline import cli

import fixtures


def write(text, suffix=".ics"):
    handle = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False,
                                         dir=os.environ.get("TMPDIR", None))
    handle.write(text)
    handle.close()
    # The test owns the file; the OS reclaims it when the scratch dir is pruned.
    return handle.name


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


class NowTests(unittest.TestCase):
    def test_zulu_now_is_accepted(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        code, out, _ = run_cli([path, "--now", "2026-11-15T06:20:00Z"])
        self.assertEqual(code, 1)
        self.assertIn("22.7h", out)

    def test_offset_now_is_accepted(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        code, out, _ = run_cli([path, "--now", "2026-11-15T01:20:00-05:00"])
        self.assertEqual(code, 1)
        self.assertIn("22.7h", out)

    def test_naive_now_is_refused_with_exit_2_and_no_traceback(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        code, _, err = run_cli([path, "--now", "2026-11-15T06:20:00"])
        self.assertEqual(code, 2)
        self.assertIn("offset", err.lower())
        self.assertNotIn("Traceback", err)

    def test_now_is_mandatory(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        with self.assertRaises(SystemExit):
            run_cli([path])


class ReportTests(unittest.TestCase):
    def test_the_table_prints_state_hours_and_summary_for_each_item(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        code, out, _ = run_cli([path, "--now", "2026-11-15T06:20:00Z"])
        self.assertIn("CLOCK_VERIFIED", out)
        self.assertIn("Project description", out)
        self.assertIn("2026-11-16T04:59Z", out)

    def test_an_unverified_item_prints_its_date_and_never_an_hour(self):
        path = write(fixtures.DATE_ONLY_BARE)
        code, out, _ = run_cli([path, "--now", "2026-11-15T06:20:00Z"])
        self.assertIn("CLOCK_UNVERIFIED", out)
        self.assertIn("2026-11-15", out)
        self.assertIn("clock unknown", out.lower())
        row = [line for line in out.splitlines() if "CLOCK_UNVERIFIED" in line][0]
        self.assertNotRegex(row, r"-?\d+\.\dh")

    def test_open_is_stated_and_no_done_state_is_ever_printed(self):
        path = write(fixtures.UTC_CLOCKED)
        code, out, _ = run_cli([path, "--now", "2026-11-15T06:20:00Z"])
        self.assertIn("OPEN", out)
        self.assertNotIn("DONE", out.upper())

    def test_a_stale_feed_says_so_and_exits_2(self):
        # Freshness follows the FETCH, not the newest DTSTAMP (76545d1). A tempfile's
        # mtime is wall-clock now, so a fresh write is FRESH even when run with a --now
        # far in the past -- the fetch age must be pinned explicitly to exercise the gate.
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        code, out, _ = run_cli([path, "--now", "2026-12-01T00:00:00Z",
                                "--feed-synced-at", "2026-11-10T00:00:00Z"])
        self.assertEqual(code, 2)
        self.assertIn("STALE", out)
        self.assertIn("unmeasured", out.lower())

    def test_json_output_is_parseable_and_carries_the_same_numbers(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        code, out, _ = run_cli([path, "--now", "2026-11-15T06:20:00Z", "--json"])
        payload = json.loads(out)
        self.assertEqual(payload["items"][0]["state"], "CLOCK_VERIFIED")
        self.assertEqual(payload["items"][0]["uid"], "event-assignment-96480")
        self.assertAlmostEqual(payload["items"][0]["hours"], 22.65, places=2)
        self.assertEqual(payload["verdict"]["exit_code"], 1)
        self.assertFalse(payload["feed"]["stale"])

    def test_json_feed_block_reports_the_newest_dtstamp(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        _, out, _ = run_cli([path, "--now", "2026-11-15T06:20:00Z", "--json"])
        self.assertEqual(json.loads(out)["feed"]["newest_dtstamp"], "2026-11-14T21:27:00Z")


class FeedFreshnessTests(unittest.TestCase):
    """The staleness gate follows the FETCH, not the newest DTSTAMP.

    The live Canvas feed was re-synced at 05:42Z on 2026-11-25 while its newest DTSTAMP
    read 2026-11-24T03:34Z; the old gate called that STALE and every lens report printed
    UNMEASURED over a feed that was an hour old.
    """

    NOW = "2026-11-15T06:20:00Z"

    def feed_dir(self, text, synced_at=None, age_hours=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "canvas-feed.ics")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        if synced_at is not None:
            with open(os.path.join(tmp.name, "canvas-feed-sync.json"), "w",
                      encoding="utf-8") as handle:
                json.dump({"synced_at": synced_at}, handle)
        if age_hours is not None:
            # The age is relative to the run's --now, which is fixed in the past, so pin
            # the mtime against that instant instead of wall-clock now.
            base = datetime(2026, 11, 15, 6, 20, tzinfo=timezone.utc)
            stamp = (base - timedelta(hours=age_hours)).timestamp()
            os.utime(path, (stamp, stamp))
        return path

    def test_a_feed_synced_at_override_keeps_old_dtstamps_fresh(self):
        path = write(fixtures.STALE_FEED)
        code, out, _ = run_cli([path, "--now", self.NOW,
                                "--feed-synced-at", "2026-11-15T05:20:00Z"])
        self.assertEqual(code, 1)
        self.assertNotIn("STALE", out)

    def test_a_feed_synced_at_override_without_an_offset_is_refused(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        code, _, err = run_cli([path, "--now", self.NOW,
                                "--feed-synced-at", "2026-11-15T05:20:00"])
        self.assertEqual(code, 2)
        self.assertIn("offset", err.lower())
        self.assertNotIn("Traceback", err)

    def test_the_sync_stamp_beside_the_feed_marks_a_quiet_feed_fresh(self):
        path = self.feed_dir(fixtures.STALE_FEED, synced_at="2026-11-15T05:42:34.930369+00:00")
        code, out, _ = run_cli([path, "--now", self.NOW])
        self.assertEqual(code, 1)
        self.assertNotIn("STALE", out)

    def test_a_sync_stamp_thirty_hours_old_is_stale(self):
        path = self.feed_dir(fixtures.DATE_ONLY_WITH_DUE_LINE, synced_at="2026-11-14T00:20:00Z")
        code, out, _ = run_cli([path, "--now", self.NOW])
        self.assertEqual(code, 2)
        self.assertIn("STALE", out)
        self.assertIn("unmeasured", out.lower())

    def test_no_sync_stamp_and_an_old_mtime_is_stale(self):
        path = self.feed_dir(fixtures.DATE_ONLY_WITH_DUE_LINE, age_hours=30)
        code, out, _ = run_cli([path, "--now", self.NOW])
        self.assertEqual(code, 2)
        self.assertIn("STALE", out)

    def test_the_json_feed_block_names_the_freshness_source(self):
        path = self.feed_dir(fixtures.STALE_FEED, synced_at="2026-11-15T05:42:34+00:00")
        _, out, _ = run_cli([path, "--now", self.NOW, "--json"])
        feed = json.loads(out)["feed"]
        self.assertFalse(feed["stale"])
        self.assertEqual(feed["freshness_source"], "sync stamp")
        self.assertEqual(feed["fetched_at"], "2026-11-15T05:42:34Z")


class InputErrorTests(unittest.TestCase):
    def test_a_missing_feed_is_exit_2_naming_the_path(self):
        code, _, err = run_cli(["/nonexistent/feed.ics", "--now", "2026-11-15T06:20:00Z"])
        self.assertEqual(code, 2)
        self.assertIn("/nonexistent/feed.ics", err)
        self.assertNotIn("Traceback", err)

    def test_a_feed_with_no_events_is_exit_2(self):
        path = write(fixtures.VCAL_HEAD + "END:VCALENDAR\r\n")
        code, out, err = run_cli([path, "--now", "2026-11-15T06:20:00Z"])
        self.assertEqual(code, 2)
        self.assertIn("VEVENT", out + err)

    def test_a_bad_clocks_file_is_exit_2_naming_the_line(self):
        feed = write(fixtures.DATE_ONLY_BARE)
        clocks_path = write("uid-1\t2026-11-16T04:59:00\tsrc\n", suffix=".tsv")
        code, _, err = run_cli([feed, "--now", "2026-11-15T06:20:00Z", "--clocks", clocks_path])
        self.assertEqual(code, 2)
        self.assertIn("line 1", err)


class ClockOverrideTests(unittest.TestCase):
    def test_a_clock_file_upgrades_an_unverified_item(self):
        feed = write(fixtures.DATE_ONLY_BARE)
        clocks_path = write(
            "event-assignment-96425\t2026-11-16T04:59:00Z\tcanvas DESCRIPTION\n", suffix=".tsv")
        code, out, _ = run_cli([feed, "--now", "2026-11-15T06:20:00Z", "--clocks", clocks_path])
        self.assertEqual(code, 1)
        self.assertIn("CLOCK_VERIFIED", out)
        self.assertIn("canvas DESCRIPTION", out)

    def test_an_orphan_clock_row_is_reported_in_the_text_report(self):
        feed = write(fixtures.UTC_CLOCKED)
        clocks_path = write("ghost\t2026-12-01T00:00:00Z\temail\n", suffix=".tsv")
        code, out, _ = run_cli([feed, "--now", "2026-11-15T06:20:00Z", "--clocks", clocks_path])
        self.assertIn("DL-006", out)
        self.assertIn("ghost", out)

    def test_the_window_is_configurable(self):
        feed = write(fixtures.calendar(
            fixtures.event("u", "3 days out", "DTSTART:20261118T090000Z")))
        narrow, out_narrow, _ = run_cli([feed, "--now", "2026-11-15T06:20:00Z"])
        wide, out_wide, _ = run_cli([feed, "--now", "2026-11-15T06:20:00Z", "--window-hours", "96"])
        self.assertEqual(narrow, 0)
        self.assertEqual(wide, 1)


class RealInvocationTests(unittest.TestCase):
    def test_the_module_entry_point_runs_and_prints_a_report(self):
        path = write(fixtures.DATE_ONLY_WITH_DUE_LINE)
        proc = subprocess.run(
            [sys.executable, "-m", "deadline", path, "--now", "2026-11-15T06:20:00Z"],
            capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            env={**os.environ, "PYTHONPATH": os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")},
        )
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("CLOCK_VERIFIED", proc.stdout)
        self.assertIn("22.7h", proc.stdout)


if __name__ == "__main__":
    unittest.main()
