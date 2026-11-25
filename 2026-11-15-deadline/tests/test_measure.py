import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from deadline import clocks, measure, model

import fixtures

NOW = datetime(2026, 11, 15, 6, 20, tzinfo=timezone.utc)
EST = "America/New_York"


def run(text, now=NOW, override=None, zone=EST):
    cal = model.parse_calendar(text)
    return measure.measure(cal, override or {}, now, due_zone=zone)


class StateTests(unittest.TestCase):
    def test_a_due_line_in_the_description_verifies_the_clock(self):
        result = run(fixtures.DATE_ONLY_WITH_DUE_LINE)
        item = result.items[0]
        self.assertEqual(item.state, measure.CLOCK_VERIFIED)
        self.assertEqual(item.due, datetime(2026, 11, 16, 4, 59, tzinfo=timezone.utc))
        self.assertEqual(item.clock_source, "feed description")

    def test_a_date_only_item_with_no_clock_is_unverified_and_carries_no_hours(self):
        item = run(fixtures.DATE_ONLY_BARE).items[0]
        self.assertEqual(item.state, measure.CLOCK_UNVERIFIED)
        self.assertIsNone(item.due)
        self.assertIsNone(item.hours)
        self.assertEqual(item.due_date.isoformat(), "2026-11-15")

    def test_a_zulu_dtstart_verifies_the_clock_from_the_feed(self):
        item = run(fixtures.UTC_CLOCKED).items[0]
        self.assertEqual(item.state, measure.CLOCK_VERIFIED)
        self.assertEqual(item.clock_source, "feed DTSTART")
        self.assertAlmostEqual(item.hours, -20.333, places=3)

    def test_a_tzid_dtstart_is_resolved_through_the_real_zone(self):
        item = run(fixtures.ZONED).items[0]
        self.assertEqual(item.state, measure.CLOCK_VERIFIED)
        # 10:00 America/New_York on 2026-12-05 is EST (UTC-5) -> 15:00Z.
        self.assertEqual(item.due, datetime(2026, 12, 5, 15, 0, tzinfo=timezone.utc))

    def test_a_floating_time_is_cannot_measure_rather_than_guessed(self):
        item = run(fixtures.FLOATING).items[0]
        self.assertEqual(item.state, measure.CANNOT_MEASURE)
        self.assertIsNone(item.due)
        self.assertIn("zone", item.reason.lower())

    def test_an_unresolvable_tzid_is_cannot_measure(self):
        item = run(fixtures.UNKNOWN_TZID).items[0]
        self.assertEqual(item.state, measure.CANNOT_MEASURE)
        self.assertIn("Mars/Olympus_Mons", item.reason)

    def test_an_override_verifies_the_clock_and_names_its_source(self):
        override = {"event-assignment-96425": clocks.Clock(
            due=datetime(2026, 11, 16, 2, 0, tzinfo=timezone.utc), source="registrar email")}
        item = run(fixtures.DATE_ONLY_BARE, override=override).items[0]
        self.assertEqual(item.state, measure.CLOCK_VERIFIED)
        self.assertEqual(item.clock_source, "clocks: registrar email")

    def test_an_override_beats_a_description_due_line(self):
        override = {"event-assignment-96480": clocks.Clock(
            due=datetime(2026, 11, 21, 4, 59, tzinfo=timezone.utc), source="instructor email")}
        item = run(fixtures.DATE_ONLY_WITH_DUE_LINE, override=override).items[0]
        self.assertEqual(item.due, datetime(2026, 11, 21, 4, 59, tzinfo=timezone.utc))

    def test_a_due_date_with_no_time_lands_unverified_on_that_date(self):
        # The description says the date but not the clock: better than the feed, still no hour.
        text = fixtures.calendar(
            fixtures.event("u1", "Only a date",
                           "DTSTART;VALUE=DATE:20261120",
                           description="Due 12/01/2026"))
        item = run(text).items[0]
        self.assertEqual(item.state, measure.CLOCK_UNVERIFIED)
        self.assertEqual(item.due_date.isoformat(), "2026-12-01")


class HoursTests(unittest.TestCase):
    def test_hours_remaining_is_computed_against_now(self):
        item = run(fixtures.DATE_ONLY_WITH_DUE_LINE).items[0]
        self.assertAlmostEqual(item.hours, 22.65, places=2)

    def test_an_overdue_item_has_negative_hours_and_is_never_marked_done(self):
        item = run(fixtures.UTC_CLOCKED).items[0]
        self.assertLess(item.hours, 0)
        self.assertEqual(item.state, measure.CLOCK_VERIFIED)
        self.assertFalse(hasattr(item, "done"))
        self.assertEqual(item.stage, "OPEN")

    def test_every_item_is_open_because_the_feed_carries_no_completion_state(self):
        for text in (fixtures.DATE_ONLY_BARE, fixtures.UTC_CLOCKED, fixtures.ZONED):
            self.assertEqual(run(text).items[0].stage, "OPEN")

    def test_naive_now_is_refused(self):
        cal = model.parse_calendar(fixtures.UTC_CLOCKED)
        with self.assertRaises(ValueError) as caught:
            measure.measure(cal, {}, datetime(2026, 11, 15, 6, 20))
        self.assertIn("timezone", str(caught.exception).lower())


