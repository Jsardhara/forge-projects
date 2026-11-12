"""Verdict contract: severity-dominant, capped score, explicit rank table."""
import unittest

from starcohort.rules import Finding
from starcohort.verdict import (SEVERITY_RANK, build_verdict, score_of,
                                should_fail)


def finding(code, severity, subject="2026-11-06"):
    return Finding(code=code, severity=severity, subject=subject, message="m")


class TestSeverityDominance(unittest.TestCase):

    def test_no_findings_is_pass(self):
        v = build_verdict(())
        self.assertEqual(v.severity, "PASS")
        self.assertEqual(v.score, 0)
        self.assertFalse(v.gate_failed)
        self.assertEqual(v.exit_code, 0)

    def test_one_warn_is_warn(self):
        self.assertEqual(build_verdict((finding("SC-004", "WARN"),)).severity, "WARN")

    def test_stacked_warns_never_promote_to_flag(self):
        v = build_verdict((finding("SC-004", "WARN"), finding("SC-005", "WARN"),
                           finding("SC-003", "WARN")))
        self.assertEqual(v.severity, "WARN")

    def test_flag_dominates_a_pile_of_warns(self):
        v = build_verdict((finding("SC-001", "FLAG"), finding("SC-004", "WARN"),
                           finding("SC-005", "INFO")))
        self.assertEqual(v.severity, "FLAG")

    def test_info_alone_is_info_not_pass(self):
        self.assertEqual(build_verdict((finding("SC-005", "INFO"),)).severity, "INFO")


class TestScore(unittest.TestCase):

    def test_score_is_capped_at_one_hundred(self):
        many = tuple(finding("SC-001", "FLAG", subject="d%d" % i) for i in range(6))
        self.assertEqual(build_verdict(many).score, 100)

    def test_score_grows_with_severity(self):
        self.assertGreater(score_of((finding("SC-001", "FLAG"),)),
                           score_of((finding("SC-004", "WARN"),)))
        self.assertGreater(score_of((finding("SC-004", "WARN"),)),
                           score_of((finding("SC-005", "INFO"),)))

    def test_identical_finding_counts_once(self):
        one = score_of((finding("SC-001", "FLAG"),))
        two = score_of((finding("SC-001", "FLAG"), finding("SC-001", "FLAG")))
        self.assertEqual(one, two)

    def test_a_second_affected_cohort_scores_higher(self):
        one = score_of((finding("SC-001", "FLAG", subject="2026-11-06"),))
        two = score_of((finding("SC-001", "FLAG", subject="2026-11-06"),
                        finding("SC-001", "FLAG", subject="2026-11-07")))
        self.assertGreater(two, one)


class TestGate(unittest.TestCase):

    def test_rank_table_is_explicit_and_ordered(self):
        self.assertEqual(SEVERITY_RANK, {"PASS": 0, "INFO": 1, "WARN": 2, "FLAG": 3})

    def test_fail_on_warn_fails_flags_and_warns(self):
        self.assertTrue(should_fail("FLAG", "WARN"))
        self.assertTrue(should_fail("WARN", "WARN"))
        self.assertFalse(should_fail("INFO", "WARN"))
        self.assertFalse(should_fail("PASS", "WARN"))

    def test_fail_on_flag_ignores_warns(self):
        self.assertTrue(should_fail("FLAG", "FLAG"))
        self.assertFalse(should_fail("WARN", "FLAG"))

    def test_gate_failure_sets_exit_one(self):
        v = build_verdict((finding("SC-001", "FLAG"),), fail_on="WARN")
        self.assertTrue(v.gate_failed)
        self.assertEqual(v.exit_code, 1)

    def test_warn_passes_a_flag_only_gate(self):
        v = build_verdict((finding("SC-004", "WARN"),), fail_on="FLAG")
        self.assertFalse(v.gate_failed)
        self.assertEqual(v.exit_code, 0)

    def test_unknown_fail_on_raises(self):
        with self.assertRaises(ValueError):
            should_fail("WARN", "LOUD")


if __name__ == "__main__":
    unittest.main()
