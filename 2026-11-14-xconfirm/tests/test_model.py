"""Payload parsing: nothing is defaulted, and a bad payload is loud."""

import datetime as dt
import json
import os
import tempfile
import unittest

import fixtures as fx
from xconfirm.model import (
    Item,
    ParseError,
    Payload,
    load_payload,
    parse_feed_xml,
    parse_hn_payload,
    parse_timestamp,
    parse_wp_payload,
    strip_html,
)

UTC = dt.timezone.utc


class TestParseTimestamp(unittest.TestCase):
    def test_zulu(self):
        self.assertEqual(parse_timestamp("2026-11-14T01:26:00Z"), dt.datetime(2026, 11, 14, 1, 26, tzinfo=UTC))

    def test_offset(self):
        got = parse_timestamp("2026-11-14T01:26:00+02:00")
        self.assertEqual(got, dt.datetime(2026, 11, 13, 23, 26, tzinfo=UTC))

    def test_rfc822(self):
        got = parse_timestamp("Fri, 13 Nov 2026 22:08:37 +0000")
        self.assertEqual(got, dt.datetime(2026, 11, 13, 22, 8, 37, tzinfo=UTC))

    def test_naive_raises_unless_offset_given(self):
        with self.assertRaises(ParseError):
            parse_timestamp("2026-11-14T09:00:00")

    def test_naive_with_declared_offset(self):
        got = parse_timestamp("2026-11-14T09:00:00", naive_offset_minutes=-300)
        self.assertEqual(got, dt.datetime(2026, 11, 14, 14, 0, tzinfo=UTC))

    def test_garbage_raises(self):
        with self.assertRaises(ParseError):
            parse_timestamp("yesterday")

    def test_non_string_raises(self):
        with self.assertRaises(ParseError):
            parse_timestamp(None)


class TestHN(unittest.TestCase):
    def test_basic(self):
        items = parse_hn_payload(fx.hn_payload([fx.hn_hit("A title here", "https://www.nbcnews.com/x")]), "hn")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].outlet, "nbcnews.com")
        self.assertEqual(items[0].points, 453)
        self.assertEqual(items[0].published, dt.datetime(2026, 11, 14, 1, 26, tzinfo=UTC))

    def test_null_url_is_kept_with_empty_outlet(self):
        items = parse_hn_payload(fx.hn_payload([fx.hn_hit("Ask HN: what now", None)]), "hn")
        self.assertEqual(items[0].url, "")
        self.assertEqual(items[0].outlet, "")

    def test_null_points_is_none_not_zero(self):
        items = parse_hn_payload(fx.hn_payload([fx.hn_hit("T", "https://a.com/x", points=None)]), "hn")
        self.assertIsNone(items[0].points)

    def test_bool_points_rejected(self):
        with self.assertRaises(ParseError):
            parse_hn_payload(fx.hn_payload([fx.hn_hit("T", "https://a.com/x", points=True)]), "hn")

    def test_missing_title_rejected(self):
        hit = fx.hn_hit("T", "https://a.com/x")
        del hit["title"]
        with self.assertRaises(ParseError):
            parse_hn_payload(fx.hn_payload([hit]), "hn")

    def test_missing_created_at_rejected(self):
        hit = fx.hn_hit("T", "https://a.com/x")
        del hit["created_at"]
        with self.assertRaises(ParseError):
            parse_hn_payload(fx.hn_payload([hit]), "hn")

    def test_payload_without_hits_rejected(self):
        with self.assertRaises(ParseError):
            parse_hn_payload({"nbHits": 0}, "hn")

    def test_hits_not_a_list_rejected(self):
        with self.assertRaises(ParseError):
            parse_hn_payload({"hits": {"a": 1}}, "hn")

    def test_empty_hits_allowed_and_yields_no_items(self):
        self.assertEqual(parse_hn_payload({"hits": []}, "hn"), ())

    def test_story_text_is_captured_for_attribution(self):
        hit = fx.hn_hit("Nvidia halves output", "https://a.com/x", story_text="<p>according to Reuters</p>")
        items = parse_hn_payload(fx.hn_payload([hit]), "hn")
        self.assertIn("reuters", items[0].text.lower())