class MismatchTests(unittest.TestCase):
    def test_an_override_that_disagrees_with_a_clocked_dtstart_is_recorded(self):
        override = {"event-assignment-88624": clocks.Clock(
            due=datetime(2026, 11, 21, 4, 59, tzinfo=timezone.utc), source="instructor email")}
        result = run(fixtures.UTC_CLOCKED, override=override)
        self.assertEqual(len(result.mismatches), 1)
        self.assertIn("event-assignment-88624", result.mismatches[0])
        self.assertIn("instructor email", result.mismatches[0])

    def test_an_override_within_the_tolerance_is_not_a_mismatch(self):
        override = {"event-assignment-88624": clocks.Clock(
            due=datetime(2026, 11, 14, 10, 30, tzinfo=timezone.utc), source="email")}
        self.assertEqual(run(fixtures.UTC_CLOCKED, override=override).mismatches, ())

    def test_an_override_for_a_date_only_feed_item_is_not_a_mismatch(self):
        override = {"event-assignment-96425": clocks.Clock(
            due=datetime(2026, 11, 16, 2, 0, tzinfo=timezone.utc), source="email")}
        self.assertEqual(run(fixtures.DATE_ONLY_BARE, override=override).mismatches, ())


class OrderingTests(unittest.TestCase):
    def test_items_are_sorted_by_time_to_due_with_undated_items_last(self):
        text = fixtures.calendar(
            fixtures.event("late", "Far future", "DTSTART:20261220T100000Z"),
            fixtures.event("undated", "No clock", "DTSTART;VALUE=DATE:20261120"),
            fixtures.event("soon", "Very soon", "DTSTART:20261115T090000Z"),
        )
        items = run(text).items
        self.assertEqual([i.uid for i in items][-1], "undated")
        self.assertLess(items[0].hours, items[1].hours)

    def test_duplicate_uids_are_both_kept_so_the_rules_can_see_them(self):
        items = run(fixtures.DUPLICATE_UID).items
        self.assertEqual(len(items), 2)
        self.assertEqual({i.uid for i in items}, {"dup-1"})

    def test_the_parser_warnings_are_carried_into_the_measure_result(self):
        text = fixtures.calendar(
            "BEGIN:VEVENT\r\nSUMMARY:No uid\r\nDTSTART:20261220T100000Z\r\nEND:VEVENT\r\n"
        )
        self.assertTrue(any("UID" in w for w in run(text).warnings))


class StalenessTests(unittest.TestCase):
    def test_a_feed_stamped_nine_hours_ago_is_fresh(self):
        # DTSTAMP is last-modified, not last-sync: the real Canvas feed reads 21:27Z
        # yesterday while being re-synced at 05:48Z today.
        cal = model.parse_calendar(fixtures.UTC_CLOCKED)
        self.assertFalse(measure.stale_feed(cal, NOW))

    def test_a_feed_older_than_the_horizon_is_stale(self):
        cal = model.parse_calendar(fixtures.STALE_FEED)
        self.assertTrue(measure.stale_feed(cal, NOW))

    def test_the_horizon_is_configurable(self):
        cal = model.parse_calendar(fixtures.UTC_CLOCKED)
        self.assertTrue(measure.stale_feed(cal, NOW, stale_hours=2.0))

    def test_a_feed_with_no_dtstamp_at_all_is_unmeasured(self):
        cal = model.parse_calendar(fixtures.calendar(
            fixtures.event("u", "No stamp", "DTSTART:20261220T100000Z", dtstamp=None)))
        self.assertTrue(measure.stale_feed(cal, NOW))
        self.assertTrue(any("DTSTAMP" in w for w in cal.warnings))


