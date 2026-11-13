"""Findings: severity-dominant, one code per fact, score feeds the reader only."""
import datetime as dt
import unittest

from cryptodriver.attribution import attribute
from cryptodriver.model import parse_feed, parse_tape
from cryptodriver.movers import select_movers, select_subject
from cryptodriver.rules import SEVERITY_RANK, evaluate, score, severity
from fixtures import NOW, UNRELATED_HEADLINE, btc_row, coin_row, rss

UTC = dt.timezone.utc
NVDA = (
    "Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down",
    dt.datetime(2026, 11, 12, 15, 46, 6, tzinfo=UTC),
    "https://cointelegraph.com/news/bitcoin-slides-toward-71k",
)
ROWS = [
    coin_row("btc", "Bitcoin", 68452.0, -6.85236, when=NOW - dt.timedelta(minutes=20)),
    coin_row("xmr", "Monero", 118.0, -8.64539, when=NOW - dt.timedelta(minutes=20)),
    coin_row("eth", "Ethereum", 1914.0, -6.27503, when=NOW - dt.timedelta(minutes=20)),
    coin_row("usdt", "Tether", 1.0, 0.01251, when=NOW - dt.timedelta(minutes=20)),
]


def run(feed_items=None, rows=None, subject=None, now=NOW, materiality=5.0, **kwargs):
    tape = parse_tape(rows if rows is not None else ROWS)
    movers = select_movers(tape)
    mover = select_subject(movers, subject)
    feeds = [] if feed_items is None else [parse_feed(rss(feed_items))]
    attr = attribute(tape, movers, mover, feeds, now=now, **kwargs)
    return attr, evaluate(attr, movers, materiality=materiality)


class TestCodes(unittest.TestCase):
    def test_attributed_emits_cd_001_and_scores_zero(self):
        _, findings = run([NVDA], subject="btc")
        codes = [f.code for f in findings]
        self.assertIn("CD-001", codes)
        self.assertEqual(score(findings), 0)
        self.assertEqual(severity(findings), "INFO")

    def test_macro_match_emits_cd_002_with_the_driver_key(self):
        _, findings = run([NVDA], subject="btc")
        macro = [f for f in findings if f.code == "CD-002"]
        self.assertEqual(len(macro), 1)
        self.assertIn("nvidia", macro[0].message)

    def test_no_story_on_a_material_move_is_a_warning(self):
        _, findings = run([NVDA])
        no_story = [f for f in findings if f.code == "CD-003"]
        self.assertEqual(len(no_story), 1)
        self.assertEqual(no_story[0].severity, "WARN")
        self.assertIn("xmr", no_story[0].subject)

    def test_no_story_on_an_immaterial_move_is_info(self):
        rows = [
            coin_row("btc", "Bitcoin", 1.0, -0.4, when=NOW - dt.timedelta(minutes=5)),
            coin_row("eth", "Ethereum", 1.0, -0.2, when=NOW - dt.timedelta(minutes=5)),
        ]
        _, findings = run([UNRELATED_HEADLINE], rows=rows, subject="btc")
        self.assertEqual([f.severity for f in findings if f.code == "CD-003"], ["INFO"])

    def test_materiality_threshold_is_configurable(self):
        rows = [
            coin_row("btc", "Bitcoin", 1.0, -2.0, when=NOW - dt.timedelta(minutes=5)),
            coin_row("eth", "Ethereum", 1.0, -1.0, when=NOW - dt.timedelta(minutes=5)),
        ]
        _, findings = run([UNRELATED_HEADLINE], rows=rows, subject="btc", materiality=1.0)
        self.assertEqual([f.severity for f in findings if f.code == "CD-003"], ["WARN"])

    def test_stale_tape_emits_cd_005_flag(self):
        _, findings = run([NVDA], subject="btc", now=NOW + dt.timedelta(hours=9))
        stale = [f for f in findings if f.code == "CD-005"]
        self.assertEqual(stale[0].severity, "FLAG")

    def test_missing_feed_emits_cd_006_flag(self):
        _, findings = run(None, subject="btc")
        self.assertEqual([f.severity for f in findings if f.code == "CD-006"], ["FLAG"])

    def test_unmeasured_rows_emit_cd_007(self):
        rows = ROWS + [coin_row("figr_heloc", "Figure Heloc", 30.0, None)]
        _, findings = run([NVDA], rows=rows, subject="btc")
        self.assertEqual(len([f for f in findings if f.code == "CD-007"]), 1)

    def test_breadth_refusal_emits_cd_008(self):
        rows = [
            coin_row("btc", "Bitcoin", 1.0, -8.0, when=NOW - dt.timedelta(minutes=5)),
            coin_row("eth", "Ethereum", 1.0, 0.1, when=NOW - dt.timedelta(minutes=5)),
            coin_row("sol", "Solana", 1.0, 0.2, when=NOW - dt.timedelta(minutes=5)),
        ]
        macro_only = ("Nvidia stock tumbles after Huang steps down", NVDA[1], NVDA[2])
        _, findings = run([macro_only], rows=rows, subject="btc")
        self.assertEqual(len([f for f in findings if f.code == "CD-008"]), 1)

    def test_every_finding_has_a_known_severity_and_a_subject(self):
        for items in ([NVDA], [NVDA, NVDA]):
            _, findings = run(items)
            for finding in findings:
                self.assertIn(finding.severity, SEVERITY_RANK)
                self.assertTrue(finding.code.startswith("CD-"))
                self.assertIsInstance(finding.message, str)
                self.assertTrue(finding.message)