class TestWP(unittest.TestCase):
    def test_basic(self):
        post = fx.wp_post("Amazon Kindle Colorsoft", "https://techcrunch.com/2026/11/13/kindle/")
        items = parse_wp_payload([post], "tc", naive_offset_minutes=-300)
        self.assertEqual(items[0].outlet, "techcrunch.com")
        self.assertEqual(items[0].published, dt.datetime(2026, 11, 14, 14, 0, tzinfo=UTC))

    def test_naive_date_without_declared_offset_is_loud(self):
        post = fx.wp_post("T", "https://techcrunch.com/x/")
        with self.assertRaises(ParseError) as ctx:
            parse_wp_payload([post], "tc")
        self.assertIn("naive", str(ctx.exception).lower())

    def test_date_gmt_preferred(self):
        post = fx.wp_post("T", "https://techcrunch.com/x/")
        post["date_gmt"] = "2026-11-14T10:00:00"
        items = parse_wp_payload([post], "tc")
        self.assertEqual(items[0].published, dt.datetime(2026, 11, 14, 10, 0, tzinfo=UTC))

    def test_title_as_plain_string(self):
        post = {"id": 2, "title": "Plain title", "link": "https://x.com/a", "date_gmt": "2026-11-14T10:00:00"}
        items = parse_wp_payload([post], "tc")
        self.assertEqual(items[0].title, "Plain title")

    def test_missing_link_rejected(self):
        post = fx.wp_post("T", "https://x.com/a")
        del post["link"]
        with self.assertRaises(ParseError):
            parse_wp_payload([post], "tc")

    def test_missing_title_rejected(self):
        with self.assertRaises(ParseError):
            parse_wp_payload([{"link": "https://x.com/a", "date_gmt": "2026-11-14T10:00:00"}], "tc")

    def test_not_a_list_rejected(self):
        with self.assertRaises(ParseError):
            parse_wp_payload({"posts": []}, "tc")

    def test_non_object_row_rejected(self):
        with self.assertRaises(ParseError):
            parse_wp_payload(["nonsense"], "tc")

    def test_html_entities_and_tags_stripped_from_title(self):
        post = {"id": 3, "title": {"rendered": "Nvidia&#8217;s &amp; <b>GPU</b> cut"}, "link": "https://x.com/a",
                "date_gmt": "2026-11-14T10:00:00"}
        items = parse_wp_payload([post], "tc")
        self.assertNotIn("<b>", items[0].title)
        self.assertIn("&", items[0].title)

    def test_excerpt_becomes_attribution_text(self):
        post = fx.wp_post("T", "https://x.com/a", excerpt="<p>according to Reuters</p>")
        post["date_gmt"] = "2026-11-14T10:00:00"
        items = parse_wp_payload([post], "tc")
        self.assertIn("reuters", items[0].text.lower())


class TestFeeds(unittest.TestCase):
    def rss_one(self):
        return fx.rss([{
            "title": "Here's what happened in crypto today",
            "link": "https://cointelegraph.com/news/x",
            "pubDate": "Fri, 13 Nov 2026 22:08:37 +0000",
            "description": "<p>according to Reuters</p>",
        }])

    def test_rss_basic(self):
        items = parse_feed_xml(self.rss_one(), "ct")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].outlet, "cointelegraph.com")
        self.assertEqual(items[0].published.year, 2026)
        self.assertIn("reuters", items[0].text.lower())

    def test_undated_item_dropped_not_defaulted(self):
        doc = fx.rss([{"title": "No date", "link": "https://a.com/x"},
                      {"title": "Dated", "link": "https://a.com/y", "pubDate": "Fri, 13 Nov 2026 22:08:37 +0000"}])
        payload_items, dropped = parse_feed_xml(doc, "ct", return_dropped=True)
        self.assertEqual([i.title for i in payload_items], ["Dated"])
        self.assertEqual(dropped, 1)

    def test_atom_entry(self):
        doc = fx.atom([{"title": "Atom story", "href": "https://www.reuters.com/x", "updated": "2026-11-14T01:00:00Z"}])
        items = parse_feed_xml(doc, "at")
        self.assertEqual(items[0].outlet, "reuters.com")

    def test_malformed_xml_raises(self):
        with self.assertRaises(ParseError):
            parse_feed_xml("<rss><channel><item>", "ct")

    def test_not_a_feed_raises(self):
        with self.assertRaises(ParseError):
            parse_feed_xml("{\"hello\": 1}", "ct")

    def test_html_in_title_decoded(self):
        doc = fx.rss([{"title": "Nvidia&#8217;s cut", "link": "https://a.com/x",
                       "pubDate": "Fri, 13 Nov 2026 22:08:37 +0000"}])
        items = parse_feed_xml(doc, "ct")
        self.assertIn("\u2019", items[0].title)


