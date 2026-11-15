import unittest
from datetime import datetime, timezone

from deadline import clocks, measure, model, rules, verdict

import fixtures

NOW = datetime(2026, 11, 15, 6, 20, tzinfo=timezone.utc)
EST = "America/New_York"


def measured(text, override=None, now=NOW):
    cal = model.parse_calendar(text)
    return cal, measure.measure(cal, override or {}, now, due_zone=EST)


def codes(findings):
    return [f.code for f in findings]


class SeverityRankTests(unittest.TestCase):
    def test_rank_order_is_info_warn_flag(self):
        self.assertLess(rules.SEVERITY_RANK[rules.INFO], rules.SEVERITY_RANK[rules.WARN])
        self.assertLess(rules.SEVERITY_RANK[rules.WARN], rules.SEVERITY_RANK[rules.FLAG])

    def test_rank_is_numeric_so_max_does_not_depend_on_spelling(self):
        self.assertIsInstance(rules.SEVERITY_RANK[rules.FLAG], int)
        self.assertNotEqual(rules.SEVERITY_RANK[rules.FLAG], rules.SEVERITY_RANK[rules.INFO])


class ItemRuleTests(unittest.TestCase):
    def test_a_verified_item_inside_the_window_is_flagged_with_its_hours(self):
        cal, result = measured(fixtures.DATE_ONLY_WITH_DUE_LINE)
        found = [f for f in rules.evaluate(result, cal) if f.code == "DL-001"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.FLAG)
        self.assertIn("22.7h", found[0].message)

    def test_a_verified_item_outside_the_window_is_not_flagged(self):
        cal, result = measured(fixtures.ZONED)
        self.assertNotIn("DL-001", codes(rules.evaluate(result, cal)))

    def test_an_overdue_verified_item_is_flagged_and_says_state_unknown(self):
        cal, result = measured(fixtures.UTC_CLOCKED)
        found = [f for f in rules.evaluate(result, cal) if f.code == "DL-002"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.FLAG)
        self.assertIn("passed", found[0].message.lower())
        self.assertIn("unknown", found[0].message.lower())

    def test_an_item_overdue_for_weeks_is_history_and_is_not_flagged(self):
        # 2026-10-17 is 693h before the run: it stays in the table, it is not a finding.
        cal, result = measured(fixtures.calendar(
            fixtures.event("old", "Long gone", "DTSTART:20261017T090000Z")))
        self.assertNotIn("DL-002", codes(rules.evaluate(result, cal)))

    def test_the_overdue_horizon_is_configurable(self):
        cal, result = measured(fixtures.calendar(
            fixtures.event("old", "Ten days gone", "DTSTART:20261105T090000Z")))
        self.assertNotIn("DL-002", codes(rules.evaluate(result, cal)))
        self.assertIn("DL-002", codes(rules.evaluate(result, cal, overdue_hours=240.0)))

    def test_an_unverified_item_dated_today_is_flagged(self):
        cal, result = measured(fixtures.DATE_ONLY_BARE)
        found = [f for f in rules.evaluate(result, cal) if f.code == "DL-003"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.FLAG)
        self.assertIn("clock", found[0].message.lower())

    def test_an_unverified_item_far_out_is_only_informational(self):
        cal, result = measured(fixtures.calendar(
            fixtures.event("u", "Later", "DTSTART;VALUE=DATE:20270101")))
        self.assertIn("DL-009", codes(rules.evaluate(result, cal)))
        self.assertEqual([f.severity for f in rules.evaluate(result, cal) if f.code == "DL-009"],
                         [rules.INFO])

    def test_a_cannot_measure_item_is_flagged(self):
        cal, result = measured(fixtures.FLOATING)
        found = [f for f in rules.evaluate(result, cal) if f.code == "DL-008"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.FLAG)


