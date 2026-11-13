"""The three-state decision, with staleness as a first-class check."""
import datetime as dt
import unittest

from cryptodriver.attribution import (
    ATTRIBUTED,
    CANNOT_MEASURE,
    NO_STORY,
    attribute,
)
from cryptodriver.model import parse_feed, parse_tape
from cryptodriver.movers import select_movers, select_subject
from fixtures import NOW, UNRELATED_HEADLINE, btc_row, coin_row, rss

UTC = dt.timezone.utc

TAPE_ROWS = [
    coin_row("btc", "Bitcoin", 68452.0, -6.85236, when=NOW - dt.timedelta(minutes=20)),
    coin_row("eth", "Ethereum", 1914.0, -6.27503, when=NOW - dt.timedelta(minutes=20)),
    coin_row("xmr", "Monero", 118.0, -8.64539, when=NOW - dt.timedelta(minutes=20)),
    coin_row("zec", "Zcash", 902.73, -7.93548, when=NOW - dt.timedelta(minutes=20)),
    coin_row("leo", "LEO Token", 8.1, 0.40029, when=NOW - dt.timedelta(minutes=20)),
]

NVDA = (
    "Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down",
    dt.datetime(2026, 11, 12, 15, 46, 6, tzinfo=UTC),
    "https://cointelegraph.com/news/bitcoin-slides-toward-71k",
)


def build(feed_items=None, rows=None, subject=None, now=NOW, **kwargs):
    tape = parse_tape(rows if rows is not None else TAPE_ROWS)
    movers = select_movers(tape)
    mover = select_subject(movers, subject)
    feeds = [] if feed_items is None else [parse_feed(rss(feed_items), source="ct.xml")]
    return attribute(tape, movers, mover, feeds, now=now, **kwargs)


class TestAttributed(unittest.TestCase):
    def test_subject_named_headline_attributes_the_move(self):
        result = build([NVDA], subject="btc")
        self.assertEqual(result.verdict, ATTRIBUTED)
        self.assertTrue(result.evidenced)
        self.assertEqual(result.matches[0].headline.url, NVDA[2])

    def test_attribution_reports_the_macro_driver_too(self):
        result = build([NVDA], subject="btc")
        self.assertEqual({m.kind for m in result.matches}, {"subject", "macro"})

    def test_attribution_records_the_feed_timestamp(self):
        result = build([NVDA], subject="btc")
        self.assertEqual(result.matches[0].headline.published, NVDA[1])


class TestNoStory(unittest.TestCase):
    def test_largest_mover_is_xmr_and_no_privacy_headline_is_no_story(self):
        result = build([NVDA, UNRELATED_HEADLINE])
        self.assertEqual(result.subject.coin.symbol, "xmr")
        self.assertEqual(result.verdict, NO_STORY)
        self.assertTrue(result.evidenced)

    def test_no_story_counts_the_items_it_examined(self):
        result = build([NVDA, UNRELATED_HEADLINE])
        self.assertEqual(len(result.in_window), 2)

    def test_fresh_feed_with_no_mention_is_an_evidenced_absence(self):
        result = build([UNRELATED_HEADLINE], subject="btc")
        self.assertEqual(result.verdict, NO_STORY)
        self.assertTrue(result.evidenced)

    def test_empty_feed_cannot_measure(self):
        # An empty feed is a broken fetch until proven otherwise -- not an absence of news.
        result = build([], subject="btc")
        self.assertEqual(result.verdict, CANNOT_MEASURE)
        self.assertEqual(result.reason, "empty_feed")
        self.assertFalse(result.evidenced)


class TestCannotMeasure(unittest.TestCase):
    def test_no_feed_at_all_cannot_measure(self):
        result = build(None, subject="btc")
        self.assertEqual(result.verdict, CANNOT_MEASURE)
        self.assertIn("no feed", " ".join(result.notes).lower())

    def test_stale_tape_cannot_measure(self):
        result = build([NVDA], subject="btc", now=NOW + dt.timedelta(hours=9))
        self.assertEqual(result.verdict, CANNOT_MEASURE)
        self.assertTrue(result.tape_stale)

    def test_tape_just_inside_the_age_limit_still_measures(self):
        result = build([NVDA], subject="btc", now=NOW + dt.timedelta(hours=5))
        self.assertEqual(result.verdict, ATTRIBUTED)


