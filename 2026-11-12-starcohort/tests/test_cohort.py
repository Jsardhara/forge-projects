"""Cohort census contract: grouping, core membership, band geometry."""
import unittest

from fixtures import clean_corpus, farm_corpus, make_item

from starcohort.cohort import CohortStats, build_census
from starcohort.model import Corpus, Repo


def corpus(items):
    return Corpus(repos=tuple(
        Repo(full_name=i["full_name"], stars=i["stargazers_count"],
             forks=i.get("forks_count"), issues=i.get("open_issues_count"),
             created_at=i["created_at"], created_day=i["created_at"][:10] or None)
        for i in items), total_count=len(items), incomplete_results=False,
        source_path="fixture")


class TestBuildCensus(unittest.TestCase):

    def setUp(self):
        self.census = build_census(corpus(farm_corpus()))

    def test_one_cohort_per_creation_day_sorted_ascending(self):
        days = [c.day for c in self.census.cohorts]
        self.assertEqual(days, sorted(days))
        self.assertEqual(days, ["2026-11-05", "2026-11-06", "2026-11-07",
                                "2026-11-08", "2026-11-09", "2026-11-10"])

    def test_cohort_lookup_by_day(self):
        c = self.census.cohort("2026-11-06")
        self.assertIsNotNone(c)
        self.assertEqual(c.size, 30)
        self.assertIsNone(self.census.cohort("1999-01-01"))

    def test_core_is_the_zero_fork_members_only(self):
        c = self.census.cohort("2026-11-06")
        self.assertEqual(c.core_size, 26)
        self.assertAlmostEqual(c.core_ratio, 26 / 30, places=6)

    def test_core_band_geometry(self):
        c = self.census.cohort("2026-11-06")
        self.assertEqual(c.core_min, 1200)
        self.assertEqual(c.core_max, 1300)
        self.assertEqual(c.core_span, 100)
        self.assertEqual(c.core_median, 1250.0)

    def test_cohort_span_covers_honest_members_too(self):
        c = self.census.cohort("2026-11-06")
        self.assertEqual(c.cohort_span, 845)

    def test_corpus_extent_recorded(self):
        self.assertEqual(self.census.corpus_min_stars, 1200)
        self.assertEqual(self.census.corpus_max_stars, 6482)

    def test_cohort_touching_the_corpus_floor_is_pinned(self):
        self.assertTrue(self.census.cohort("2026-11-06").pinned)

    def test_cohort_above_the_floor_is_not_pinned(self):
        self.assertFalse(self.census.cohort("2026-11-07").pinned)

    def test_cohort_without_zero_fork_members_has_no_band(self):
        c = self.census.cohort("2026-11-05")
        self.assertEqual(c.core_size, 0)
        self.assertEqual(c.core_ratio, 0.0)
        self.assertIsNone(c.core_min)
        self.assertIsNone(c.core_span)
        self.assertIsNone(c.core_median)

    def test_undated_rows_are_not_silently_dropped(self):
        items = farm_corpus() + [make_item("nodate/x", stars=1, created="")]
        census = build_census(corpus(items))
        self.assertEqual(len(census.undated), 1)
        self.assertEqual(census.undated[0].full_name, "nodate/x")

    def test_clean_corpus_has_no_core_anywhere(self):
        census = build_census(corpus(clean_corpus()))
        self.assertTrue(all(c.core_size == 0 for c in census.cohorts))

    def test_median_of_even_sized_core_is_the_mean_of_the_middle_pair(self):
        items = [make_item("z/a", stars=10, forks=0, created="2026-11-06T00:00:00Z"),
                 make_item("z/b", stars=20, forks=0, created="2026-11-06T00:00:00Z")]
        c = build_census(corpus(items)).cohort("2026-11-06")
        self.assertEqual(c.core_median, 15)

    def test_missing_fork_count_is_not_treated_as_zero(self):
        items = [make_item("z/a", stars=10, forks=None, created="2026-11-06T00:00:00Z")]
        c = build_census(corpus(items)).cohort("2026-11-06")
        self.assertEqual(c.core_size, 0)
        self.assertEqual(c.unmeasured_forks, 1)

    def test_single_member_cohort_has_zero_span(self):
        c = build_census(corpus(clean_corpus())).cohort("2026-11-05")
        self.assertEqual(c.cohort_span, 0)

    def test_core_helper_returns_the_zero_fork_members(self):
        c = self.census.cohort("2026-11-06")
        core = self.census.core(c)
        self.assertEqual(len(core), 26)
        self.assertTrue(all(repo.forks == 0 for repo in core))


class TestCohortStatsShape(unittest.TestCase):

    def test_stats_are_immutable(self):
        c = build_census(corpus(farm_corpus())).cohort("2026-11-06")
        self.assertIsInstance(c, CohortStats)
        with self.assertRaises(Exception):
            c.size = 1


if __name__ == "__main__":
    unittest.main()
