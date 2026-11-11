"""The five rules, each with a positive and a negative control.

A rule with no negative control is a rule whose false-positive rate is unknown,
and one of these (SV-003) exists specifically to survive an evasion that defeats
another (SV-001) — so it must be tested both ways against the same family of data.
"""

from __future__ import annotations

import unittest

from fixtures import farm_pair, make_item, make_payload

from starvelocity import rules
from starvelocity.delta import compute_deltas
from starvelocity.model import parse_payload


def _pair(prior_items, later_items, hours=24.0):
    prior = parse_payload(make_payload(prior_items))
    later = parse_payload(make_payload(later_items))
    return prior, later, compute_deltas(prior, later, hours)


FARM_PRIOR = [
    make_item("hacker/a", 480, created="2026-11-06"),
    make_item("hacker/b", 481, created="2026-11-06"),
    make_item("hacker/c", 481, created="2026-11-06"),
    make_item("hacker/d", 480, created="2026-11-06"),
]
FARM_LATER = [
    make_item("hacker/a", 774, created="2026-11-06"),
    make_item("hacker/b", 773, created="2026-11-06"),
    make_item("hacker/c", 773, created="2026-11-06"),
    make_item("hacker/d", 775, created="2026-11-06"),
]


class SpreadWindowTest(unittest.TestCase):
    def test_absolute_floor_wins_on_a_small_delta(self):
        self.assertEqual(rules.spread_window([20, 21]), rules.DRIP_SPREAD_ABS)

    def test_ratio_wins_on_a_large_delta(self):
        window = rules.spread_window([2000, 2010])
        self.assertGreaterEqual(window, 40.0)

    def test_empty_is_zero(self):
        self.assertEqual(rules.spread_window([]), 0.0)


class DripClusterTest(unittest.TestCase):
    def test_fires_on_the_four_repo_drip(self):
        _, _, ds = _pair(FARM_PRIOR, FARM_LATER)
        found = rules.drip_cluster(ds)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].code, "SV-001")
        self.assertEqual(found[0].severity, rules.FLAG)
        self.assertEqual(len(found[0].repos), 4)
        self.assertIn("292", found[0].message)

    def test_does_not_fire_when_every_delta_differs(self):
        _, _, ds = _pair(
            [make_item("a/1", 100), make_item("b/2", 200), make_item("c/3", 300)],
            [make_item("a/1", 340), make_item("b/2", 530), make_item("c/3", 611)])
        self.assertEqual(rules.drip_cluster(ds), [])

    def test_two_matching_repos_are_not_a_cluster(self):
        _, _, ds = _pair(
            [make_item("a/1", 100), make_item("b/2", 200)],
            [make_item("a/1", 392), make_item("b/2", 492)])
        self.assertEqual(rules.drip_cluster(ds), [])

    def test_small_gains_are_ignored(self):
        _, _, ds = _pair(
            [make_item("a/1", 100), make_item("b/2", 100), make_item("c/3", 100)],
            [make_item("a/1", 101), make_item("b/2", 101), make_item("c/3", 101)])
        self.assertEqual(rules.drip_cluster(ds), [])

    def test_ignores_repos_absent_from_the_prior_snapshot(self):
        _, _, ds = _pair([make_item("a/1", 100)], [make_item("a/1", 392),
                                                   make_item("b/2", 492),
                                                   make_item("c/3", 592)])
        self.assertEqual(rules.drip_cluster(ds), [])


class ForklessGainTest(unittest.TestCase):
    def test_fires_on_a_gain_with_zero_forks_both_sides(self):
        _, _, ds = _pair([make_item("a/1", 480)], [make_item("a/1", 774)])
        found = rules.forkless_gain(ds)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].code, "SV-002")
        self.assertEqual(found[0].severity, rules.FLAG)

    def test_does_not_fire_when_forks_moved(self):
        _, _, ds = _pair([make_item("a/1", 480, forks=0)],
                         [make_item("a/1", 774, forks=3)])
        self.assertEqual(rules.forkless_gain(ds), [])

    def test_does_not_fire_below_the_gain_floor(self):
        _, _, ds = _pair([make_item("a/1", 10)], [make_item("a/1", 40)])
        self.assertEqual(rules.forkless_gain(ds), [])

    def test_does_not_fire_on_a_repo_that_already_had_forks(self):
        _, _, ds = _pair([make_item("a/1", 480, forks=12)],
                         [make_item("a/1", 774, forks=12)])
        self.assertEqual(rules.forkless_gain(ds), [])


class StaggeredPlateauTest(unittest.TestCase):
    def test_fires_when_counts_converge_from_different_origins(self):
        # The evasion SV-001 cannot see: counts land on 773/774/775, but the
        # gains are 473/374/275, so no two deltas match.
        _, _, ds = _pair([make_item("a/1", 300), make_item("b/2", 400),
                          make_item("c/3", 500)],
                         [make_item("a/1", 773), make_item("b/2", 774),
                          make_item("c/3", 775)])
        found = rules.staggered_plateau(ds)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].code, "SV-003")
        self.assertEqual(found[0].severity, rules.FLAG)
        self.assertEqual(len(found[0].repos), 3)

    def test_does_not_fire_on_identical_deltas(self):
        # Identical gains are SV-001's evidence; SV-003 must not double-count it.
        _, _, ds = _pair(FARM_PRIOR, FARM_LATER)
        self.assertEqual(rules.staggered_plateau(ds), [])

    def test_does_not_fire_when_counts_are_far_apart(self):
        _, _, ds = _pair([make_item("a/1", 100), make_item("b/2", 200),
                          make_item("c/3", 300)],
                         [make_item("a/1", 373), make_item("b/2", 574),
                          make_item("c/3", 775)])
        self.assertEqual(rules.staggered_plateau(ds), [])


