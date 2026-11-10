import unittest

from starfarm.model import parse_payload
from starfarm.rules import corpus_hits, repo_hits
import fixtures


def codes(hits):
    return [h.code for h in hits]


class RepoRuleTest(unittest.TestCase):
    def one(self, **kw):
        corpus = parse_payload(fixtures.payload([fixtures.item(**kw)]))
        return repo_hits(corpus.repos[0])

    def test_brand_lure_in_name_fires(self):
        hits = self.one(full_name="u/fabfilter-total", stars=481, forks=0,
                        issues=0, description="Desktop edition")
        self.assertIn("SF-010", codes(hits))

    def test_brand_lure_in_description_fires(self):
        hits = self.one(description="Adobe Acrobat Pro 2026 standalone PDF tool")
        self.assertIn("SF-010", codes(hits))

    def test_ordinary_project_fires_nothing(self):
        hits = self.one(full_name="dev/legit", stars=140, forks=12, issues=3,
                        description="An ordinary open source utility",
                        topics=["utility"], license_spdx="MIT")
        self.assertEqual(codes(hits), [])

    def test_activation_phrasing_fires(self):
        hits = self.one(description="Full pre-activated desktop build")
        self.assertIn("SF-011", codes(hits))

    def test_activation_phrase_is_not_matched_inside_a_longer_word(self):
        # "activated" must not fire off "deactivated"/"reactivated" prose.
        hits = self.one(description="reactivated the connection pool after error")
        self.assertNotIn("SF-011", codes(hits))

    def test_abuse_tool_vocabulary_is_a_flag_not_a_warn(self):
        hits = self.one(full_name="j/hwid-spoofer", stars=480, forks=0,
                        issues=0, description="full working spoofer installer")
        flags = [h for h in hits if h.severity == "flag"]
        self.assertTrue(flags, "hwid-spoofer must FLAG, got %r" % codes(hits))
        self.assertIn("SF-012", [h.code for h in flags])

    def test_stars_with_zero_forks_and_zero_issues_fires(self):
        hits = self.one(stars=481, forks=0, issues=0,
                        description="A neat utility")
        self.assertIn("SF-013", codes(hits))

    def test_stars_below_the_floor_do_not_fire(self):
        hits = self.one(stars=120, forks=0, issues=0,
                        description="A neat utility")
        self.assertNotIn("SF-013", codes(hits))

    def test_participation_suppresses_the_engagement_rule(self):
        hits = self.one(stars=481, forks=9, issues=0,
                        description="A neat utility")
        self.assertNotIn("SF-013", codes(hits))

    def test_no_description_and_no_topics_is_info(self):
        hits = self.one(description=None, topics=[], stars=90, forks=3)
        self.assertIn("SF-014", codes(hits))

    def test_unmeasured_stars_are_never_scored_as_zero(self):
        corpus = parse_payload(fixtures.payload([{"full_name": "a/b", "name": "b"}]))
        hits = repo_hits(corpus.repos[0])
        self.assertNotIn("SF-013", codes(hits))


class CorpusRuleTest(unittest.TestCase):
    def corpus_of(self, *groups):
        items = []
        for g in groups:
            items.extend(g)
        return parse_payload(fixtures.payload(items))

    def test_star_band_collision_fires_at_six(self):
        c = self.corpus_of(fixtures.farm_cluster(6), fixtures.organic_tail(20))
        hits, _ = corpus_hits(c)
        self.assertIn("SF-001", codes(hits))

    def test_star_band_collision_does_not_fire_at_five(self):
        c = self.corpus_of(fixtures.farm_cluster(5), fixtures.organic_tail(20))
        hits, _ = corpus_hits(c)
        self.assertNotIn("SF-001", codes(hits))

    def test_empty_band_below_the_floor_is_a_flag(self):
        c = self.corpus_of(fixtures.farm_cluster(11))
        hits, _ = corpus_hits(c)
        flag_codes = [h.code for h in hits if h.severity == "flag"]
        self.assertIn("SF-002", flag_codes)

    def test_empty_band_does_not_fire_when_the_tail_exists(self):
        c = self.corpus_of(fixtures.farm_cluster(11), fixtures.organic_tail(20))
        hits, _ = corpus_hits(c)
        self.assertNotIn("SF-002", codes(hits))

    def test_same_day_cluster_fires(self):
        c = self.corpus_of(fixtures.farm_cluster(11))
        hits, _ = corpus_hits(c)
        self.assertIn("SF-003", codes(hits))

    def test_a_shared_creation_day_alone_is_not_a_finding(self):
        # The real payload's search window is a week: honest repositories share
        # creation days. Only a collision group that also shares one day counts.
        c = self.corpus_of(fixtures.organic_tail(24))
        hits, _ = corpus_hits(c)
        self.assertEqual(codes(hits), [])

    def test_same_day_rule_does_not_touch_repos_outside_the_collision(self):
        c = self.corpus_of(fixtures.farm_cluster(8), fixtures.organic_tail(20))
        hits, _ = corpus_hits(c)
        same_day = [h for h in hits if h.code == "SF-003"][0]
        self.assertEqual(len(same_day.repos), 8)

    def test_small_corpus_is_reported_unmeasured_not_clean(self):
        c = self.corpus_of(fixtures.farm_cluster(3))
        hits, unmeasured = corpus_hits(c)
        self.assertEqual(tuple(hits), ())
        self.assertTrue(unmeasured, "a 3-repo corpus must be unmeasurable, not clean")

    def test_corpus_hits_name_their_members(self):
        c = self.corpus_of(fixtures.farm_cluster(8), fixtures.organic_tail(20))
        hits, _ = corpus_hits(c)
        collision = [h for h in hits if h.code == "SF-001"][0]
        self.assertEqual(len(collision.repos), 8)
        self.assertIn("480", collision.message)


if __name__ == "__main__":
    unittest.main()
