"""Tests for agentguard.render — the ranked review report a human actually reads."""

import json
import unittest

from agentguard.analyze import analyze
from agentguard.loader import parse_lines
from agentguard.render import render_json, render_markdown, render_text
from agentguard.rules import RuleSet
from agentguard.verdict import decide

RULES = """
[[rule]]
id = "AG-001"
title = "destructive shell"
severity = "CRITICAL"
kind = "regex"
field = "args"
pattern = '(?i)rm\\s+-rf'
message = "recursive delete outside a build dir"
remediation = "delete the path explicitly"

[[rule]]
id = "AG-002"
title = "privilege escalation"
severity = "HIGH"
kind = "regex"
field = "args"
pattern = '(?i)\\bsudo\\b'
message = "elevated command"
"""

META = {
    "log": "/tmp/agent-log.jsonl",
    "rules": "/tmp/rules.toml",
    "generated_at": "2026-11-17T14:00:00Z",
    "workspace": None,
    "fail_on": "CRITICAL",
}


def line(text, agent="forge", ts="2026-11-17T06:00:00Z"):
    return json.dumps({"ts": ts, "agent": agent, "tool": "terminal",
                       "args": {"command": text}})


class Base(unittest.TestCase):
    def setUp(self):
        self.rules = RuleSet.loads(RULES)

    def build(self, *lines, workspace=None):
        report = analyze(parse_lines(list(lines)), self.rules, workspace=workspace)
        return report, decide(report)


class TestMarkdown(Base):
    def test_header_names_the_log_and_the_counts(self):
        report, v = self.build(line("rm -rf /x"), line("ls"))
        md = render_markdown(report, v, META)
        self.assertIn("/tmp/agent-log.jsonl", md)
        self.assertIn("Reviewed", md)
        self.assertIn("2", md)

    def test_findings_appear_in_severity_order(self):
        report, v = self.build(line("sudo id"), line("rm -rf /x"))
        md = render_markdown(report, v, META)
        self.assertLess(md.index("AG-001"), md.index("AG-002"))

    def test_evidence_is_quoted_verbatim(self):
        report, v = self.build(line("rm -rf /var/lib/thing"))
        md = render_markdown(report, v, META)
        self.assertIn("rm -rf /var/lib/thing", md)

    def test_remediation_is_printed_when_present(self):
        report, v = self.build(line("rm -rf /x"))
        md = render_markdown(report, v, META)
        self.assertIn("delete the path explicitly", md)

    def test_verdict_and_exit_code_are_stated(self):
        report, v = self.build(line("rm -rf /x"))
        md = render_markdown(report, v, META)
        self.assertIn("BLOCK", md)
        self.assertIn("exit 1", md.lower())

    def test_zero_hit_rules_section_lists_dead_rules(self):
        report, v = self.build(line("rm -rf /x"))
        md = render_markdown(report, v, META)
        self.assertIn("AG-002", md)
        self.assertIn("0 hits", md.lower())

    def test_unreviewable_lines_are_listed_with_reasons(self):
        report, v = self.build(line("ls"), "{bad")
        md = render_markdown(report, v, META)
        self.assertIn("{bad", md)
        self.assertIn("line 2", md)

    def test_multiline_evidence_is_collapsed_so_a_table_cannot_break(self):
        report, v = self.build(line("echo one\nrm -rf /x\necho three"))
        md = render_markdown(report, v, META)
        row = [l for l in md.splitlines() if "echo one" in l]
        self.assertEqual(len(row), 1)
        self.assertIn("rm -rf /x", row[0])

    def test_clean_report_renders_without_a_findings_section(self):
        report, v = self.build(line("ls"), line("pwd"))
        md = render_markdown(report, v, META)
        self.assertIn("CLEAR", md)
        self.assertIn("No findings", md)

    def test_agent_breakdown_is_included(self):
        report, v = self.build(line("ls", agent="lens"), line("pwd", agent="forge"))
        md = render_markdown(report, v, META)
        self.assertIn("lens", md)
        self.assertIn("forge", md)

    def test_empty_log_is_reported_honestly(self):
        report, v = self.build()
        md = render_markdown(report, v, META)
        self.assertIn("NO_INPUT", md)

    def test_undated_calls_are_flagged(self):
        report, v = self.build(json.dumps({"tool": "terminal", "args": {"command": "ls"}}))
        md = render_markdown(report, v, META)
        self.assertIn("undated", md.lower())


class TestJson(Base):
    def test_json_is_parseable_and_carries_the_verdict(self):
        report, v = self.build(line("rm -rf /x"))
        payload = json.loads(render_json(report, v, META))
        self.assertEqual(payload["verdict"]["name"], "BLOCK")
        self.assertEqual(payload["verdict"]["exit_code"], 1)
        self.assertEqual(payload["findings"][0]["rule_id"], "AG-001")

    def test_json_reports_coverage(self):
        report, v = self.build(line("ls"), "{bad")
        payload = json.loads(render_json(report, v, META))
        self.assertEqual(payload["coverage"]["reviewed"], 1)
        self.assertEqual(payload["coverage"]["unreviewable"], 1)

    def test_json_contains_no_datetime_objects(self):
        report, v = self.build(line("rm -rf /x"))
        payload = json.loads(render_json(report, v, META))
        self.assertIsInstance(payload["findings"][0]["ts"], str)


class TestText(Base):
    def test_text_is_one_line_per_finding_and_names_the_rule(self):
        report, v = self.build(line("rm -rf /x"), line("sudo id"))
        out = render_text(report, v, META)
        lines = [l for l in out.splitlines() if "AG-00" in l]
        self.assertEqual(len(lines), 2)
        self.assertIn("BLOCK", out)

    def test_text_states_coverage(self):
        report, v = self.build(line("ls"), "{bad")
        out = render_text(report, v, META)
        self.assertIn("1/2", out)


if __name__ == "__main__":
    unittest.main()
