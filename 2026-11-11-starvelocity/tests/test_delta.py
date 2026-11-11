"""Delta computation between two snapshots.

The pair is only meaningful if the two pulls are comparable: an unstated or
non-positive interval makes every per-day figure a guess, so it raises rather than
defaulting. Repos present in only one snapshot are counted as churn, never as a
delta of zero.
"""

from __future__ import annotations

import unittest

from fixtures import LATER_AT, PRIOR_AT, clean_pair, farm_pair, make_item, make_payload

from starvelocity.delta import (
    MIN_INTERVAL_HOURS,
    PairError,
    compute_deltas,
    interval_hours,
)
from starvelocity.model import parse_payload, parse_timestamp


def _deltas(prior, later, hours=24.0):
    return compute_deltas(parse_payload(prior), parse_payload(later), hours)


class IntervalTest(unittest.TestCase):
    def test_one_day(self):
        self.assertAlmostEqual(
            interval_hours(parse_timestamp(PRIOR_AT), parse_timestamp(LATER_AT)), 24.0)

    def test_reverse_order_raises(self):
        with self.assertRaises(PairError):
            interval_hours(parse_timestamp(LATER_AT), parse_timestamp(PRIOR_AT))

    def test_identical_timestamps_raise(self):
        at = parse_timestamp(PRIOR_AT)
        with self.assertRaises(PairError):
            interval_hours(at, at)


class ComputeDeltasTest(unittest.TestCase):
    def test_delta_and_rates(self):
        ds = _deltas(make_payload([make_item("a/b", 100, forks=5, issues=1)]),
                     make_payload([make_item("a/b", 340, forks=6, issues=3)]))
        pair = ds.pairs[0]
        self.assertEqual(pair.delta_stars, 240)
        self.assertEqual(pair.delta_forks, 1)
        self.assertEqual(pair.delta_issues, 2)
        self.assertAlmostEqual(pair.stars_per_day, 240.0)
        self.assertAlmostEqual(pair.relative_growth, 2.4)

    def test_half_day_interval_doubles_the_rate(self):
        ds = _deltas(make_payload([make_item("a/b", 100)]),
                     make_payload([make_item("a/b", 160)]), hours=12.0)
        self.assertAlmostEqual(ds.pairs[0].stars_per_day, 120.0)

    def test_interval_below_the_floor_raises(self):
        with self.assertRaises(PairError):
            _deltas(make_payload([make_item("a/b", 1)]),
                    make_payload([make_item("a/b", 2)]),
                    hours=MIN_INTERVAL_HOURS - 0.01)

    def test_zero_or_negative_interval_raises(self):
        for bad in (0.0, -5.0):
            with self.assertRaises(PairError):
                _deltas(make_payload([make_item("a/b", 1)]),
                        make_payload([make_item("a/b", 2)]), hours=bad)

    def test_relative_growth_is_none_at_zero_prior(self):
        ds = _deltas(make_payload([make_item("a/b", 0)]),
                     make_payload([make_item("a/b", 90)]))
        self.assertIsNone(ds.pairs[0].relative_growth)

    def test_fork_conversion_is_none_without_star_gain(self):
        ds = _deltas(make_payload([make_item("a/b", 50)]),
                     make_payload([make_item("a/b", 50)]))
        self.assertIsNone(ds.pairs[0].fork_conversion)

    def test_fork_conversion_ratio(self):
        ds = _deltas(make_payload([make_item("a/b", 100, forks=10)]),
                     make_payload([make_item("a/b", 200, forks=30)]))
        self.assertAlmostEqual(ds.pairs[0].fork_conversion, 0.2)

    def test_unpaired_repos_are_churn_not_zero_deltas(self):
        ds = _deltas(make_payload([make_item("gone/repo", 900)]),
                     make_payload([make_item("new/repo", 90)]))
        self.assertEqual(ds.pairs, ())
        self.assertEqual(ds.only_prior, ("gone/repo",))
        self.assertEqual(ds.only_later, ("new/repo",))
        self.assertEqual(ds.common_count, 0)
        self.assertEqual(ds.churn_count, 2)

    def test_a_repo_with_an_unmeasured_star_count_gets_no_delta(self):
        # Present in both snapshots but one count is missing: that is not a delta
        # of zero, and it is not churn either. It is dropped, silently to the
        # reader but never counted as a measurement.
        blank = make_item("a/two", 0)
        del blank["stargazers_count"]
        ds = _deltas(make_payload([make_item("a/one", 100), make_item("a/two", 50)]),
                     make_payload([make_item("a/one", 150, forks=2), blank]))
        self.assertEqual([p.full_name for p in ds.pairs], ["a/one"])
        self.assertEqual(ds.only_prior, ())
        self.assertEqual(ds.only_later, ())

    def test_pairs_are_sorted_for_deterministic_output(self):
        prior, later = clean_pair()
        ds = _deltas(prior, later)
        names = [p.full_name for p in ds.pairs]
        self.assertEqual(names, sorted(names))

    def test_median_delta_of_the_farm_pair(self):
        prior, later = farm_pair()
        ds = _deltas(prior, later)
        self.assertEqual(ds.common_count, 8)
        self.assertEqual(ds.median_delta, 294.5)

    def test_median_delta_of_an_empty_pair_is_none(self):
        self.assertIsNone(_deltas(make_payload([]), make_payload([])).median_delta)


if __name__ == "__main__":
    unittest.main()