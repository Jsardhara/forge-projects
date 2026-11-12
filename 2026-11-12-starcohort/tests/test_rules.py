"""Rule contract. Each rule must fire on its own positive and stay silent on its negative."""
import unittest

from fixtures import clean_corpus, farm_corpus, make_item

from starcohort.cohort import build_census
from starcohort.coverage import compute_coverage
from starcohort.model import Corpus, Repo
from starcohort.rules import RuleParams, evaluate, codes


def corpus(items):
    return Corpus(repos=tuple(
        Repo(full_name=i["full_name"], stars=i["stargazers_count"],
             forks=i.get("forks_count"), issues=i.get("open_issues_count"),
             created_at=i["created_at"], created_day=i["created_at"][:10] or None)
        for i in items), total_count=len(items), incomplete_results=False,
        source_path="fixture")


def run(items, prior_items=None, params=None):
    body = corpus(items)
    prior = corpus(prior_items) if prior_items is not None else None
    census = build_census(body)
    cov = compute_coverage(body, prior)
    return evaluate(census, cov, params or RuleParams())


class TestZeroForkCohort(unittest.TestCase):

    def test_fires_on_a_majority_zero_fork_cohort(self):
        found = [f for f in run(farm_corpus()) if f.code == "SC-001"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "FLAG")
        self.assertEqual(found[0].subject, "2026-11-06")

    def test_silent_on_a_corpus_where_every_row_has_forks(self):
        self.assertEqual([f for f in run(clean_corpus()) if f.code == "SC-001"], [])

    def test_small_cohort_is_below_the_evidence_floor(self):
        items = [make_item("t/%d" % i, stars=100 + i, forks=0,
                           created="2026-11-06T00:00:00Z") for i in range(3)]
        self.assertEqual([f for f in run(items) if f.code == "SC-001"], [])

    def test_unmeasured_fork_counts_are_not_zero_forks(self):
        items = [make_item("t/%d" % i, stars=100 + i, forks=None,
                           created="2026-11-06T00:00:00Z") for i in range(8)]
        self.assertEqual([f for f in run(items) if f.code == "SC-001"], [])


class TestBandCompression(unittest.TestCase):

    def test_fires_when_the_core_band_is_a_sliver_of_the_corpus(self):
        found = [f for f in run(farm_corpus()) if f.code == "SC-002"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "FLAG")

    def test_silent_when_the_core_band_spans_the_corpus(self):
        items = [make_item("t/%d" % i, stars=1000 + i * 900, forks=0,
                           created="2026-11-06T00:00:00Z") for i in range(6)]
        self.assertEqual([f for f in run(items) if f.code == "SC-002"], [])

    def test_threshold_is_configurable(self):
        items = [make_item("t/%d" % i, stars=1000 + i * 90, forks=0,
                           created="2026-11-06T00:00:00Z") for i in range(6)]
        items.append(make_item("outlier/row", stars=5000, forks=40,
                               created="2026-11-05T00:00:00Z"))
        loose = RuleParams(span_ratio=0.50)
        tight = RuleParams(span_ratio=0.01)
        self.assertTrue([f for f in run(items, params=loose) if f.code == "SC-002"])
        self.assertFalse([f for f in run(items, params=tight) if f.code == "SC-002"])


class TestCoverageDegradation(unittest.TestCase):

    def test_moderate_blindness_warns(self):
        found = [f for f in run(farm_corpus(), farm_corpus()[:18]) if f.code == "SC-003"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "WARN")
        self.assertIn("18/36", found[0].message)

    def test_severe_blindness_flags(self):
        found = [f for f in run(farm_corpus(), farm_corpus()[:4]) if f.code == "SC-003"]
        self.assertEqual(found[0].severity, "FLAG")

    def test_low_blindness_is_silent(self):
        found = [f for f in run(farm_corpus(), farm_corpus()[:28]) if f.code == "SC-003"]
        self.assertEqual(found, [])

    def test_absent_without_a_prior(self):
        self.assertEqual([f for f in run(farm_corpus()) if f.code == "SC-003"], [])


class TestFloorPinning(unittest.TestCase):

    def test_fires_when_the_core_sits_on_the_corpus_floor(self):
        found = [f for f in run(farm_corpus()) if f.code == "SC-004"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "WARN")
        self.assertIn(">=", found[0].message)

    def test_silent_when_the_core_sits_above_the_floor(self):
        items = [make_item("t/%d" % i, stars=1200 + i * 10, forks=0,
                           created="2026-11-06T00:00:00Z") for i in range(6)]
        items.append(make_item("floor/row", stars=100, forks=9,
                               created="2026-11-05T00:00:00Z"))
        self.assertEqual([f for f in run(items) if f.code == "SC-004"], [])


class TestCohortDominance(unittest.TestCase):

    def test_reports_an_info_when_one_day_dominates_the_corpus(self):
        found = [f for f in run(farm_corpus()) if f.code == "SC-005"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, "INFO")

    def test_silent_on_a_spread_corpus(self):
        self.assertEqual([f for f in run(clean_corpus()) if f.code == "SC-005"], [])


class TestEvaluateShape(unittest.TestCase):

    def test_clean_corpus_produces_no_findings_at_all(self):
        self.assertEqual(run(clean_corpus()), ())

    def test_findings_are_immutable_and_ordered_by_severity(self):
        found = run(farm_corpus(), farm_corpus()[:18])
        self.assertGreater(len(found), 1)
        ranks = [{"PASS": 0, "INFO": 1, "WARN": 2, "FLAG": 3}[f.severity] for f in found]
        self.assertEqual(ranks, sorted(ranks, reverse=True))

    def test_codes_helper_lists_the_codes_present(self):
        found = run(farm_corpus())
        self.assertEqual(codes(found), ["SC-001", "SC-002", "SC-004", "SC-005"])

    def test_every_finding_carries_a_subject_and_a_message(self):
        for f in run(farm_corpus(), farm_corpus()[:18]):
            self.assertTrue(f.subject)
            self.assertTrue(f.message)

    def test_a_corpus_with_no_star_spread_does_not_divide_by_zero(self):
        items = [make_item("flat/%d" % i, stars=500, forks=0,
                           created="2026-11-06T00:00:00Z") for i in range(6)]
        found = run(items)
        self.assertEqual([f for f in found if f.code == "SC-002"], [])


if __name__ == "__main__":
    unittest.main()
