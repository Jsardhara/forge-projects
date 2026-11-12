"""Coverage ledger contract: what the census could and could not measure."""
import unittest

from fixtures import clean_corpus, farm_corpus

from starcohort.coverage import compute_coverage
from starcohort.model import Corpus, Repo


def corpus(items):
    return Corpus(repos=tuple(
        Repo(full_name=i["full_name"], stars=i["stargazers_count"],
             forks=i.get("forks_count"), issues=i.get("open_issues_count"),
             created_at=i["created_at"], created_day=i["created_at"][:10] or None)
        for i in items), total_count=len(items), incomplete_results=False,
        source_path="fixture")


class TestCoverage(unittest.TestCase):

    def test_no_prior_means_coverage_is_unknown_not_zero(self):
        cov = compute_coverage(corpus(farm_corpus()), None)
        self.assertFalse(cov.prior_supplied)
        self.assertIsNone(cov.measurable)
        self.assertIsNone(cov.unmeasurable)
        self.assertIsNone(cov.unmeasurable_ratio)

    def test_prior_present_splits_the_corpus(self):
        later = corpus(farm_corpus())
        prior = corpus(farm_corpus()[:18])
        cov = compute_coverage(later, prior)
        self.assertTrue(cov.prior_supplied)
        self.assertEqual(cov.total, 36)
        self.assertEqual(cov.measurable, 18)
        self.assertEqual(cov.unmeasurable, 18)
        self.assertAlmostEqual(cov.unmeasurable_ratio, 0.5, places=6)

    def test_new_names_are_listed_sorted(self):
        later = corpus(farm_corpus())
        prior = corpus(farm_corpus()[:18])
        cov = compute_coverage(later, prior)
        self.assertEqual(list(cov.new_names), sorted(cov.new_names))
        self.assertEqual(len(cov.new_names), 18)

    def test_prior_rows_absent_from_the_corpus_do_not_inflate_unmeasurable(self):
        later = corpus(clean_corpus())
        prior = corpus(clean_corpus() + farm_corpus()[:5])
        cov = compute_coverage(later, prior)
        self.assertEqual(cov.unmeasurable, 0)
        self.assertEqual(cov.measurable, 8)

    def test_zero_fork_share_of_the_unmeasurable_set(self):
        later = corpus(farm_corpus())
        cov = compute_coverage(later, corpus(farm_corpus()[:18]))
        # unseen = farm rows 18..25 (8 zero-fork) + 4 honest + 6 other-day rows
        self.assertEqual(cov.unmeasurable, 18)
        self.assertEqual(cov.unmeasurable_zero_fork, 8)


if __name__ == "__main__":
    unittest.main()
