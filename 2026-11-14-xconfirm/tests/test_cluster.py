"""Clustering: a story, not a keyword. Deterministic and auditable."""

import unittest

from fixtures import mk_item
from xconfirm.cluster import (
    cluster_items,
    overlap,
    similarity,
    tokens,
)


class TestTokens(unittest.TestCase):
    def test_lowercased_and_stopworded(self):
        self.assertEqual(tokens("The Nvidia Story"), ("nvidia", "story"))

    def test_punctuation_stripped(self):
        self.assertIn("gpu", tokens("Nvidia's GPU: cut!"))

    def test_numbers_kept_with_scale(self):
        self.assertIn("$11.4m", tokens("$11.4M in Nvidia hardware vanishes"))

    def test_short_tokens_dropped(self):
        self.assertEqual(tokens("a to be of it"), ())

    def test_duplicates_removed_order_kept(self):
        self.assertEqual(tokens("nvidia cut nvidia"), ("nvidia", "cut"))

    def test_empty(self):
        self.assertEqual(tokens(""), ())


class TestSimilarity(unittest.TestCase):
    def test_identical(self):
        self.assertAlmostEqual(similarity(tokens("nvidia halves gpu output"), tokens("nvidia halves gpu output")), 1.0)

    def test_disjoint(self):
        self.assertAlmostEqual(similarity(tokens("nvidia gpu output"), tokens("kindle colorsoft reader")), 0.0)

    def test_partial(self):
        s = similarity(tokens("nvidia halves gpu output"), tokens("nvidia gpu output cut"))
        self.assertEqual(round(s, 4), 0.6)

    def test_overlap_reports_shared_tokens(self):
        shared = overlap(tokens("nvidia halves gpu output"), tokens("nvidia gpu output cut"))
        self.assertEqual(shared, frozenset({"nvidia", "gpu", "output"}))

    def test_empty_title_never_similar(self):
        self.assertAlmostEqual(similarity((), ("nvidia",)), 0.0)


class TestClusterItems(unittest.TestCase):
    def test_same_story_two_outlets_clusters(self):
        a = mk_item("a", "Nvidia halves GPU output after Huang exits", "https://www.nbcnews.com/a")
        b = mk_item("b", "Nvidia halves GPU output after Huang exits, sources say", "https://www.techcrunch.com/b")
        clusters = cluster_items([a, b])
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0].items), 2)

    def test_single_shared_token_does_not_cluster(self):
        a = mk_item("a", "Huang agrees to testify", "https://techcrunch.com/a")
        b = mk_item("b", "Democrats launch Nvidia investigation", "https://techcrunch.com/b")
        clusters = cluster_items([a, b])
        self.assertEqual(len(clusters), 2)

    def test_distinct_stories_stay_apart(self):
        a = mk_item("a", "Amazon launches Kindle Colorsoft e-reader", "https://techcrunch.com/a")
        b = mk_item("b", "FAA halts flights nationwide ground stop", "https://nbcnews.com/b")
        self.assertEqual(len(cluster_items([a, b])), 2)

    def test_matched_tokens_are_recorded_per_pair(self):
        a = mk_item("a", "Nvidia halves GPU output after Huang exits", "https://a.com/x")
        b = mk_item("b", "Nvidia halves GPU output after Huang exits", "https://b.com/y")
        cluster = cluster_items([a, b])[0]
        self.assertEqual(len(cluster.links), 1)
        link = cluster.links[0]
        self.assertEqual(link.a, "a")
        self.assertEqual(link.b, "b")
        self.assertIn("nvidia", link.shared)
        self.assertGreaterEqual(link.similarity, 0.5)

    def test_cluster_id_is_stable_across_input_order(self):
        a = mk_item("a", "Nvidia halves GPU output after Huang exits", "https://a.com/x", points=10)
        b = mk_item("b", "Nvidia halves GPU output after Huang exits", "https://b.com/y", points=20)
        c = mk_item("c", "Kindle Colorsoft review", "https://c.com/z")
        first = [cl.cluster_id for cl in cluster_items([a, b, c])]
        second = [cl.cluster_id for cl in cluster_items([c, b, a])]
        self.assertEqual(sorted(first), sorted(second))
        self.assertEqual(len(set(first)), 2)

    def test_deterministic_across_repeated_calls(self):
        items = [mk_item(str(i), "Nvidia halves GPU output after Huang exits", f"https://o{i}.com/x") for i in range(4)]
        runs = {tuple(cl.cluster_id for cl in cluster_items(items)) for _ in range(3)}
        self.assertEqual(len(runs), 1)

    def test_max_points_is_kept(self):
        a = mk_item("a", "Nvidia halves GPU output after Huang exits", "https://a.com/x", points=12)
        b = mk_item("b", "Nvidia halves GPU output after Huang exits today", "https://b.com/y", points=1450)
        self.assertEqual(cluster_items([a, b])[0].max_points, 1450)

    def test_items_without_points_do_not_break_max(self):
        a = mk_item("a", "Nvidia halves GPU output after Huang exits", "https://a.com/x", points=None)
        b = mk_item("b", "Nvidia halves GPU output after Huang exits today", "https://b.com/y", points=None)
        self.assertIsNone(cluster_items([a, b])[0].max_points)

    def test_min_shared_threshold_respected(self):
        a = mk_item("a", "Nvidia halves GPU output", "https://a.com/x")
        b = mk_item("b", "Nvidia sales slump", "https://b.com/y")
        # one shared token, and a Jaccard well under the floor
        self.assertEqual(len(cluster_items([a, b], min_shared=2)), 2)
        self.assertEqual(len(cluster_items([a, b], min_shared=1, min_similarity=0.1)), 1)

    def test_empty_input(self):
        self.assertEqual(cluster_items([]), ())

    def test_single_item_is_its_own_cluster(self):
        clusters = cluster_items([mk_item()])
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0].links, ())


