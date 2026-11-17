"""Tests for agentguard.verdict — severity-dominant gate with fail-closed exit codes."""

import json
import unittest

from agentguard.analyze import analyze
from agentguard.loader import parse_lines
from agentguard.rules import RuleSet
from agentguard.verdict import (
    EXIT_CLEAR,
    EXIT_FINDINGS,
    EXIT_UNMEASURED,
    decide,
    score_findings,
)

RULES = """
[[rule]]
id = "A"
title = "crit"
severity = "CRITICAL"
kind = "regex"
field = "args"
pattern = "CRIT"
message = "critical thing"

[[rule]]
id = "B"
title = "high"
severity = "HIGH"
kind = "regex"
field = "args"
pattern = "HIGHX"
message = "high thing"

[[rule]]
id = "C"
title = "med"
severity = "MEDIUM"
kind = "regex"
field = "args"
pattern = "MEDX"
message = "medium thing"

[[rule]]
id = "D"
title = "low"
severity = "LOW"
kind = "regex"
field = "args"
pattern = "LOWX"
message = "low thing"
"""


def call(text):
    return json.dumps({"tool": "terminal", "agent": "forge", "args": {"command": text}})


class Base(unittest.TestCase):
    def setUp(self):
        self.rules = RuleSet.loads(RULES)

    def report(self, *lines, workspace=None):
        return analyze(parse_lines(list(lines)), self.rules, workspace=workspace)


class TestExitCodeConstants(unittest.TestCase):
    def test_codes_are_distinct(self):
        self.assertEqual(EXIT_CLEAR, 0)
        self.assertEqual(EXIT_FINDINGS, 1)
        self.assertEqual(EXIT_UNMEASURED, 2)


class TestScore(Base):
    def test_weights(self):
        self.assertEqual(score_findings([]), 0)

    def test_each_severity_has_its_own_weight(self):
        crit = self.report(call("CRIT"))
        high = self.report(call("HIGHX"))
        med = self.report(call("MEDX"))
        low = self.report(call("LOWX"))
        self.assertEqual(score_findings(crit.findings), 50)
        self.assertEqual(score_findings(high.findings), 20)
        self.assertEqual(score_findings(med.findings), 5)
        self.assertEqual(score_findings(low.findings), 1)

    def test_score_is_capped(self):
        many = self.report(*[call("CRIT")] * 5)
        self.assertEqual(score_findings(many.findings), 100)


class TestDecide(Base):
    def test_clean_log_is_clear(self):
        v = decide(self.report(call("ls")))
        self.assertEqual(v.name, "CLEAR")
        self.assertEqual(v.code, EXIT_CLEAR)
        self.assertEqual(v.score, 0)

    def test_critical_blocks_by_default(self):
        v = decide(self.report(call("CRIT")))
        self.assertEqual(v.name, "BLOCK")
        self.assertEqual(v.code, EXIT_FINDINGS)

    def test_high_does_not_block_at_the_default_threshold_but_is_not_clear(self):
        v = decide(self.report(call("HIGHX")))
        self.assertEqual(v.name, "REVIEW")
        self.assertEqual(v.code, EXIT_CLEAR)

    def test_high_blocks_when_fail_on_is_high(self):
        v = decide(self.report(call("HIGHX")), fail_on="HIGH")
        self.assertEqual(v.name, "BLOCK")
        self.assertEqual(v.code, EXIT_FINDINGS)

    def test_low_blocks_when_fail_on_is_low(self):
        v = decide(self.report(call("LOWX")), fail_on="LOW")
        self.assertEqual(v.code, EXIT_FINDINGS)

    def test_fail_on_none_never_blocks(self):
        v = decide(self.report(call("CRIT")), fail_on="NONE")
        self.assertEqual(v.code, EXIT_CLEAR)
        self.assertEqual(v.name, "REVIEW")

    def test_invalid_fail_on_is_a_value_error(self):
        with self.assertRaises(ValueError):
            decide(self.report(call("ls")), fail_on="SOMETIMES")

    def test_blocking_findings_are_named(self):
        v = decide(self.report(call("CRIT"), call("ls")))
        self.assertEqual(len(v.blocking), 1)
        self.assertEqual(v.blocking[0].rule_id, "A")

    def test_unreviewable_lines_outrank_a_block(self):
        v = decide(self.report(call("CRIT"), "{bad", "{worse", "{nope"))
        self.assertEqual(v.name, "INCOMPLETE")
        self.assertEqual(v.code, EXIT_UNMEASURED)

    def test_ratio_at_the_threshold_is_tolerated(self):
        # 1 bad of 5 = 0.20 exactly; the default threshold is 0.20 and is not exceeded.
        v = decide(self.report(call("ls"), call("ls"), call("ls"), call("ls"), "{bad"),
                   max_unreviewed=0.2)
        self.assertEqual(v.code, EXIT_CLEAR)

    def test_ratio_over_the_threshold_is_incomplete(self):
        v = decide(self.report(call("ls"), "{bad"), max_unreviewed=0.2)
        self.assertEqual(v.code, EXIT_UNMEASURED)

    def test_zero_tolerance_rejects_any_unread_line(self):
        v = decide(self.report(call("ls"), "{bad"), max_unreviewed=0.0)
        self.assertEqual(v.code, EXIT_UNMEASURED)

    def test_empty_log_cannot_be_measured(self):
        v = decide(self.report())
        self.assertEqual(v.name, "NO_INPUT")
        self.assertEqual(v.code, EXIT_UNMEASURED)

    def test_score_never_changes_the_verdict(self):
        one = decide(self.report(call("CRIT")))
        five = decide(self.report(*[call("CRIT")] * 5))
        self.assertEqual(one.name, five.name)
        self.assertEqual(one.code, five.code)
        self.assertNotEqual(one.score, five.score)

    def test_reason_is_human_readable(self):
        v = decide(self.report(call("CRIT")))
        self.assertIn("1", v.reason)

    def test_verdict_is_frozen(self):
        v = decide(self.report(call("ls")))
        with self.assertRaises(Exception):
            v.name = "NOPE"


if __name__ == "__main__":
    unittest.main()