class TestStaleness(unittest.TestCase):
    def test_feed_older_than_the_price_window_never_attributes(self):
        old = (NVDA[0], NOW - dt.timedelta(days=3), NVDA[2])
        result = build([old], subject="btc")
        self.assertEqual(result.verdict, NO_STORY)
        self.assertTrue(result.feed_stale)

    def test_stale_feed_absence_is_not_evidence(self):
        old = (NVDA[0], NOW - dt.timedelta(days=3), NVDA[2])
        result = build([old], subject="btc")
        self.assertFalse(result.evidenced)
        self.assertIn("not evidence", " ".join(result.notes).lower())

    def test_headline_older_than_the_window_is_not_used(self):
        # 30h old: outside a 24h price window, so it cannot explain the move.
        stale_but_in_feed = (NVDA[0], NOW - dt.timedelta(hours=30), NVDA[2])
        fresh = ("Household name", NOW - dt.timedelta(hours=1), "https://ex.com/f")
        result = build([stale_but_in_feed, fresh], subject="btc")
        self.assertEqual(result.verdict, NO_STORY)
        self.assertEqual(len(result.in_window), 1)

    def test_headline_published_after_the_tape_is_not_used(self):
        # A story that broke after the price print cannot explain the price print.
        later = (NVDA[0], NOW + dt.timedelta(minutes=5), NVDA[2])
        result = build([later], subject="btc")
        self.assertEqual(result.verdict, NO_STORY)

    def test_window_start_boundary_is_inclusive(self):
        edge = (NVDA[0], NOW - dt.timedelta(hours=24) + dt.timedelta(seconds=1), NVDA[2])
        result = build([edge], subject="btc")
        self.assertEqual(result.verdict, ATTRIBUTED)

    def test_window_is_configurable(self):
        two_days = (NVDA[0], NOW - dt.timedelta(hours=30), NVDA[2])
        result = build([two_days], subject="btc", window_hours=48.0)
        self.assertEqual(result.verdict, ATTRIBUTED)


class TestBreadthGate(unittest.TestCase):
    def test_macro_driver_is_refused_when_the_tape_is_not_broadly_moving(self):
        # One coin down 8%, everything else flat: an Nvidia story cannot explain that.
        rows = [
            coin_row("btc", "Bitcoin", 68452.0, -8.0),
            coin_row("eth", "Ethereum", 1914.0, 0.1),
            coin_row("sol", "Solana", 90.0, 0.2),
            coin_row("ada", "Cardano", 1.0, 0.0),
            coin_row("xrp", "XRP", 1.0, -0.1),
        ]
        macro_only = ("Nvidia stock tumbles after Huang steps down", NVDA[1], NVDA[2])
        result = build([macro_only], rows=rows, subject="btc")
        self.assertEqual(result.verdict, NO_STORY)
        self.assertTrue(any("breadth" in note.lower() for note in result.notes))

    def test_macro_driver_applies_when_breadth_is_high(self):
        macro_only = ("Nvidia stock tumbles after Huang steps down", NVDA[1], NVDA[2])
        result = build([macro_only], subject="btc")
        self.assertEqual(result.verdict, ATTRIBUTED)

    def test_subject_named_headline_is_not_gated_by_breadth(self):
        rows = [
            coin_row("btc", "Bitcoin", 68452.0, -8.0),
            coin_row("eth", "Ethereum", 1914.0, 0.1),
            coin_row("sol", "Solana", 90.0, 0.2),
            coin_row("ada", "Cardano", 1.0, 0.0),
        ]
        named = ("Bitcoin drops 8% on exchange outflows", NVDA[1], NVDA[2])
        result = build([named], rows=rows, subject="btc")
        self.assertEqual(result.verdict, ATTRIBUTED)


if __name__ == "__main__":
    unittest.main()