class SameDayCohortTest(unittest.TestCase):
    def test_fires_when_a_majority_of_one_day_shares_a_delta(self):
        prior = [make_item(f"c/{i}", 100, created="2026-11-06") for i in range(3)]
        prior += [make_item(f"o/{i}", 100 + i, created="2026-11-06") for i in range(3)]
        later = [make_item(f"c/{i}", 392, created="2026-11-06") for i in range(3)]
        later += [make_item(f"o/{i}", 101 + i, created="2026-11-06") for i in range(3)]
        _, _, ds = _pair(prior, later)
        found = rules.same_day_cohort(ds)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].code, "SV-004")
        self.assertEqual(found[0].severity, rules.WARN)
        self.assertIn("2026-11-06", found[0].message)

    def test_fires_on_the_measured_4_of_7_cohort(self):
        # The shape today's real payload produced: 7 repos created 2026-11-06,
        # 4 of them on the same +292..+295 drip. Fixtures did not contain this;
        # the live run did, so it is pinned here.
        prior, later = [], []
        for index, (start, gain) in enumerate(
                [(480, 294), (481, 292), (481, 292), (480, 295),
                 (1509, 235), (1952, 61), (1067, 34)]):
            name = f"day6/{index}"
            prior.append(make_item(name, start, created="2026-11-06"))
            later.append(make_item(name, start + gain, created="2026-11-06"))
        _, _, ds = _pair(prior, later)
        found = rules.same_day_cohort(ds)
        self.assertEqual(len(found), 1)
        self.assertEqual(len(found[0].repos), 4)
        self.assertIn("57%", found[0].message)

    def test_does_not_fire_without_a_cohort_of_five(self):
        _, _, ds = _pair(FARM_PRIOR, FARM_LATER)  # cohort of 4
        self.assertEqual(rules.same_day_cohort(ds), [])

    def test_does_not_fire_when_the_day_is_ordinary(self):
        prior = [make_item(f"o/{i}", 100 + i * 7, created="2026-11-06") for i in range(6)]
        later = [make_item(f"o/{i}", 110 + i * 11, created="2026-11-06") for i in range(6)]
        _, _, ds = _pair(prior, later)
        self.assertEqual(rules.same_day_cohort(ds), [])

    def test_unknown_creation_day_is_not_its_own_cohort(self):
        prior = [make_item(f"u/{i}", 100, created="") for i in range(6)]
        later = [make_item(f"u/{i}", 392, created="") for i in range(6)]
        _, _, ds = _pair(prior, later)
        self.assertEqual(rules.same_day_cohort(ds), [])


class BandDriftTest(unittest.TestCase):
    def test_fires_when_the_floor_moved(self):
        prior, later, ds = _pair(
            [make_item("a/1", 480), make_item("b/2", 900)],
            [make_item("a/1", 773), make_item("b/2", 1200)])
        found = rules.band_drift(prior, later)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].code, "SV-005")
        self.assertEqual(found[0].severity, rules.INFO)
        self.assertEqual(found[0].repos, ())
        self.assertIn("+293", found[0].message)

    def test_does_not_fire_when_the_floor_held(self):
        prior, later, _ = _pair(
            [make_item("a/1", 480), make_item("b/2", 900)],
            [make_item("a/1", 480), make_item("b/2", 1200)])
        self.assertEqual(rules.band_drift(prior, later), [])

    def test_does_not_fire_on_a_small_shift(self):
        prior, later, _ = _pair(
            [make_item("a/1", 480), make_item("b/2", 900)],
            [make_item("a/1", 505), make_item("b/2", 1200)])
        self.assertEqual(rules.band_drift(prior, later), [])

    def test_does_not_fire_when_a_floor_is_unmeasured(self):
        prior, later, _ = _pair([make_item("a/1", 480), make_item("b/2", 900)],
                                [make_item("a/1", 773), make_item("b/2", 1200)])
        blank = [make_item("a/1", 0), make_item("b/2", 1200)]
        del blank[0]["stargazers_count"]
        self.assertEqual(rules.band_drift(prior, parse_payload(make_payload(blank))), [])


class EvaluateTest(unittest.TestCase):
    def test_orders_findings_by_severity_then_code(self):
        prior, later = farm_pair()
        ds = compute_deltas(parse_payload(prior), parse_payload(later), 24.0)
        found = rules.evaluate(parse_payload(prior), parse_payload(later), ds)
        codes = [f.code for f in found]
        self.assertEqual(codes[0], "SV-001")
        ranks = [rules.SEVERITY_RANK[f.severity] for f in found]
        self.assertEqual(ranks, sorted(ranks, reverse=True))

    def test_a_clean_pair_produces_no_flag_or_warn(self):
        prior = [make_item("a/1", 500, forks=50, created="2026-11-01"),
                 make_item("b/2", 900, forks=90, created="2026-11-02"),
                 make_item("c/3", 1200, forks=120, created="2026-11-03"),
                 make_item("d/4", 1400, forks=140, created="2026-11-04"),
                 make_item("e/5", 1800, forks=180, created="2026-11-05")]
        later = [make_item("a/1", 517, forks=53, created="2026-11-01"),
                 make_item("b/2", 981, forks=96, created="2026-11-02"),
                 make_item("c/3", 1333, forks=131, created="2026-11-03"),
                 make_item("d/4", 1622, forks=150, created="2026-11-04"),
                 make_item("e/5", 1909, forks=190, created="2026-11-05")]
        prior_s, later_s, ds = _pair(prior, later)
        found = rules.evaluate(prior_s, later_s, ds)
        self.assertEqual([f for f in found if f.severity in (rules.FLAG, rules.WARN)], [])


if __name__ == "__main__":
    unittest.main()