class TestDedupe(unittest.TestCase):
    """The same story arriving in two payloads is one item, not two confirmations."""

    def test_same_url_in_two_payloads_collapses(self):
        from xconfirm.cluster import dedupe_items

        a = mk_item("1", "FAA halts flights nationwide ground stop", "https://nbcnews.com/x", payload="hn_front")
        b = mk_item("1", "FAA halts flights nationwide ground stop", "https://nbcnews.com/x", payload="hn_new")
        kept, removed = dedupe_items([a, b])
        self.assertEqual(len(kept), 1)
        self.assertEqual(removed, 1)

    def test_trailing_slash_and_tracking_params_are_the_same_url(self):
        from xconfirm.cluster import dedupe_items

        a = mk_item("a", "Story", "https://cointelegraph.com/news/x")
        b = mk_item("b", "Story", "https://cointelegraph.com/news/x/?utm_source=rss_feed&utm_medium=rss")
        kept, removed = dedupe_items([a, b])
        self.assertEqual(len(kept), 1)
        self.assertEqual(removed, 1)

    def test_different_urls_same_outlet_both_survive(self):
        from xconfirm.cluster import dedupe_items

        a = mk_item("a", "Huang agrees to testify", "https://techcrunch.com/2026/11/13/a/")
        b = mk_item("b", "Democrats launch Nvidia investigation", "https://techcrunch.com/2026/11/13/b/")
        kept, removed = dedupe_items([a, b])
        self.assertEqual(len(kept), 2)
        self.assertEqual(removed, 0)

    def test_items_without_urls_dedupe_on_payload_and_id(self):
        from xconfirm.cluster import dedupe_items

        a = mk_item("1", "Ask HN: build", "", payload="p1")
        b = mk_item("1", "Ask HN: build", "", payload="p1")
        c = mk_item("1", "Ask HN: build", "", payload="p2")
        kept, removed = dedupe_items([a, b, c])
        self.assertEqual(len(kept), 2)
        self.assertEqual(removed, 1)


if __name__ == "__main__":
    unittest.main()
