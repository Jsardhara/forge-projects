import unittest
from datetime import datetime, timezone

from deadline import model

import fixtures


class UnfoldTests(unittest.TestCase):
    def test_crlf_space_fold_is_joined_without_the_space(self):
        self.assertEqual(model.unfold("DESCRIPTION:a\r\n b\r\nEND"), "DESCRIPTION:ab\nEND")

    def test_tab_fold_is_joined(self):
        self.assertEqual(model.unfold("a\r\n\tb"), "ab")

    def test_bare_lf_fold_is_joined(self):
        self.assertEqual(model.unfold("a\n b"), "ab")

    def test_exactly_one_leading_whitespace_character_is_consumed(self):
        # The second space is content, not fold furniture.
        self.assertEqual(model.unfold("a\r\n  b"), "a b")

    def test_bare_cr_line_endings_are_normalised(self):
        self.assertEqual(model.unfold("a\rb"), "a\nb")


class TextValueTests(unittest.TestCase):
    def test_canvas_newline_escape_becomes_newline(self):
        self.assertEqual(model.parse_text_value("a\\nb"), "a\nb")

    def test_escaped_comma_and_semicolon(self):
        self.assertEqual(model.parse_text_value("a\\,b\\;c"), "a,b;c")

    def test_escaped_backslash_is_a_literal_backslash(self):
        self.assertEqual(model.parse_text_value("a\\\\nb"), "a\\nb")

    def test_backslash_N_is_a_newline_too(self):
        self.assertEqual(model.parse_text_value("a\\Nb"), "a\nb")


class DtstampTests(unittest.TestCase):
    def test_zulu_stamp_is_aware_utc(self):
        got = model.parse_dtstamp("20261114T220041Z")
        self.assertEqual(got, datetime(2026, 11, 14, 22, 0, 41, tzinfo=timezone.utc))

    def test_garbage_stamp_is_none_not_an_exception(self):
        self.assertIsNone(model.parse_dtstamp("not-a-date"))

    def test_empty_stamp_is_none(self):
        self.assertIsNone(model.parse_dtstamp(""))


class DateSpecTests(unittest.TestCase):
    def test_value_date_is_date_kind(self):
        spec = model.parse_date_spec("20261115", None)
        self.assertEqual(spec.kind, model.DATE)
        self.assertEqual(spec.date_value().isoformat(), "2026-11-15")

    def test_zulu_datetime_is_utc_kind(self):
        self.assertEqual(model.parse_date_spec("20261114T100000Z", None).kind, model.UTC)

    def test_tzid_datetime_is_zoned_kind_and_keeps_the_zone(self):
        spec = model.parse_date_spec("20261205T100000", "America/New_York")
        self.assertEqual(spec.kind, model.ZONED)
        self.assertEqual(spec.tzid, "America/New_York")

    def test_datetime_without_zone_is_floating(self):
        self.assertEqual(model.parse_date_spec("20261205T050000", None).kind, model.FLOATING)

    def test_junk_is_malformed(self):
        self.assertEqual(model.parse_date_spec("yesterday", None).kind, model.MALFORMED)

    def test_impossible_date_is_malformed_not_a_guess(self):
        self.assertEqual(model.parse_date_spec("20260230", None).kind, model.MALFORMED)

    def test_only_clocked_kinds_carry_a_clock(self):
        self.assertTrue(model.parse_date_spec("20261114T100000Z", None).is_clocked())
        self.assertTrue(model.parse_date_spec("20261205T100000", "UTC").is_clocked())
        self.assertFalse(model.parse_date_spec("20261115", None).is_clocked())
        self.assertFalse(model.parse_date_spec("20261205T050000", None).is_clocked())


class ParseCalendarTests(unittest.TestCase):
    def test_one_event_parsed_with_uid_summary_and_description(self):
        cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
        self.assertEqual(len(cal.events), 1)
        ev = cal.events[0]
        self.assertEqual(ev.uid, "event-assignment-96480")
        self.assertEqual(ev.summary, "Project description [INFO-103-903 - FA 26-27]")
        self.assertIn("Due 11/15/2026 11:59 PM", ev.description)

    def test_uid_has_no_trailing_carriage_return(self):
        # The live Canvas feed terminates every line with CRLF; a parser that
        # splits only on "\n" leaves "\r" glued to the value.
        cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
        self.assertNotIn("\r", cal.events[0].uid)
        self.assertNotIn("\r", cal.events[0].start.text)

    def test_repeated_value_date_parameter_is_tolerated(self):
        # Canvas writes DTSTART;VALUE=DATE;VALUE=DATE:20261115 -- a duplicate param.
        cal = model.parse_calendar(fixtures.DATE_ONLY_WITH_DUE_LINE)
        self.assertEqual(cal.events[0].start.kind, model.DATE)

    def test_folded_description_is_reassembled(self):
        # RFC 5545 consumes the single space that marks the fold, so a writer that
        # folded at a word boundary loses that space. The join is correct; the
        # due-scan in clocks is what must still read the result.
        cal = model.parse_calendar(fixtures.FOLDED)
        self.assertIn("One per group. Due on12/04/2026 at 11:59 PM.", cal.events[0].description)

    def test_newest_dtstamp_is_the_maximum(self):
        cal = model.parse_calendar(
            fixtures.calendar(
                fixtures.event("a", "A", "DTSTART:20261205T100000Z", dtstamp="20261101T000000Z"),
                fixtures.event("b", "B", "DTSTART:20261205T100000Z", dtstamp="20261114T212700Z"),
            )
        )
        self.assertEqual(cal.newest_dtstamp, datetime(2026, 11, 14, 21, 27, tzinfo=timezone.utc))

    def test_events_without_a_uid_are_kept_and_warned(self):
        text = fixtures.calendar(
            "BEGIN:VEVENT\r\nSUMMARY:No uid here\r\nDTSTART:20261205T100000Z\r\nEND:VEVENT\r\n"
        )
        cal = model.parse_calendar(text)
        self.assertEqual(len(cal.events), 1)
        self.assertEqual(cal.events[0].uid, "")
        self.assertTrue(any("UID" in w for w in cal.warnings))

    def test_calendar_with_no_vevent_is_reported_by_a_warning(self):
        cal = model.parse_calendar(fixtures.VCAL_HEAD + "END:VCALENDAR\r\n")
        self.assertEqual(cal.events, ())
        self.assertTrue(any("VEVENT" in w for w in cal.warnings))

    def test_unfolded_colon_inside_a_value_is_preserved(self):
        cal = model.parse_calendar(
            fixtures.calendar(
                fixtures.event("u", "With a URL", "DTSTART:20261205T100000Z",
                               description="see https://example.test/a?b=1")
            )
        )
        self.assertIn("https://example.test/a?b=1", cal.events[0].description)

    def test_a_valarm_description_does_not_replace_the_event_description(self):
        cal = model.parse_calendar(fixtures.WITH_ALARM)
        self.assertEqual(cal.events[0].description, "Due 11/20/2026 11:59 PM")

    def test_values_are_immutable(self):
        cal = model.parse_calendar(fixtures.DATE_ONLY_BARE)
        with self.assertRaises(Exception):
            cal.events[0].uid = "changed"


if __name__ == "__main__":
    unittest.main()
