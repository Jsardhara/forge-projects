"""Findings: severity-dominant, and the score never moves the verdict."""

import datetime as dt
import unittest

from fixtures import mk_item
from xconfirm.model import Payload
from xconfirm.rules import Finding, evaluate as _evaluate, score
from xconfirm.verdict import CORROBORATED, SINGLE_SOURCE, UNMEASURED, assess_cluster

UTC = dt.timezone.utc
CUTOFF = dt.datetime(2026, 11, 14, tzinfo=UTC)


def evaluate(payloads, verdicts, hot_threshold=200):
    """Bind the run cutoff so each test states payloads and verdicts only."""
    return _evaluate(payloads, verdicts, CUTOFF, hot_threshold=hot_threshold)


def payload(label="hn", items=(), newest=None, kind="hn"):
    return Payload(label=label, kind=kind, items=tuple(items), dropped=0)


def make(items, stale=frozenset()):
    from xconfirm.cluster import cluster_items

    verdicts = tuple(assess_cluster(cl, stale) for cl in cluster_items(list(items)))
    return verdicts


class TestRules(unittest.TestCase):
    def test_stale_payload_raises_xc001(self):
        stale = payload("ct", [mk_item(published=dt.datetime(2026, 11, 12, tzinfo=UTC))])
        findings = evaluate([stale], make([]))
        ids = [f.id for f in findings]
        self.assertIn("XC-001", ids)
        stray = [f for f in findings if f.id == "XC-001"][0]
        self.assertEqual(stray.severity, "WARN")
        self.assertIn("ct", stray.message)

    def test_same_outlet_cluster_raises_xc003(self):
        a = mk_item("a", "Nvidia halves GPU output after Huang exits", "https://techcrunch.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "Nvidia halves GPU output after Huang exits, sources say", "https://techcrunch.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        findings = evaluate([payload()], make([a, b]))
        self.assertIn("XC-003", [f.id for f in findings])

    def test_shared_origin_raises_xc004(self):
        a = mk_item("a", "Nvidia third affair Huang agrees to testify", "https://techcrunch.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC), text="according to Reuters")
        b = mk_item("b", "Nvidia third affair Huang agrees to testify shortly", "https://cointelegraph.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC), text="Reuters reports")
        findings = evaluate([payload()], make([a, b]))
        ids = [f.id for f in findings]
        self.assertIn("XC-004", ids)
        msg = [f for f in findings if f.id == "XC-004"][0].message
        self.assertIn("1 origin", msg)

    def test_unresolved_outlet_raises_xc002(self):
        a = mk_item("a", "Ask HN what should I build", "", published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        findings = evaluate([payload()], make([a]))
        self.assertIn("XC-002", [f.id for f in findings])

    def test_no_corroboration_raises_xc006(self):
        a = mk_item("a", "Kindle Colorsoft review", "https://techcrunch.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        findings = evaluate([payload()], make([a]))
        self.assertIn("XC-006", [f.id for f in findings])

    def test_no_xc006_when_something_is_corroborated(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC))
        b = mk_item("b", "FAA halts flights nationwide ground stop extended", "https://cnn.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        findings = evaluate([payload()], make([a, b]))
        self.assertNotIn("XC-006", [f.id for f in findings])

    def test_hot_story_raises_xc007(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC), points=1450)
        findings = evaluate([payload()], make([a]), hot_threshold=200)
        self.assertIn("XC-007", [f.id for f in findings])

    def test_findings_are_immutable(self):
        f = Finding(id="XC-001", severity="WARN", message="m")
        with self.assertRaises(Exception):
            f.severity = "INFO"  # type: ignore[misc]

    def test_clean_run_has_no_findings(self):
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC), points=10)
        b = mk_item("b", "FAA halts flights nationwide ground stop extended", "https://cnn.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC), points=10)
        findings = evaluate([payload("hn", [a, b], newest=a.published)], make([a, b]))
        self.assertEqual([f.id for f in findings], [])


class TestScore(unittest.TestCase):
    def test_empty_is_zero(self):
        self.assertEqual(score(()), 0)

    def test_severity_dominant_not_additive(self):
        findings = (Finding("A", "INFO", "a"), Finding("B", "INFO", "b"), Finding("C", "WARN", "c"))
        self.assertEqual(score(findings), 40)

    def test_high_caps_at_75(self):
        self.assertEqual(score((Finding("A", "HIGH", "a"),)), 75)

    def test_unknown_severity_is_zero_not_a_crash(self):
        self.assertEqual(score((Finding("A", "NOPE", "a"),)), 0)

    def test_score_never_affects_state(self):
        # a HIGH finding on a corroborated cluster must not demote the verdict
        a = mk_item("a", "FAA halts flights nationwide ground stop", "https://nbcnews.com/a",
                    published=dt.datetime(2026, 11, 14, 4, tzinfo=UTC), points=2000)
        b = mk_item("b", "FAA halts flights nationwide ground stop extended", "https://cnn.com/b",
                    published=dt.datetime(2026, 11, 14, 3, tzinfo=UTC))
        verdicts = make([a, b])
        evaluate([payload()], verdicts, hot_threshold=200)
        self.assertEqual(verdicts[0].state, CORROBORATED)


if __name__ == "__main__":
    unittest.main()
