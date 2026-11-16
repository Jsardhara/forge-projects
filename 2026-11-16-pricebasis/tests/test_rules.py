"""Rules and verdict: severity is the worst single finding, score is magnitude."""

from __future__ import annotations

import unittest

import fixtures
from pricebasis.diff import compare
from pricebasis.rules import evaluate
from pricebasis.sheet import load_native
from pricebasis.verdict import SEVERITY_RANK, verdict

WORK = {"input": 20000, "cached_input": 80000, "output": 8000}


def snap(rows, **kw):
    return load_native(fixtures.sheet(rows, **kw))


def rules_of(findings):
    return sorted({f.rule for f in findings})


class TestPriceDirection(unittest.TestCase):
    def test_an_increase_is_a_flag(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=6.0)]))
        findings = evaluate(result)
        self.assertEqual(rules_of(findings), ["PB-001"])
        self.assertEqual(findings[0].severity, "FLAG")
        self.assertIn("+100.0%", findings[0].message)

    def test_a_decrease_is_information_not_a_flag(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=1.5)]))
        findings = evaluate(result)
        self.assertEqual(rules_of(findings), ["PB-002"])
        self.assertEqual(findings[0].severity, "INFO")
        self.assertIn("-50.0%", findings[0].message)

    def test_one_finding_per_changed_token_class(self):
        result = compare(
            snap([fixtures.row("m1", input=3.0, cached_input=0.3, output=15.0)]),
            snap([fixtures.row("m1", input=1.5, cached_input=0.15, output=7.5)]),
        )
        findings = evaluate(result)
        self.assertEqual(len(findings), 3)
        self.assertEqual({f.rule for f in findings}, {"PB-002"})


class TestBasisRules(unittest.TestCase):
    def test_a_rebase_is_a_flag_that_states_both_bases(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=6.0, tier="above:200000")]))
        finding = [f for f in evaluate(result) if f.rule == "PB-003"][0]
        self.assertEqual(finding.severity, "FLAG")
        self.assertIn("base", finding.message)
        self.assertIn("above:200000", finding.message)
        self.assertIn("withheld", finding.message)

    def test_an_unmeasured_unit_is_a_warning_naming_the_reason(self):
        result = compare(snap([fixtures.row("m1", input=3.0)], unit=None),
                         snap([fixtures.row("m1", input=3.0)], unit=None))
        finding = [f for f in evaluate(result) if f.rule == "PB-009"][0]
        self.assertEqual(finding.severity, "WARN")
        self.assertIn("unit", finding.message)

    def test_an_unpriceable_workload_class_is_a_warning(self):
        result = compare(
            snap([fixtures.row("m1", input=3.0, output=15.0)]),
            snap([fixtures.row("m1", input=3.0, output=15.0, cached_input=0.3)]),
            workload=WORK,
        )
        findings = evaluate(result)
        self.assertIn("PB-007", rules_of(findings))
        self.assertEqual([f.severity for f in findings if f.rule == "PB-007"], ["WARN"])

    def test_a_rebase_does_not_also_raise_a_work_cost_warning(self):
        result = compare(snap([fixtures.row("m1", input=3.0, output=15.0)]),
                         snap([fixtures.row("m1", input=1.5, output=7.5, serving="batch")]),
                         workload=WORK)
        self.assertNotIn("PB-007", rules_of(evaluate(result)))

    def test_a_changed_row_with_no_price_for_a_needed_class_still_warns(self):
        """Both sides unmeasurable is exactly the case a reader must not miss."""
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=1.5)]),
                         workload={"input": 1000, "output": 500})
        findings = evaluate(result)
        self.assertIn("PB-007", rules_of(findings))


