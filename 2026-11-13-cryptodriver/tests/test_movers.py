"""Subject selection: stables out by symbol, magnitude ranks, nothing unmeasured ranks."""
import unittest

from cryptodriver.model import parse_tape
from cryptodriver.movers import SubjectError, select_movers, select_subject
from fixtures import NOW, btc_row, coin_row

UTC = NOW.tzinfo


def tape(*rows):
    return parse_tape(list(rows))


#: Today's real tape, trimmed to the rows that matter for the decision.
REAL_ROWS = [
    coin_row("btc", "Bitcoin", 68452.0, -6.85236),
    coin_row("eth", "Ethereum", 1914.0, -6.27503),
    coin_row("usdt", "Tether", 1.0, 0.01251),
    coin_row("usdc", "USDC", 1.0, 0.00918),
    coin_row("zec", "Zcash", 902.73, -7.93548),
    coin_row("xmr", "Monero", 118.0, -8.64539),
    coin_row("dai", "Dai", 1.0, -0.01635),
    coin_row("leo", "LEO Token", 8.1, 0.40029),
]


class TestSelectMovers(unittest.TestCase):
    def test_stables_are_excluded_by_symbol_not_by_price(self):
        movers = select_movers(tape(*REAL_ROWS))
        symbols = {m.coin.symbol for m in movers.ranked}
        self.assertFalse(symbols & {"usdt", "usdc", "dai"})
        self.assertEqual(len(movers.excluded_stable), 3)

    def test_ranked_by_magnitude_largest_first(self):
        movers = select_movers(tape(*REAL_ROWS))
        self.assertEqual([m.coin.symbol for m in movers.ranked[:3]], ["xmr", "zec", "btc"])

    def test_magnitude_is_absolute_so_a_rally_ranks_too(self):
        movers = select_movers(
            tape(
                coin_row("btc", "Bitcoin", 1.0, -2.0),
                coin_row("sol", "Solana", 1.0, 9.5),
            )
        )
        self.assertEqual(movers.ranked[0].coin.symbol, "sol")
        self.assertAlmostEqual(movers.ranked[0].magnitude, 9.5)

    def test_unmeasured_rows_are_reported_not_ranked(self):
        movers = select_movers(
            tape(btc_row(), coin_row("figr_heloc", "Figure Heloc", 30.0, None))
        )
        self.assertEqual([m.coin.symbol for m in movers.ranked], ["btc"])
        self.assertEqual([c.symbol for c in movers.unmeasured], ["figr_heloc"])

    def test_breadth_counts_the_measured_non_stables(self):
        movers = select_movers(tape(*REAL_ROWS))
        # btc, eth, zec, xmr negative; leo positive.
        self.assertEqual(movers.breadth_negative, 4)
        self.assertEqual(movers.breadth_total, 5)
        self.assertAlmostEqual(movers.breadth_ratio, 0.8)

    def test_breadth_ratio_is_zero_when_nothing_is_measured(self):
        movers = select_movers(tape(coin_row("btc", "Bitcoin", 1.0, None)))
        self.assertEqual(movers.breadth_total, 0)
        self.assertEqual(movers.breadth_ratio, 0.0)


class TestSelectSubject(unittest.TestCase):
    def test_default_subject_is_the_largest_non_stable_move(self):
        movers = select_movers(tape(*REAL_ROWS))
        self.assertEqual(select_subject(movers).coin.symbol, "xmr")

    def test_explicit_subject_is_case_insensitive(self):
        movers = select_movers(tape(*REAL_ROWS))
        self.assertEqual(select_subject(movers, "BTC").coin.symbol, "btc")

    def test_unknown_subject_raises(self):
        movers = select_movers(tape(*REAL_ROWS))
        with self.assertRaises(SubjectError):
            select_subject(movers, "doge")

    def test_stable_cannot_be_a_subject(self):
        # Asking about USDT is asking about the numeraire; refuse rather than mislead.
        movers = select_movers(tape(*REAL_ROWS))
        with self.assertRaises(SubjectError):
            select_subject(movers, "usdt")

    def test_unmeasured_coin_cannot_be_a_subject(self):
        movers = select_movers(tape(btc_row(), coin_row("xmr", "Monero", 1.0, None)))
        with self.assertRaises(SubjectError):
            select_subject(movers, "xmr")

    def test_no_measurable_non_stable_raises(self):
        movers = select_movers(tape(coin_row("usdt", "Tether", 1.0, 0.0)))
        with self.assertRaises(SubjectError):
            select_subject(movers)


if __name__ == "__main__":
    unittest.main()
