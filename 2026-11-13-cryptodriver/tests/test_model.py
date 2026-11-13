"""Payload parsing: a bad payload must raise, never yield an empty clean tape."""
import datetime as dt
import unittest

from cryptodriver.model import Feed, ParseError, Tape, parse_feed, parse_tape
from fixtures import NOW, atom, btc_row, coin_row, rss

UTC = dt.timezone.utc


class TestParseTape(unittest.TestCase):
    def test_happy_path_reads_every_field(self):
        tape = parse_tape([btc_row()], source="cg.json")
        self.assertIsInstance(tape, Tape)
        self.assertEqual(len(tape.coins), 1)
        coin = tape.coins[0]
        self.assertEqual(coin.symbol, "btc")
        self.assertEqual(coin.name, "Bitcoin")
        self.assertEqual(coin.price, 68452.0)
        self.assertAlmostEqual(coin.pct_24h, -6.85236)
        self.assertEqual(coin.last_updated, NOW - dt.timedelta(minutes=20))
        self.assertEqual(tape.source, "cg.json")

    def test_as_of_is_the_newest_row_timestamp(self):
        rows = [
            btc_row(when=NOW - dt.timedelta(hours=2)),
            coin_row("eth", "Ethereum", 1914.0, -6.27, when=NOW - dt.timedelta(minutes=5)),
        ]
        tape = parse_tape(rows)
        self.assertEqual(tape.as_of, NOW - dt.timedelta(minutes=5))

    def test_missing_change_is_none_never_zero(self):
        row = btc_row()
        del row["price_change_percentage_24h"]
        tape = parse_tape([row])
        self.assertIsNone(tape.coins[0].pct_24h)

    def test_explicit_null_change_is_none(self):
        tape = parse_tape([btc_row(pct=None)])
        self.assertIsNone(tape.coins[0].pct_24h)

    def test_duplicate_symbol_raises(self):
        with self.assertRaises(ParseError):
            parse_tape([btc_row(), btc_row()])

    def test_payload_not_a_list_raises(self):
        with self.assertRaises(ParseError):
            parse_tape({"coins": []})

    def test_empty_list_raises(self):
        # An empty tape is not a clean tape; it is a payload we could not use.
        with self.assertRaises(ParseError):
            parse_tape([])

    def test_non_object_row_raises(self):
        with self.assertRaises(ParseError):
            parse_tape([btc_row(), "btc"])

    def test_string_change_raises(self):
        with self.assertRaises(ParseError):
            parse_tape([btc_row(pct="-6.85")])

    def test_bool_change_raises(self):
        # bool is an int subclass; True must never read as 1.0%.
        with self.assertRaises(ParseError):
            parse_tape([btc_row(pct=True)])

    def test_missing_last_updated_raises(self):
        row = btc_row()
        del row["last_updated"]
        with self.assertRaises(ParseError):
            parse_tape([row])

    def test_naive_timestamp_raises(self):
        row = btc_row()
        row["last_updated"] = "2026-11-13T05:35:48"
        with self.assertRaises(ParseError):
            parse_tape([row])

    def test_missing_symbol_raises(self):
        row = btc_row()
        del row["symbol"]
        with self.assertRaises(ParseError):
            parse_tape([row])

    def test_symbol_is_normalised_lowercase(self):
        tape = parse_tape([coin_row("BTC", "Bitcoin", 1.0, 1.0)])
        self.assertEqual(tape.coins[0].symbol, "btc")


class TestParseFeed(unittest.TestCase):
    def test_rss_items_carry_title_url_and_time(self):
        doc = rss([("Headline one", NOW - dt.timedelta(hours=1), "https://ex.com/a")])
        feed = parse_feed(doc, source="ct.xml")
        self.assertIsInstance(feed, Feed)
        self.assertEqual(len(feed.headlines), 1)
        headline = feed.headlines[0]
        self.assertEqual(headline.title, "Headline one")
        self.assertEqual(headline.url, "https://ex.com/a")
        self.assertEqual(headline.published, NOW - dt.timedelta(hours=1))
        self.assertEqual(feed.source, "ct.xml")

    def test_newest_is_the_latest_item(self):
        doc = rss(
            [
                ("old", NOW - dt.timedelta(hours=5), "https://ex.com/1"),
                ("new", NOW - dt.timedelta(minutes=10), "https://ex.com/2"),
            ]
        )
        feed = parse_feed(doc)
        self.assertEqual(feed.newest, NOW - dt.timedelta(minutes=10))

    def test_cdata_is_stripped_from_titles(self):
        doc = rss([("<p>marked up</p>", NOW, "https://ex.com/x")])
        feed = parse_feed(doc)
        self.assertNotIn("CDATA", feed.headlines[0].title)

    def test_atom_entries_parse(self):
        doc = atom([("Atom headline", NOW - dt.timedelta(hours=2), "https://ex.com/atom")])
        feed = parse_feed(doc)
        self.assertEqual(feed.headlines[0].title, "Atom headline")
        self.assertEqual(feed.headlines[0].url, "https://ex.com/atom")

    def test_empty_feed_is_not_an_error_but_has_no_newest(self):
        doc = rss([])
        feed = parse_feed(doc)
        self.assertEqual(feed.headlines, ())
        self.assertIsNone(feed.newest)

    def test_garbage_raises(self):
        with self.assertRaises(ParseError):
            parse_feed("this is not a feed at all")

    def test_html_page_raises(self):
        with self.assertRaises(ParseError):
            parse_feed("<html><body><p>blocked</p></body></html>")

    def test_item_without_date_is_dropped_not_defaulted(self):
        doc = (
            "<rss version='2.0'><channel>"
            "<item><title>undated</title></item>"
            "<item><title>dated</title><pubDate>Fri, 13 Nov 2026 05:00:00 +0000</pubDate></item>"
            "</channel></rss>"
        )
        feed = parse_feed(doc)
        self.assertEqual([h.title for h in feed.headlines], ["dated"])


if __name__ == "__main__":
    unittest.main()
