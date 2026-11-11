"""Verdict arithmetic.

Two properties are load-bearing and are the two things a plausible-looking
implementation gets wrong: the verdict is the WORST single finding (stacked
warnings never promote to a flag), and the score is a capped magnitude that only
feeds the gate. The flaggy-ness of the exit code comes from an explicit rank
table, never from a string comparison.
"""

from __future__ import annotations

import unittest

from starvelocity import rules
from starvelocity.rules import Finding
from starvelocity.verdict import (
    SEVERITY_RANK,
    assess,
    exit_code,
    should_fail,
    unmeasured,
)


def flag(repos, code="SV-001"):
    return Finding(code=code, severity=rules.FLAG, repos=tuple(repos),
                   message="m")


def warn(repos, code="SV-004"):
    return Finding(code=code, severity=rules.WARN, repos=tuple(repos),
                   message="m")


def info(code="SV-005"):
    return Finding(code=code, severity=rules.INFO, repos=(), message="m")


class AssessTest(unittest.TestCase):
    def test_no_findings_is_clear(self):
        summary = assess([])
        self.assertEqual(summary.verdict, "CLEAR")
        self.assertEqual(summary.score, 0)
        self.assertEqual(summary.flagged_repos, ())

    def test_stacked_warnings_do_not_promote_to_a_flag(self):
        summary = assess([warn(["a/1"]), warn(["b/2"]), warn(["c/3"])])
        self.assertEqual(summary.verdict, "WARN")
        self.assertEqual(summary.score, 75)

    def test_one_flag_outranks_many_warnings(self):
        summary = assess([warn(["a/1"]), warn(["b/2"]), flag(["z/9"])])
        self.assertEqual(summary.verdict, "FLAG")

    def test_a_repo_counts_once_at_its_worst_severity(self):
        summary = assess([flag(["a/1"], "SV-001"), flag(["a/1"], "SV-002"),
                          warn(["a/1"])])
        self.assertEqual(summary.flagged_repos, ("a/1",))
        self.assertEqual(summary.score, 55)

    def test_score_is_capped_at_one_hundred(self):
        summary = assess([flag(["a/1"]), flag(["b/2"]), flag(["c/3"])])
        self.assertEqual(summary.score, 100)

    def test_info_alone_is_an_info_verdict_that_does_not_gate_by_default(self):
        summary = assess([info()])
        self.assertEqual(summary.verdict, "INFO")
        self.assertEqual(summary.score, 5)
        self.assertFalse(should_fail(summary, "flag"))

    def test_corpus_findings_count_once_per_code(self):
        summary = assess([info("SV-005"), info("SV-005")])
        self.assertEqual(summary.score, 5)

    def test_counts_report_findings_while_flagged_repos_counts_subjects(self):
        summary = assess([flag(["a/1"]), flag(["a/1"]), warn(["b/2"])])
        self.assertEqual(summary.counts["FLAG"], 2)
        self.assertEqual(summary.counts["WARN"], 1)
        self.assertEqual(summary.flagged_repos, ("a/1",))

    def test_flagged_repos_are_sorted(self):
        summary = assess([flag(["z/9"]), flag(["a/1"])])
        self.assertEqual(summary.flagged_repos, ("a/1", "z/9"))


class ShouldFailTest(unittest.TestCase):
    def test_rank_table_is_explicit_and_ordered(self):
        self.assertLess(SEVERITY_RANK["CLEAR"], SEVERITY_RANK["INFO"])
        self.assertLess(SEVERITY_RANK["INFO"], SEVERITY_RANK["WARN"])
        self.assertLess(SEVERITY_RANK["WARN"], SEVERITY_RANK["FLAG"])

    def test_every_threshold_against_every_verdict(self):
        table = {
            ("FLAG", "flag"): True,
            ("FLAG", "warn"): True,
            ("FLAG", "info"): True,
            ("WARN", "flag"): False,
            ("WARN", "warn"): True,
            ("WARN", "info"): True,
            ("INFO", "flag"): False,
            ("INFO", "warn"): False,
            ("INFO", "info"): True,
            ("CLEAR", "info"): False,
            ("CLEAR", "warn"): False,
            ("CLEAR", "flag"): False,
        }
        for (verdict, threshold), expected in table.items():
            summary = assess([])
            object.__setattr__(summary, "verdict", verdict)
            self.assertIs(should_fail(summary, threshold), expected,
                          f"{verdict} vs {threshold}")

    def test_never_never_fails(self):
        summary = assess([flag(["a/1"])])
        self.assertFalse(should_fail(summary, "never"))

    def test_unknown_threshold_raises(self):
        with self.assertRaises(ValueError):
            should_fail(assess([]), "sometimes")


class UnmeasuredTest(unittest.TestCase):
    def test_unmeasured_is_not_clear_and_exits_two(self):
        summary = unmeasured("interval is 0.0 h")
        self.assertEqual(summary.verdict, "UNMEASURED")
        self.assertIn("interval", summary.reason)
        self.assertEqual(exit_code(summary, "flag"), 2)

    def test_unmeasured_outranks_a_gate_failure(self):
        self.assertEqual(exit_code(unmeasured("no payload"), "never"), 2)

    def test_clear_exits_zero_and_flag_exits_one(self):
        self.assertEqual(exit_code(assess([]), "flag"), 0)
        self.assertEqual(exit_code(assess([flag(["a/1"])]), "flag"), 1)
        self.assertEqual(exit_code(assess([flag(["a/1"])]), "never"), 0)


if __name__ == "__main__":
    unittest.main()