class TestLifecycleRules(unittest.TestCase):
    def test_a_retired_model_is_a_warning(self):
        result = compare(snap([fixtures.row("m1", input=3.0), fixtures.row("m2", input=1.0)]),
                         snap([fixtures.row("m1", input=3.0)]))
        finding = [f for f in evaluate(result) if f.rule == "PB-004"][0]
        self.assertEqual(finding.severity, "WARN")
        self.assertIn("m2", finding.message)

    def test_an_added_model_is_information(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=3.0), fixtures.row("m2", input=1.0)]))
        finding = [f for f in evaluate(result) if f.rule == "PB-005"][0]
        self.assertEqual(finding.severity, "INFO")

    def test_a_rename_is_information_and_says_continuity_was_assumed(self):
        result = compare(snap([fixtures.row("fable-5", input=3.0)]),
                         snap([fixtures.row("gpt-5.6-sol", input=3.0)]),
                         aliases={"fable-5": "gpt-5.6-sol"})
        finding = [f for f in evaluate(result) if f.rule == "PB-006"][0]
        self.assertEqual(finding.severity, "INFO")
        self.assertIn("assumed", finding.message)


class TestVendorClaim(unittest.TestCase):
    def test_a_vendor_claimed_task_cost_is_named_and_excluded(self):
        result = compare(
            snap([fixtures.row("m1", input=3.0, vendor_claimed_task_cost=4.43)]),
            snap([fixtures.row("m1", input=3.0, vendor_claimed_task_cost=1.67)]),
        )
        finding = [f for f in evaluate(result) if f.rule == "PB-008"][0]
        self.assertEqual(finding.severity, "INFO")
        self.assertIn("not comparable", finding.message.lower())

    def test_no_vendor_claim_means_no_finding(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=3.0)]))
        self.assertEqual(evaluate(result), ())


class TestVerdict(unittest.TestCase):
    def test_severity_rank_is_explicit_and_ordered(self):
        self.assertLess(SEVERITY_RANK["INFO"], SEVERITY_RANK["WARN"])
        self.assertLess(SEVERITY_RANK["WARN"], SEVERITY_RANK["FLAG"])

    def test_stacked_warnings_never_promote_to_a_flag(self):
        result = compare(snap([fixtures.row("m1", input=3.0), fixtures.row("m2", input=3.0)]),
                         snap([fixtures.row("m1", input=3.0)]))
        findings = evaluate(result)
        outcome = verdict(result, findings)
        self.assertEqual(outcome.severity, "WARN")
        self.assertLess(outcome.score, 50)

    def test_score_is_capped_at_one_hundred(self):
        rows = [fixtures.row("m%d" % i, input=3.0) for i in range(6)]
        new = [fixtures.row("m%d" % i, input=6.0) for i in range(6)]
        result = compare(snap(rows), snap(new))
        outcome = verdict(result, evaluate(result))
        self.assertEqual(outcome.score, 100)

    def test_an_unchanged_sheet_exits_zero(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=3.0)]))
        self.assertEqual(verdict(result, evaluate(result)).exit_code, 0)

    def test_a_cut_still_exits_one_because_it_is_an_alert(self):
        result = compare(snap([fixtures.row("m1", input=3.0)]),
                         snap([fixtures.row("m1", input=1.5)]))
        outcome = verdict(result, evaluate(result))
        self.assertEqual(outcome.exit_code, 1)
        self.assertEqual(outcome.severity, "INFO")

    def test_nothing_comparable_exits_two_and_outranks_an_alert(self):
        result = compare(snap([fixtures.row("m1", input=3.0)], unit=None),
                         snap([fixtures.row("m1", input=1.5)], unit=None))
        outcome = verdict(result, evaluate(result))
        self.assertEqual(outcome.exit_code, 2)

    def test_a_retired_model_alone_still_exits_one(self):
        result = compare(snap([fixtures.row("m1", input=3.0), fixtures.row("m2", input=1.0)]),
                         snap([fixtures.row("m1", input=3.0)]))
        self.assertEqual(verdict(result, evaluate(result)).exit_code, 1)


if __name__ == "__main__":
    unittest.main()
