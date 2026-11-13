"""Headline matching: consumed token n-grams, an explicit driver scope table, no guessing."""
import datetime as dt
import unittest

from cryptodriver.drivers import (
    MACRO_DRIVERS,
    Driver,
    match_headlines,
    tokenize,
)
from cryptodriver.model import Headline

UTC = dt.timezone.utc
WHEN = dt.datetime(2026, 11, 12, 15, 46, 6, tzinfo=UTC)


def coin(symbol, name):
    from cryptodriver.model import Coin

    return Coin(
        coin_id=name.lower(),
        symbol=symbol,
        name=name,
        price=1.0,
        pct_24h=-1.0,
        last_updated=WHEN,
    )


BTC = coin("btc", "Bitcoin")
XMR = coin("xmr", "Monero")
BCH = coin("bch", "Bitcoin Cash")
NEAR = coin("near", "NEAR Protocol")
LINK = coin("link", "Chainlink")


def headline(title, when=WHEN, url="https://ex.com/a"):
    return Headline(title=title, url=url, published=when, source="feed")


class TestTokenize(unittest.TestCase):
    def test_lowercases_and_splits_on_punctuation(self):
        self.assertEqual(tokenize("Bitcoin Slides, Toward $71K!"), ("bitcoin", "slides", "toward", "71k"))

    def test_keeps_apostrophes_inside_words(self):
        self.assertEqual(tokenize("Gemini's volume"), ("gemini's", "volume"))

    def test_curly_quotes_are_folded(self):
        self.assertEqual(tokenize("\u2018Anthropic IPO\u2019 rips"), ("anthropic", "ipo", "rips"))

    def test_empty_string_is_empty_tuple(self):
        self.assertEqual(tokenize("   "), ())


class TestSubjectMatching(unittest.TestCase):
    def test_full_name_matches(self):
        matches = match_headlines(
            [headline("Bitcoin slides toward $71K on exchange outflows")], BTC
        )
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].kind, "subject")
        self.assertIn("bitcoin", matches[0].matched)

    def test_symbol_matches_for_unambiguous_symbols(self):
        matches = match_headlines([headline("BTC drops below $69K")], BTC)
        self.assertEqual(matches[0].kind, "subject")
        self.assertIn("btc", matches[0].matched)

    def test_ambiguous_symbol_does_not_match_ordinary_prose(self):
        # "near-term" must not read as NEAR the token.
        matches = match_headlines([headline("Bitcoin near-term outlook worsens")], NEAR)
        self.assertEqual(matches, ())

    def test_ambiguous_symbol_still_matches_its_full_name(self):
        matches = match_headlines([headline("NEAR Protocol loses a fifth of its value")], NEAR)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].kind, "subject")

    def test_link_is_not_matched_inside_ordinary_prose(self):
        matches = match_headlines([headline("The missing link between two chains")], LINK)
        self.assertEqual(matches, ())

    def test_longer_coin_name_consumes_the_tokens(self):
        # "Bitcoin Cash" must attribute BCH, and must NOT attribute BTC.
        text = [headline("Bitcoin Cash rallies after upgrade")]
        self.assertEqual(match_headlines(text, BTC), ())
        self.assertEqual(match_headlines(text, BCH)[0].kind, "subject")

    def test_no_mention_yields_no_match(self):
        matches = match_headlines(
            [headline("Gemini's quarterly retail trading volume sinks to 3-year low")], BTC
        )
        self.assertEqual(matches, ())

    def test_match_carries_the_headline_for_audit(self):
        matches = match_headlines([headline("Bitcoin slides", url="https://ex.com/z")], BTC)
        self.assertEqual(matches[0].headline.url, "https://ex.com/z")


class TestMacroDrivers(unittest.TestCase):
    def test_driver_names_the_channel_and_the_matched_term(self):
        matches = match_headlines(
            [headline("Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down")],
            BTC,
        )
        kinds = {m.kind for m in matches}
        self.assertIn("macro", kinds)
        macro = [m for m in matches if m.kind == "macro"][0]
        self.assertEqual(macro.driver_key, "nvidia")
        self.assertIn("ai-capex", macro.channel)
        self.assertIn("nvidia", macro.matched)

    def test_macro_driver_is_scoped_and_refuses_out_of_scope_subjects(self):
        # The calibration case: an Nvidia headline is not a Monero story.
        matches = match_headlines(
            [headline("Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down")],
            XMR,
        )
        self.assertEqual(matches, ())

    def test_every_driver_declares_a_non_empty_scope_and_channel(self):
        for driver in MACRO_DRIVERS:
            self.assertIsInstance(driver, Driver)
            self.assertTrue(driver.scope, driver.key)
            self.assertTrue(driver.channel, driver.key)
            self.assertTrue(driver.phrases, driver.key)

    def test_driver_scope_symbols_are_lowercase(self):
        for driver in MACRO_DRIVERS:
            for symbol in driver.scope:
                self.assertEqual(symbol, symbol.lower(), driver.key)

    def test_whole_word_only(self):
        # "fed" must not match inside "federal" as a bare token.
        matches = match_headlines([headline("Federal regulators weigh new rules")], BTC)
        self.assertEqual([m for m in matches if m.kind == "macro"], [])

    def test_subject_and_macro_can_both_fire_on_one_headline(self):
        matches = match_headlines(
            [headline("Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down")],
            BTC,
        )
        self.assertEqual({m.kind for m in matches}, {"subject", "macro"})

    def test_drivers_are_injectable(self):
        custom = (
            Driver(
                key="tariff",
                channel="trade-policy",
                phrases=("tariff",),
                scope=frozenset({"btc"}),
            ),
        )
        matches = match_headlines([headline("New tariff announced")], BTC, drivers=custom)
        self.assertEqual(matches[0].driver_key, "tariff")


if __name__ == "__main__":
    unittest.main()