class FetchFreshnessTests(unittest.TestCase):
    """Freshness is a property of the FETCH, not of item metadata.

    Canvas stamps each VEVENT with its own last-modified time, so on a quiet week
    (Thanksgiving break 2026) every DTSTAMP can be days old while the feed itself was
    re-fetched an hour ago. Judging the feed by its newest DTSTAMP called that feed
    STALE and blanked the whole report.
    """

    def test_a_fresh_sync_stamp_wins_over_old_dtstamps(self):
        cal = model.parse_calendar(fixtures.STALE_FEED)   # newest DTSTAMP 2026-10-11
        fresh = measure.feed_freshness(cal, NOW, synced_at=NOW.replace(hour=5, minute=20))
        self.assertFalse(fresh.stale)
        self.assertEqual(fresh.source, measure.FETCH_SYNC)
        self.assertAlmostEqual(fresh.hours_old, 1.0, places=2)

    def test_a_sync_stamp_older_than_the_horizon_is_stale(self):
        cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
        old = NOW - timedelta(hours=30)
        self.assertTrue(measure.feed_freshness(cal, NOW, synced_at=old).stale)

    def test_a_file_with_no_sync_stamp_and_an_old_mtime_is_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "canvas-feed.ics")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(fixtures.DATE_ONLY_WITH_DUE_LINE)
            old = (NOW - timedelta(hours=30)).timestamp()
            os.utime(path, (old, old))
            cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
            fresh = measure.feed_freshness(cal, NOW, feed_path=path)
            self.assertTrue(fresh.stale)
            self.assertEqual(fresh.source, measure.FETCH_MTIME)
            self.assertAlmostEqual(fresh.hours_old, 30.0, places=1)

    def test_a_sync_stamp_next_to_the_feed_is_read_from_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "canvas-feed.ics")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(fixtures.STALE_FEED)
            with open(os.path.join(tmp, measure.SYNC_STAMP_NAME), "w", encoding="utf-8") as handle:
                json.dump({"synced_at": (NOW - timedelta(minutes=42)).isoformat()}, handle)
            cal = model.parse_calendar(fixtures.STALE_FEED)
            fresh = measure.feed_freshness(cal, NOW, feed_path=path)
            self.assertFalse(fresh.stale)
            self.assertEqual(fresh.source, measure.FETCH_SYNC)
            self.assertAlmostEqual(fresh.hours_old, 0.7, places=1)

    def test_a_missing_feed_file_is_stale_and_says_why(self):
        cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
        fresh = measure.feed_freshness(cal, NOW, feed_path="/nonexistent/feed.ics")
        self.assertTrue(fresh.stale)
        self.assertIsNone(fresh.fetched_at)
        self.assertTrue(any("sync" in w.lower() or "mtime" in w.lower() for w in fresh.warnings))

    def test_an_unreadable_sync_stamp_falls_back_to_the_mtime_with_a_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "canvas-feed.ics")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(fixtures.DATE_ONLY_WITH_DUE_LINE)
            with open(os.path.join(tmp, measure.SYNC_STAMP_NAME), "w", encoding="utf-8") as handle:
                handle.write("{not json")
            cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
            fresh = measure.feed_freshness(cal, NOW, feed_path=path)
            self.assertEqual(fresh.source, measure.FETCH_MTIME)
            self.assertTrue(any(measure.SYNC_STAMP_NAME in w for w in fresh.warnings))

    def test_a_sync_stamp_that_is_not_a_json_object_falls_back_to_the_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "canvas-feed.ics")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(fixtures.DATE_ONLY_WITH_DUE_LINE)
            with open(os.path.join(tmp, measure.SYNC_STAMP_NAME), "w", encoding="utf-8") as handle:
                json.dump(["not", "an", "object"], handle)
            cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
            fresh = measure.feed_freshness(cal, NOW, feed_path=path)
            self.assertEqual(fresh.source, measure.FETCH_MTIME)
            self.assertTrue(any("not a JSON object" in w for w in fresh.warnings))

    def test_a_fresh_fetch_with_old_dtstamps_warns_but_never_reads_stale(self):
        cal = model.parse_calendar(fixtures.STALE_FEED)
        fresh = measure.feed_freshness(cal, NOW, synced_at=NOW - timedelta(hours=1))
        self.assertFalse(fresh.stale)
        self.assertTrue(any("DTSTAMP" in w for w in fresh.warnings))

    def test_a_fresh_fetch_with_fresh_dtstamps_is_silent(self):
        cal = model.parse_calendar(fixtures.UTC_CLOCKED)
        fresh = measure.feed_freshness(cal, NOW, synced_at=NOW - timedelta(hours=1))
        self.assertFalse(fresh.stale)
        self.assertEqual(fresh.warnings, ())

    def test_stale_feed_still_reports_a_bool_for_legacy_callers(self):
        cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
        self.assertFalse(measure.stale_feed(cal, NOW))
        self.assertTrue(measure.stale_feed(cal, NOW, synced_at=NOW - timedelta(hours=30)))


class EmptyTests(unittest.TestCase):
    def test_a_calendar_with_no_events_yields_no_items(self):
        cal = model.parse_calendar(fixtures.VCAL_HEAD + "END:VCALENDAR\r\n")
        self.assertEqual(measure.measure(cal, {}, NOW).items, ())


if __name__ == "__main__":
    unittest.main()
