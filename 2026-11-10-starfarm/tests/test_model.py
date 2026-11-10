import unittest

from starfarm.model import ParseError, parse_payload, repo_from_item


class RepoFromItemTest(unittest.TestCase):
    def test_reads_every_field_it_scores_on(self):
        repo = repo_from_item({
            "full_name": "acme/tool",
            "name": "tool",
            "description": "does a thing",
            "stargazers_count": 481,
            "forks_count": 0,
            "open_issues_count": 2,
            "created_at": "2026-11-06T05:44:11Z",
            "topics": ["cli"],
            "license": {"spdx_id": "MIT"},
            "language": "Rust",
            "owner": {"login": "acme"},
        })
        self.assertEqual(repo.full_name, "acme/tool")
        self.assertEqual(repo.stars, 481)
        self.assertEqual(repo.forks, 0)
        self.assertEqual(repo.created, "2026-11-06")
        self.assertEqual(repo.topics, ("cli",))
        self.assertEqual(repo.license_spdx, "MIT")
        self.assertEqual(repo.owner, "acme")

    def test_missing_description_becomes_empty_not_the_string_none(self):
        repo = repo_from_item({"full_name": "a/b", "name": "b",
                               "description": None, "stargazers_count": 3})
        self.assertEqual(repo.description, "")

    def test_missing_star_count_is_none_never_zero(self):
        # zero would read as "measured, unpopular"; None reads as unmeasured.
        repo = repo_from_item({"full_name": "a/b", "name": "b"})
        self.assertIsNone(repo.stars)
        self.assertIsNone(repo.forks)

    def test_absent_license_and_topics_normalise_to_empty(self):
        repo = repo_from_item({"full_name": "a/b", "name": "b",
                               "license": None, "topics": None})
        self.assertEqual(repo.license_spdx, "")
        self.assertEqual(repo.topics, ())

    def test_text_is_folded_for_matching_but_kept_verbatim(self):
        repo = repo_from_item({"full_name": "A/B", "name": "B",
                               "description": "  Adobe   Acrobat "})
        self.assertEqual(repo.description, "  Adobe   Acrobat ")
        self.assertEqual(repo.text, "a/b b adobe acrobat")

    def test_created_timestamp_without_time_still_yields_a_date(self):
        repo = repo_from_item({"full_name": "a/b", "name": "b",
                               "created_at": "2026-11-06"})
        self.assertEqual(repo.created, "2026-11-06")


class ParsePayloadTest(unittest.TestCase):
    def test_reads_items_and_metadata(self):
        corpus = parse_payload({"total_count": 40, "incomplete_results": True,
                                "items": [{"full_name": "a/b", "name": "b",
                                           "stargazers_count": 5}]})
        self.assertEqual(len(corpus.repos), 1)
        self.assertEqual(corpus.total_count, 40)
        self.assertTrue(corpus.incomplete)

    def test_skips_entries_without_a_full_name(self):
        corpus = parse_payload({"items": [{"name": "b"},
                                          {"full_name": "a/b", "name": "b"}]})
        self.assertEqual(len(corpus.repos), 1)
        self.assertEqual(corpus.skipped, 1)

    def test_rejects_payload_without_items(self):
        with self.assertRaises(ParseError):
            parse_payload({"total_count": 0})

    def test_rejects_non_object_payload(self):
        with self.assertRaises(ParseError):
            parse_payload([1, 2, 3])

    def test_rejects_items_that_is_not_a_list(self):
        with self.assertRaises(ParseError):
            parse_payload({"items": "nope"})


if __name__ == "__main__":
    unittest.main()
