import unittest

from starfarm.model import parse_payload
from starfarm.verdict import (
    SEVERITY_RANK, Finding, Hit, aggregate, should_fail, worst,
)
import fixtures


def hit(code, severity, message="m", evidence=(), repos=()):
    return Hit(code=code, severity=severity, message=message,
               evidence=tuple(evidence), repos=tuple(repos))


class SeverityTest(unittest.TestCase):
    def test_worst_is_severity_dominant_not_a_sum(self):
        # Three WARNs must never promote to FLAG (2026-08-29 memguard lesson).
        severity = worst([hit("a", "warn"), hit("b", "warn"), hit("c", "warn")])
        self.assertEqual(severity, "warn")

    def test_one_flag_outranks_many_warnings(self):
        severity = worst([hit("a", "warn"), hit("b", "info"),
                          hit("c", "flag"), hit("d", "warn")])
        self.assertEqual(severity, "flag")

    def test_no_hits_is_clean(self):
        self.assertEqual(worst([]), "clean")

    def test_rank_table_is_explicit_and_ordered(self):
        self.assertLess(SEVERITY_RANK["clean"], SEVERITY_RANK["info"])
        self.assertLess(SEVERITY_RANK["info"], SEVERITY_RANK["warn"])
        self.assertLess(SEVERITY_RANK["warn"], SEVERITY_RANK["flag"])


class GateTest(unittest.TestCase):
    def test_fail_on_warn_fails_a_warning(self):
        self.assertTrue(should_fail("warn", "warn"))

    def test_fail_on_warn_passes_an_info(self):
        self.assertFalse(should_fail("info", "warn"))

    def test_fail_on_flag_passes_a_warning(self):
        self.assertFalse(should_fail("warn", "flag"))

    def test_fail_on_flag_fails_a_flag(self):
        self.assertTrue(should_fail("flag", "flag"))

    def test_clean_never_fails_any_threshold(self):
        for threshold in ("info", "warn", "flag"):
            self.assertFalse(should_fail("clean", threshold))

    def test_unknown_threshold_is_an_error_not_a_silent_pass(self):
        with self.assertRaises(ValueError):
            should_fail("flag", "critical")


class AggregateTest(unittest.TestCase):
    def setUp(self):
        items = fixtures.farm_cluster(11) + fixtures.organic_tail(20)
        self.corpus = parse_payload(fixtures.payload(items))

    def test_flags_are_ordered_first(self):
        findings = aggregate(self.corpus)
        ranks = [SEVERITY_RANK[f.severity] for f in findings]
        self.assertEqual(ranks, sorted(ranks, reverse=True))

    def test_score_is_capped_at_one_hundred(self):
        for finding in aggregate(self.corpus):
            self.assertLessEqual(finding.score, 100)
            self.assertGreaterEqual(finding.score, 0)

    def test_a_clean_repo_scores_zero(self):
        finding = Finding.for_repo(self.corpus.repos[-1], hits=[])
        self.assertEqual(finding.severity, "clean")
        self.assertEqual(finding.score, 0)

    def test_corpus_hits_attach_to_the_repos_they_implicate(self):
        findings = aggregate(self.corpus)
        flagged_names = {f.repo for f in findings if f.severity != "clean"}
        self.assertIn("user0/adobe-acrobat-pro-2026", flagged_names)
        self.assertNotIn("dev0/legit-project-0", flagged_names)

    def test_finding_records_the_codes_it_fired(self):
        finding = Finding.for_repo(
            self.corpus.repos[0],
            hits=[hit("SF-010", "warn"), hit("SF-012", "flag")])
        self.assertEqual(finding.codes, ("SF-010", "SF-012"))


if __name__ == "__main__":
    unittest.main()
