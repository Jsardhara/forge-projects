"""The three-state verdict: origins, not domains. Measurement, not vibes."""

import datetime as dt
import unittest

from fixtures import mk_item
from xconfirm.cluster import Cluster, cluster_items
from xconfirm.verdict import (
    CORROBORATED,
    SINGLE_SOURCE,
    UNMEASURED,
    assess_cluster,
    run_exit_code,
    summarise,
)

UTC = dt.timezone.utc
CUTOFF = dt.datetime(2026, 11, 14, tzinfo=UTC)


def cluster_of(*items):
    return cluster_items(list(items))[0]


class TestAssessCluster(unittest.TestCase):
    def test_two_domains_two_origins_is_corroborated(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://www.nbcnews.com/a", published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "FAA halts flights nationwide ground stop extended", "https://www.techcrunch.com/b", published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        v = assess_cluster(cluster_of(a, b), frozenset())
        self.assertEqual(v.state, CORROBORATED)
        self.assertEqual(v.origins, ("nbcnews.com", "techcrunch.com"))
        self.assertEqual(v.outlets, ("nbcnews.com", "techcrunch.com"))

    def test_same_domain_twice_is_one_outlet(self):
        a = mk_item("a", "Nvidia halves GPU output after Huang exits", "https://techcrunch.com/a", published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "Nvidia halves GPU output after Huang exits, sources say", "https://www.techcrunch.com/b", published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        v = assess_cluster(cluster_of(a, b), frozenset())
        self.assertEqual(v.state, SINGLE_SOURCE)
        self.assertEqual(len(v.outlets), 1)
        self.assertIn("2 items, 1 outlet", v.headline_note)

    def test_two_outlets_one_origin_is_single_source(self):
        a = mk_item("a", "Nvidia third affair Huang agrees to testify", "https://reuters.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "Nvidia third affair Huang agrees to testify shortly", "https://cointelegraph.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC),
                    text="<p>The story was first reported by Reuters.</p>")
        v = assess_cluster(cluster_of(a, b), frozenset())
        self.assertEqual(v.state, SINGLE_SOURCE)
        self.assertEqual(len(v.outlets), 2)
        self.assertEqual(v.origins, ("reuters",))
        self.assertIn("2 outlets, 1 origin", v.headline_note)

    def test_wire_own_domain_normalises_to_the_wire(self):
        a = mk_item("a", "Nvidia third affair Huang agrees to testify", "https://www.reuters.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        self.assertEqual(assess_cluster(cluster_of(a), frozenset()).origins, ("reuters",))

    def test_origin_is_the_wire_not_the_republisher(self):
        a = mk_item("a", "Nvidia third affair Huang agrees to testify", "https://techcrunch.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC), text="according to Reuters")
        b = mk_item("b", "Nvidia third affair Huang agrees to testify shortly", "https://cointelegraph.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC), text="Reuters reports")
        v = assess_cluster(cluster_of(a, b), frozenset())
        self.assertEqual(v.state, SINGLE_SOURCE)
        self.assertEqual(v.origins, ("reuters",))

    def test_stale_payload_is_unmeasured_not_clean(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a", payload="ct",
                    published=dt.datetime(2026, 11, 12, 4, tzinfo=UTC))
        b = mk_item("b", "FAA halts flights nationwide ground stop extended", "https://cnn.com/b", payload="ct",
                    published=dt.datetime(2026, 11, 12, 3, tzinfo=UTC))
        v = assess_cluster(cluster_of(a, b), frozenset({"ct"}))
        self.assertEqual(v.state, UNMEASURED)
        self.assertIn("stale", v.reason)

    def test_stale_item_cannot_corroborate_a_fresh_one(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a", payload="old",
                    published=dt.datetime(2026, 11, 12, 4, tzinfo=UTC))
        b = mk_item("b", "FAA halts flights nationwide ground stop extended", "https://cnn.com/b", payload="new",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        v = assess_cluster(cluster_of(a, b), frozenset({"old"}))
        self.assertEqual(v.state, SINGLE_SOURCE)
        self.assertEqual(v.outlets, ("cnn.com",))
        self.assertIn("excluded", v.reason)

    def test_no_resolvable_outlet_is_unmeasured(self):
        a = mk_item("a", "Ask HN what should I build", "", published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "Ask HN what should I build next", "", published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        v = assess_cluster(cluster_of(a, b), frozenset())
        self.assertEqual(v.state, UNMEASURED)
        self.assertIn("outlet", v.reason)

    def test_unmeasured_item_excluded_from_outlet_count(self):
        a = mk_item("a", "Ask HN what should I build", "", published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "Ask HN what should I build next", "https://news.ycombinator.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        v = assess_cluster(cluster_of(a, b), frozenset())
        self.assertEqual(v.outlets, ("ycombinator.com",))
        self.assertEqual(v.state, SINGLE_SOURCE)

    def test_hot_flag_from_points(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC), points=1450)
        v = assess_cluster(cluster_of(a), frozenset(), hot_threshold=200)
        self.assertTrue(v.hot)

    def test_not_hot_below_threshold(self):
        a = mk_item("a", "Kindle Colorsoft review", "https://nbcnews.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC), points=120)
        self.assertFalse(assess_cluster(cluster_of(a), frozenset()).hot)

    def test_single_item_note_is_singular(self):
        a = mk_item("a", "Kindle Colorsoft review", "https://techcrunch.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        v = assess_cluster(cluster_of(a), frozenset())
        self.assertEqual(v.headline_note, "1 item, 1 outlet")

    def test_verdict_is_frozen(self):
        v = assess_cluster(cluster_of(mk_item(published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))), frozenset())
        with self.assertRaises(Exception):
            v.state = "MUTATED"  # type: ignore[misc]


class TestExitCode(unittest.TestCase):
    def verdicts(self, *states):
        return [type("V", (), {"state": s})() for s in states]

    def test_partial_unmeasured_does_not_tank_the_run(self):
        # one Ask-HN thread with no outlet must not invalidate a corroborated brief
        self.assertEqual(run_exit_code(self.verdicts(UNMEASURED, CORROBORATED)), 0)

    def test_unmeasured_plus_single_source_is_one(self):
        self.assertEqual(run_exit_code(self.verdicts(SINGLE_SOURCE, UNMEASURED)), 1)

    def test_measured_without_corroboration_is_one(self):
        self.assertEqual(run_exit_code(self.verdicts(SINGLE_SOURCE, SINGLE_SOURCE)), 1)

    def test_corroboration_is_zero(self):
        self.assertEqual(run_exit_code(self.verdicts(SINGLE_SOURCE, CORROBORATED)), 0)

    def test_nothing_measurable_is_two(self):
        self.assertEqual(run_exit_code(self.verdicts(UNMEASURED, UNMEASURED)), 2)

    def test_no_clusters_is_two(self):
        self.assertEqual(run_exit_code([]), 2)


class TestSummarise(unittest.TestCase):
    def test_counts(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "FAA halts flights nationwide ground stop extended", "https://cnn.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        c = mk_item("c", "Kindle Colorsoft review", "https://techcrunch.com/c",
                    published=dt.datetime(2026, 11, 14, 2, tzinfo=UTC))
        verdicts = [assess_cluster(cl, frozenset()) for cl in cluster_items([a, b, c])]
        counts = summarise(verdicts)
        self.assertEqual(counts[CORROBORATED], 1)
        self.assertEqual(counts[SINGLE_SOURCE], 1)
        self.assertEqual(counts[UNMEASURED], 0)
        self.assertEqual(counts["clusters"], 2)
        self.assertEqual(counts["items"], 3)


if __name__ == "__main__":
    unittest.main()