class TestOneAttributionPerMove(unittest.TestCase):
    """A headline that merely mentions the subject is not a second explanation."""

    OTHER_BTC = (
        "Futurebit Bitcoin Mining Rigs Hit Retail Stores as Solo Miners Keep Winning Big",
        dt.datetime(2026, 11, 12, 21, 45, 45, tzinfo=UTC),
        "https://news.bitcoin.com/mining/futurebit",
    )
    NEUTRAL_BTC = (
        "Strategy stock sheds 5% amid MSCI index removal, Bitcoin sell-off",
        dt.datetime(2026, 11, 12, 21, 52, 4, tzinfo=UTC),
        "https://cointelegraph.com/markets/strategy-shares",
    )

    def test_one_cd_001_per_move_not_per_naming_headline(self):
        _, findings = run([self.OTHER_BTC, self.NEUTRAL_BTC, NVDA], subject="btc")
        self.assertEqual(len([f for f in findings if f.code == "CD-001"]), 1)

    def test_the_extra_headlines_are_counted_not_hidden(self):
        _, findings = run([self.OTHER_BTC, self.NEUTRAL_BTC, NVDA], subject="btc")
        primary = [f for f in findings if f.code == "CD-001"][0]
        self.assertIn("2 other", primary.message)

    def test_primary_attribution_prefers_the_headline_that_also_names_a_driver(self):
        _, findings = run([self.OTHER_BTC, self.NEUTRAL_BTC, NVDA], subject="btc")
        primary = [f for f in findings if f.code == "CD-001"][0]
        self.assertIn("Nvidia stock tumbles", primary.message)

    def test_macro_findings_are_deduped_by_driver_key(self):
        second_nvidia = (
            "Jensen Huang resigns as Nvidia CEO, exits board; shares plunge",
            dt.datetime(2026, 11, 12, 13, 59, 2, tzinfo=UTC),
            "https://cointelegraph.com/news/jensen-huang-resigns",
        )
        _, findings = run([NVDA, second_nvidia], subject="btc")
        self.assertEqual(len([f for f in findings if f.code == "CD-002"]), 1)

    def test_a_single_naming_headline_reports_no_corroboration(self):
        _, findings = run([NVDA], subject="btc")
        primary = [f for f in findings if f.code == "CD-001"][0]
        self.assertNotIn("other", primary.message)


class TestSeverityAndScore(unittest.TestCase):
    def test_severity_is_the_worst_single_finding(self):
        from cryptodriver.rules import Finding

        findings = (
            Finding("CD-001", "INFO", "btc", "a"),
            Finding("CD-003", "WARN", "btc", "b"),
            Finding("CD-005", "FLAG", "btc", "c"),
        )
        self.assertEqual(severity(findings), "FLAG")

    def test_stacked_warnings_never_promote(self):
        from cryptodriver.rules import Finding

        findings = (Finding("CD-003", "WARN", "a", "x"), Finding("CD-007", "WARN", "b", "y"))
        self.assertEqual(severity(findings), "WARN")

    def test_score_is_capped_at_one_hundred(self):
        from cryptodriver.rules import Finding

        findings = tuple(Finding("CD-005", "FLAG", str(i), "m") for i in range(6))
        self.assertEqual(score(findings), 100)

    def test_info_only_scores_zero(self):
        from cryptodriver.rules import Finding

        self.assertEqual(score((Finding("CD-001", "INFO", "a", "m"),)), 0)

    def test_empty_findings_are_clear(self):
        self.assertEqual(severity(()), "INFO")
        self.assertEqual(score(()), 0)


if __name__ == "__main__":
    unittest.main()
