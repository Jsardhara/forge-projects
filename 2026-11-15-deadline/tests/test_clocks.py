import os
import tempfile
import unittest
from datetime import datetime, timezone

from deadline import clocks

EST = "America/New_York"


class FindDueTests(unittest.TestCase):
    def test_due_line_with_a_time_is_verified_and_uses_the_declared_zone(self):
        scan = clocks.find_due("Submit one copy as a group.\n\n Due 11/15/2026 11:59 PM", EST)
        self.assertIsNotNone(scan.statement)
        self.assertTrue(scan.statement.has_time)
        # 23:59 EST (UTC-5 in November) == 04:59Z the next day.
        self.assertEqual(scan.statement.due, datetime(2026, 11, 16, 4, 59, tzinfo=timezone.utc))

    def test_due_on_at_phrasing_is_understood(self):
        scan = clocks.find_due("Please submit. Due on 12/04/2026 at 11:59 PM.", EST)
        self.assertEqual(scan.statement.due, datetime(2026, 12, 5, 4, 59, tzinfo=timezone.utc))

    def test_am_time_is_not_turned_into_pm(self):
        scan = clocks.find_due("Due 11/15/2026 9:05 AM", EST)
        self.assertEqual(scan.statement.due, datetime(2026, 11, 15, 14, 5, tzinfo=timezone.utc))

    def test_midnight_is_twelve_not_zero(self):
        scan = clocks.find_due("Due 11/15/2026 12:00 AM", EST)
        self.assertEqual(scan.statement.due, datetime(2026, 11, 15, 5, 0, tzinfo=timezone.utc))

    def test_noon_is_twelve_not_zero(self):
        scan = clocks.find_due("Due 11/15/2026 12:00 PM", EST)
        self.assertEqual(scan.statement.due, datetime(2026, 11, 15, 17, 0, tzinfo=timezone.utc))

    def test_due_date_without_a_time_has_no_clock(self):
        scan = clocks.find_due("Due 11/15/2026", EST)
        self.assertIsNotNone(scan.statement)
        self.assertFalse(scan.statement.has_time)
        self.assertIsNone(scan.statement.due)
        self.assertEqual(scan.statement.date.isoformat(), "2026-11-15")

    def test_a_due_line_split_by_a_fold_is_still_read(self):
        # Folding at a word boundary eats the space: "Due on" + "12/04/2026".
        scan = clocks.find_due("One per group. Due on12/04/2026 at 11:59 PM.", EST)
        self.assertIsNotNone(scan.statement)
        self.assertEqual(scan.statement.due, datetime(2026, 12, 5, 4, 59, tzinfo=timezone.utc))

    def test_no_due_line_at_all(self):
        self.assertIsNone(clocks.find_due("What problems might occur when integrating datasets", EST).statement)

    def test_the_word_due_without_a_date_is_not_a_due_line(self):
        self.assertIsNone(clocks.find_due("Due diligence is required before the meeting", EST).statement)

    def test_an_impossible_date_is_a_warning_not_a_statement(self):
        scan = clocks.find_due("Due 02/30/2026 11:59 PM", EST)
        self.assertIsNone(scan.statement)
        self.assertTrue(scan.warnings)

    def test_two_conflicting_due_dates_are_reported_as_a_warning(self):
        scan = clocks.find_due("Due 11/15/2026 11:59 PM then Due 11/20/2026 11:59 PM", EST)
        self.assertIsNotNone(scan.statement)
        self.assertTrue(any("conflict" in w.lower() for w in scan.warnings))

    def test_matched_text_is_carried_so_a_reader_can_check_the_clock(self):
        scan = clocks.find_due("Due 11/15/2026 11:59 PM", EST)
        self.assertEqual(scan.statement.matched, "Due 11/15/2026 11:59 PM")

    def test_unknown_zone_raises_a_clock_error(self):
        with self.assertRaises(clocks.ClockError):
            clocks.resolve_zone("Mars/Olympus_Mons")

    def test_utc_zone_name_resolves(self):
        self.assertIsNotNone(clocks.resolve_zone("UTC"))

    def test_the_zone_actually_moves_the_answer(self):
        utc_scan = clocks.find_due("Due 11/15/2026 11:59 PM", "UTC")
        est_scan = clocks.find_due("Due 11/15/2026 11:59 PM", EST)
        self.assertEqual(utc_scan.statement.due, datetime(2026, 11, 15, 23, 59, tzinfo=timezone.utc))
        self.assertEqual(est_scan.statement.due, datetime(2026, 11, 16, 4, 59, tzinfo=timezone.utc))


class LoadClocksTests(unittest.TestCase):
    def write(self, text):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".tsv", delete=False, dir=os.environ.get("TMPDIR", None)
        )
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_a_clock_line_is_loaded_with_its_source(self):
        path = self.write("event-assignment-96480\t2026-11-16T04:59:00Z\tcanvas DESCRIPTION\n")
        mapping, warnings = clocks.load_clocks(path)
        self.assertEqual(mapping["event-assignment-96480"].due,
                         datetime(2026, 11, 16, 4, 59, tzinfo=timezone.utc))
        self.assertEqual(mapping["event-assignment-96480"].source, "canvas DESCRIPTION")
        self.assertEqual(warnings, ())

    def test_a_naive_timestamp_is_refused_by_name_and_line(self):
        path = self.write("uid-1\t2026-11-16T04:59:00\thand typed\n")
        with self.assertRaises(clocks.ClockError) as caught:
            clocks.load_clocks(path)
        self.assertIn("line 1", str(caught.exception))
        self.assertIn("offset", str(caught.exception).lower())

    def test_a_commented_and_blank_line_is_ignored(self):
        path = self.write("# a comment\n\nuid-1\t2026-11-16T04:59:00Z\tsrc\n")
        mapping, _ = clocks.load_clocks(path)
        self.assertEqual(list(mapping), ["uid-1"])

    def test_a_row_with_two_fields_is_refused(self):
        path = self.write("uid-1\t2026-11-16T04:59:00Z\n")
        with self.assertRaises(clocks.ClockError):
            clocks.load_clocks(path)

    def test_a_duplicate_uid_is_a_warning_and_the_first_wins(self):
        path = self.write(
            "u\t2026-11-16T04:59:00Z\tfirst\nu\t2026-11-18T04:59:00Z\tsecond\n"
        )
        mapping, warnings = clocks.load_clocks(path)
        self.assertEqual(mapping["u"].source, "first")
        self.assertTrue(any("duplicate" in w.lower() for w in warnings))

    def test_a_padded_uid_matches_but_is_reported(self):
        # A copy-pasted uid with a trailing space is a real paste, not a typo to honour silently.
        path = self.write("uid-1 \t2026-11-16T04:59:00Z\tsrc\n")
        mapping, warnings = clocks.load_clocks(path)
        self.assertIn("uid-1", mapping)
        self.assertTrue(any("whitespace" in w for w in warnings))

    def test_a_missing_file_raises_clock_error_naming_the_path(self):
        with self.assertRaises(clocks.ClockError) as caught:
            clocks.load_clocks("/nonexistent/clocks.tsv")
        self.assertIn("/nonexistent/clocks.tsv", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
