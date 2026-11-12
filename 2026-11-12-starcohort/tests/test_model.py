"""Contract tests for payload parsing. A bad payload must raise, never read clean."""
import json
import os
import unittest

from fixtures import make_item, payload, tempdir, write_payload

from starcohort.model import Corpus, ParseError, load_corpus


class TestLoadCorpus(unittest.TestCase):

    def setUp(self):
        self.dir = tempdir()

    def test_parses_rows_in_payload_order(self):
        items = [make_item("b/two", stars=5), make_item("a/one", stars=9)]
        path = write_payload(self.dir, "p.json", items)
        corpus = load_corpus(path)
        self.assertIsInstance(corpus, Corpus)
        self.assertEqual([r.full_name for r in corpus.repos], ["b/two", "a/one"])
        self.assertEqual(corpus.repos[0].stars, 5)

    def test_created_day_extracted_from_iso_timestamp(self):
        path = write_payload(self.dir, "p.json",
                             [make_item(created="2026-11-06T05:15:48Z")])
        self.assertEqual(load_corpus(path).repos[0].created_day, "2026-11-06")

    def test_blank_created_at_yields_no_day_rather_than_a_fake_one(self):
        path = write_payload(self.dir, "p.json", [make_item(created="")])
        self.assertIsNone(load_corpus(path).repos[0].created_day)

    def test_missing_forks_stays_none_and_is_not_zero(self):
        item = make_item()
        del item["forks_count"]
        path = write_payload(self.dir, "p.json", [item])
        self.assertIsNone(load_corpus(path).repos[0].forks)

    def test_missing_items_key_raises(self):
        path = os.path.join(self.dir, "bad.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"total_count": 0}, fh)
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_empty_items_raises(self):
        path = write_payload(self.dir, "p.json", [])
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_row_without_full_name_raises(self):
        item = make_item()
        del item["full_name"]
        path = write_payload(self.dir, "p.json", [item])
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_negative_star_count_raises(self):
        path = write_payload(self.dir, "p.json", [make_item(stars=-1)])
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_non_integer_star_count_raises(self):
        path = write_payload(self.dir, "p.json", [make_item(stars="many")])
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_missing_file_raises_parse_error_not_oserror(self):
        with self.assertRaises(ParseError):
            load_corpus(os.path.join(self.dir, "nope.json"))

    def test_invalid_json_raises_parse_error(self):
        path = os.path.join(self.dir, "bad.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_incomplete_results_flag_survives_into_the_corpus(self):
        path = write_payload(self.dir, "p.json", [make_item()], incomplete=True)
        self.assertTrue(load_corpus(path).incomplete_results)

    def test_duplicate_full_name_raises(self):
        path = write_payload(self.dir, "p.json",
                             [make_item("a/one"), make_item("a/one")])
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_row_that_is_not_an_object_raises(self):
        path = os.path.join(self.dir, "bad.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"items": ["a string"]}, fh)
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_non_string_created_at_raises(self):
        path = write_payload(self.dir, "p.json", [make_item(created=20261106)])
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_payload_that_is_not_an_object_raises(self):
        path = os.path.join(self.dir, "bad.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump([1, 2, 3], fh)
        with self.assertRaises(ParseError):
            load_corpus(path)

    def test_missing_required_star_count_raises(self):
        item = make_item()
        del item["stargazers_count"]
        path = write_payload(self.dir, "p.json", [item])
        with self.assertRaises(ParseError):
            load_corpus(path)


if __name__ == "__main__":
    unittest.main()