class FeedRuleTests(unittest.TestCase):
    def test_a_duplicate_uid_is_flagged_once_naming_the_uid(self):
        cal, result = measured(fixtures.DUPLICATE_UID)
        found = [f for f in rules.evaluate(result, cal) if f.code == "DL-007"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.FLAG)
        self.assertIn("dup-1", found[0].message)

    def test_an_orphan_override_is_warned(self):
        cal, result = measured(fixtures.UTC_CLOCKED, override={
            "not-in-feed": clocks.Clock(due=datetime(2026, 12, 1, tzinfo=timezone.utc), source="x")})
        found = [f for f in rules.evaluate(result, cal, clock_uids={"not-in-feed"}) if f.code == "DL-006"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.WARN)
        self.assertIn("not-in-feed", found[0].message)

    def test_a_mismatch_is_warned(self):
        override = {"event-assignment-88624": clocks.Clock(
            due=datetime(2026, 11, 21, 4, 59, tzinfo=timezone.utc), source="email")}
        cal, result = measured(fixtures.UTC_CLOCKED, override=override)
        found = [f for f in rules.evaluate(result, cal) if f.code == "DL-005"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.WARN)

    def test_a_stale_feed_is_flagged(self):
        cal, result = measured(fixtures.DATE_ONLY_WITH_DUE_LINE)
        found = [f for f in rules.evaluate(result, cal, stale=True) if f.code == "DL-004"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, rules.FLAG)

    def test_a_clean_far_future_feed_produces_no_findings(self):
        cal, result = measured(fixtures.calendar(
            fixtures.event("u", "Later", "DTSTART:20261220T100000Z")))
        self.assertEqual(rules.evaluate(result, cal), ())


class VerdictTests(unittest.TestCase):
    def test_severity_is_the_worst_single_finding_not_a_sum(self):
        cal, result = measured(fixtures.DATE_ONLY_BARE)
        findings = rules.evaluate(result, cal)
        summary = verdict.summarise(result, findings, stale=False, window_hours=48)
        self.assertEqual(summary.severity, rules.FLAG)

    def test_stacked_warnings_never_promote_to_a_flag(self):
        cal, result = measured(fixtures.UTC_CLOCKED, override={
            "not-in-feed": clocks.Clock(due=datetime(2026, 12, 1, tzinfo=timezone.utc), source="x")})
        fake = (rules.Finding("DL-005", rules.WARN, "a"), rules.Finding("DL-006", rules.WARN, "b"),
                rules.Finding("DL-006", rules.WARN, "c"), rules.Finding("DL-006", rules.WARN, "d"))
        summary = verdict.summarise(result, fake, stale=False, window_hours=48)
        self.assertEqual(summary.severity, rules.WARN)
        self.assertLess(summary.score, 100)

    def test_score_saturates_at_one_hundred(self):
        cal, result = measured(fixtures.UTC_CLOCKED)
        fake = tuple(rules.Finding("DL-00X", rules.FLAG, str(i)) for i in range(6))
        self.assertEqual(verdict.summarise(result, fake, stale=False, window_hours=48).score, 100)

    def test_counts_are_per_finding_and_measured_items_are_counted_separately(self):
        cal, result = measured(fixtures.DATE_ONLY_BARE)
        summary = verdict.summarise(result, rules.evaluate(result, cal), stale=False, window_hours=48)
        self.assertEqual(summary.measured, 0)
        self.assertEqual(summary.unverified, 1)
        self.assertEqual(summary.unmeasured, 1)


class ExitCodeTests(unittest.TestCase):
    def test_a_stale_feed_is_exit_2_even_when_items_are_inside_the_window(self):
        cal, result = measured(fixtures.DATE_ONLY_WITH_DUE_LINE)
        summary = verdict.summarise(result, rules.evaluate(result, cal, stale=True),
                                    stale=True, window_hours=48)
        self.assertEqual(verdict.exit_code(summary, stale=True), 2)

    def test_nothing_measurable_is_exit_2(self):
        cal = model.parse_calendar(fixtures.VCAL_HEAD + "END:VCALENDAR\r\n")
        result = measure.measure(cal, {}, NOW)
        summary = verdict.summarise(result, (), stale=False, window_hours=48)
        self.assertEqual(verdict.exit_code(summary, stale=False), 2)

    def test_an_item_inside_the_window_is_exit_1(self):
        cal, result = measured(fixtures.DATE_ONLY_WITH_DUE_LINE)
        summary = verdict.summarise(result, rules.evaluate(result, cal),
                                    stale=False, window_hours=48)
        self.assertEqual(verdict.exit_code(summary, stale=False), 1)

    def test_a_clean_calendar_is_exit_0(self):
        cal, result = measured(fixtures.ZONED)
        summary = verdict.summarise(result, rules.evaluate(result, cal),
                                    stale=False, window_hours=48)
        self.assertEqual(verdict.exit_code(summary, stale=False), 0)


if __name__ == "__main__":
    unittest.main()