class TestPayloadStaleness(unittest.TestCase):
    def payload(self, newest: dt.datetime | None) -> Payload:
        items = () if newest is None else (fx.mk_item(published=newest),)
        return Payload(label="p", kind="hn", items=items, dropped=0)

    def test_fresh(self):
        p = self.payload(dt.datetime(2026, 11, 14, 5, 0, tzinfo=UTC))
        self.assertFalse(p.is_stale(dt.datetime(2026, 11, 14, tzinfo=UTC)))

    def test_predates_run_date_is_stale(self):
        p = self.payload(dt.datetime(2026, 11, 13, 23, 59, tzinfo=UTC))
        self.assertTrue(p.is_stale(dt.datetime(2026, 11, 14, tzinfo=UTC)))

    def test_empty_payload_is_stale(self):
        p = self.payload(None)
        self.assertTrue(p.is_stale(dt.datetime(2026, 11, 14, tzinfo=UTC)))
        self.assertIsNone(p.newest)

    def test_max_age_cutoff_overrides(self):
        p = self.payload(dt.datetime(2026, 11, 13, 23, 59, tzinfo=UTC))
        cutoff = dt.datetime(2026, 11, 14, 6, 20, tzinfo=UTC) - dt.timedelta(hours=26)
        self.assertFalse(p.is_stale(cutoff))


class TestLoadPayload(unittest.TestCase):
    def test_sniff_hn_by_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fx.write_json(tmp, "hn.json", fx.hn_payload([fx.hn_hit("T", "https://a.com/x")]))
            p = load_payload(path)
        self.assertEqual(p.kind, "hn")
        self.assertEqual(len(p.items), 1)

    def test_sniff_wp_by_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fx.write_json(tmp, "tc.json", [fx.wp_post("T", "https://techcrunch.com/x/", date="2026-11-13T15:00:00")])
            p = load_payload(path, naive_offset_minutes=-300)
        self.assertEqual(p.kind, "wp")

    def test_sniff_feed_by_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fx.write_text(tmp, "ct.xml", fx.rss([{"title": "T", "link": "https://a.com/x",
                                                         "pubDate": "Fri, 13 Nov 2026 22:08:37 +0000"}]))
            p = load_payload(path)
        self.assertEqual(p.kind, "feed")

    def test_unknown_json_shape_is_loud(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fx.write_json(tmp, "weird.json", {"foo": "bar"})
            with self.assertRaises(ParseError):
                load_payload(path)

    def test_missing_file_is_loud(self):
        with self.assertRaises(ParseError):
            load_payload("/nonexistent/definitely/not/here.json")

    def test_invalid_json_is_loud(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fx.write_text(tmp, "bad.json", "{not json")
            with self.assertRaises(ParseError):
                load_payload(path)

    def test_label_defaults_to_basename(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fx.write_json(tmp, "hn_front.json", fx.hn_payload([]))
            p = load_payload(path)
        self.assertEqual(p.label, "hn_front.json")

    def test_explicit_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fx.write_json(tmp, "hn_front.json", fx.hn_payload([]))
            p = load_payload(path, label="hn")
        self.assertEqual(p.label, "hn")


class TestItemImmutability(unittest.TestCase):
    def test_item_is_frozen(self):
        item = fx.mk_item()
        with self.assertRaises(Exception):
            item.title = "mutated"  # type: ignore[misc]

    def test_item_is_hashable(self):
        self.assertIsInstance(hash(fx.mk_item()), int)

    def test_strip_html_unescapes_entities(self):
        self.assertEqual(strip_html("<p>a &amp; b</p>"), "a & b")


if __name__ == "__main__":
    unittest.main()
