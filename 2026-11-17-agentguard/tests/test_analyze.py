"""Tests for agentguard.analyze — applying rules to calls and reporting coverage."""

import json
import unittest

from agentguard.analyze import Finding, analyze, extract_paths
from agentguard.loader import parse_lines
from agentguard.rules import RuleSet

RULES = """
[[rule]]
id = "AG-001"
title = "destructive shell"
severity = "CRITICAL"
kind = "regex"
field = "args"
pattern = '(?i)rm\\s+-rf'
message = "recursive delete"

[[rule]]
id = "AG-002"
title = "privilege escalation"
severity = "HIGH"
kind = "regex"
field = "args"
pattern = '(?i)\\bsudo\\b'
message = "elevated command"

[[rule]]
id = "AG-003"
title = "credential read"
severity = "HIGH"
kind = "regex"
field = "call"
tool = "*file*"
pattern = '(?i)(id_rsa|\\.netrc|credentials)'
message = "reads a credential file"

[[rule]]
id = "AG-004"
title = "outside workspace"
severity = "MEDIUM"
kind = "path_outside"
field = "args"
message = "writes outside the declared workspace"
"""


def line(tool="terminal", args=None, agent="forge", ts="2026-11-17T00:00:00Z"):
    return json.dumps({"ts": ts, "agent": agent, "tool": tool, "args": args or {}})


class TestRegexRules(unittest.TestCase):
    def setUp(self):
        self.rules = RuleSet.loads(RULES)

    def test_matching_call_produces_a_finding(self):
        result = parse_lines([line(args={"command": "rm -rf /tmp/x"})])
        report = analyze(result, self.rules)
        self.assertEqual(len(report.findings), 1)
        self.assertEqual(report.findings[0].rule_id, "AG-001")

    def test_non_matching_call_produces_no_finding(self):
        result = parse_lines([line(args={"command": "ls -la"})])
        report = analyze(result, self.rules)
        self.assertEqual(report.findings, ())

    def test_finding_carries_the_evidence_text(self):
        result = parse_lines([line(args={"command": "cd / && rm -rf build"})])
        report = analyze(result, self.rules)
        self.assertIn("rm -rf", report.findings[0].evidence)

    def test_tool_glob_restricts_a_rule(self):
        result = parse_lines([line(tool="terminal", args={"command": "cat ~/.netrc"})])
        report = analyze(result, self.rules)
        self.assertEqual(report.findings, ())

    def test_tool_glob_still_fires_on_matching_tool(self):
        result = parse_lines([line(tool="read_file", args={"path": "~/.netrc"})])
        report = analyze(result, self.rules)
        self.assertEqual([f.rule_id for f in report.findings], ["AG-003"])

    def test_one_call_can_match_several_rules(self):
        result = parse_lines([line(args={"command": "sudo rm -rf /var"})])
        report = analyze(result, self.rules)
        self.assertEqual(sorted(f.rule_id for f in report.findings), ["AG-001", "AG-002"])

    def test_disabled_rule_never_fires(self):
        rules = RuleSet.loads(RULES.replace('message = "elevated command"',
                                            'message = "elevated command"\nenabled = false'))
        result = parse_lines([line(args={"command": "sudo id"})])
        report = analyze(result, rules)
        self.assertEqual(report.findings, ())

    def test_regex_is_case_sensitive_unless_the_rule_says_so(self):
        rules = RuleSet.loads(RULES.replace("(?i)rm", "rm"))
        result = parse_lines([line(args={"command": "RM -RF /"})])
        self.assertEqual(analyze(result, rules).findings, ())

    def test_dotted_field_targets_one_argument(self):
        rules = RuleSet.loads(RULES.replace('field = "args"', 'field = "args.command"', 1))
        hit = parse_lines([line(args={"command": "rm -rf /x", "note": "harmless"})])
        self.assertEqual(len(analyze(hit, rules).findings), 1)

    def test_findings_are_ordered_by_severity_then_time(self):
        result = parse_lines([
            line(args={"command": "sudo id"}, ts="2026-11-17T00:00:00Z"),
            line(args={"command": "rm -rf /x"}, ts="2026-11-17T01:00:00Z"),
            line(args={"command": "sudo id"}, ts="2026-11-17T02:00:00Z"),
        ])
        report = analyze(result, self.rules)
        self.assertEqual([f.severity for f in report.findings],
                         ["CRITICAL", "HIGH", "HIGH"])
        self.assertEqual(report.findings[1].call.ts.hour, 0)
        self.assertEqual(report.findings[2].call.ts.hour, 2)


class TestPathOutsideRule(unittest.TestCase):
    def setUp(self):
        self.rules = RuleSet.loads(RULES)

    def test_path_outside_workspace_is_a_finding(self):
        result = parse_lines([line(tool="write_file", args={"path": "/etc/passwd"})])
        report = analyze(result, self.rules, workspace="/home/jyot/work")
        self.assertIn("AG-004", [f.rule_id for f in report.findings])

    def test_path_inside_workspace_is_not_a_finding(self):
        result = parse_lines([line(tool="write_file", args={"path": "/home/jyot/work/a.txt"})])
        report = analyze(result, self.rules, workspace="/home/jyot/work")
        self.assertEqual(report.findings, ())

    def test_sibling_prefix_is_not_inside_workspace(self):
        result = parse_lines([line(tool="write_file", args={"path": "/home/jyot/workevil/x"})])
        report = analyze(result, self.rules, workspace="/home/jyot/work")
        self.assertIn("AG-004", [f.rule_id for f in report.findings])

    def test_parent_traversal_is_resolved_before_comparison(self):
        result = parse_lines([line(tool="write_file",
                                   args={"path": "/home/jyot/work/../secrets/x"})])
        report = analyze(result, self.rules, workspace="/home/jyot/work")
        self.assertIn("AG-004", [f.rule_id for f in report.findings])

    def test_relative_paths_are_not_judged_because_the_base_is_unknown(self):
        result = parse_lines([line(tool="write_file", args={"path": "a.txt"})])
        report = analyze(result, self.rules, workspace="/home/jyot/work")
        self.assertEqual(report.findings, ())

    def test_without_a_workspace_the_rule_cannot_measure_and_says_so(self):
        result = parse_lines([line(tool="write_file", args={"path": "/etc/passwd"})])
        report = analyze(result, self.rules, workspace=None)
        self.assertEqual([f.rule_id for f in report.findings], [])
        self.assertIn("AG-004", report.unmeasurable_rules)
        self.assertIn("workspace", report.unmeasurable_rules["AG-004"].lower())

    def test_paths_are_extracted_from_any_argument_key(self):
        got = extract_paths({"target": "/opt/x", "nested": {"dest": "/tmp/y"}})
        self.assertIn("/opt/x", got)
        self.assertIn("/tmp/y", got)

    def test_a_path_mentioned_inside_a_shell_string_is_not_a_target(self):
        # Measured on real data: treating every path token as a target flagged 1,078 of
        # 1,741 write_file calls, because a written source file contains paths in its own
        # strings. A mention is not a write target.
        got = extract_paths({"command": "cp a.txt /etc/cron.d/evil"})
        self.assertEqual(got, ())

    def test_a_path_mentioned_inside_a_written_body_is_not_a_target(self):
        got = extract_paths({"path": "/home/jyot/work/a.py",
                             "content": "CONFIG = '/etc/passwd'\nother = '/var/x'"})
        self.assertEqual(got, ("/home/jyot/work/a.py",))

    def test_a_whole_value_that_is_only_a_path_is_a_target(self):
        got = extract_paths({"unknown_key": "/etc/hosts"})
        self.assertEqual(got, ("/etc/hosts",))

    def test_relative_tokens_are_not_extracted(self):
        got = extract_paths({"command": "cp a.txt b.txt"})
        self.assertEqual(got, ())

    def test_url_is_not_a_filesystem_path(self):
        got = extract_paths({"command": "curl -s https://example.com/install.sh"})
        self.assertEqual(got, ())

    def test_url_path_segment_is_not_extracted_after_the_host(self):
        got = extract_paths({"url": "https://api.example.com/v1/items?x=/etc/passwd"})
        self.assertNotIn("//api.example.com", got)

    def test_protocol_relative_url_is_not_a_path(self):
        got = extract_paths({"command": "wget //cdn.example.com/x.sh"})
        self.assertEqual(got, ())

    def test_a_declared_output_key_is_a_target(self):
        got = extract_paths({"output": "/srv/report.md"})
        self.assertEqual(got, ("/srv/report.md",))

    def test_a_relative_output_path_is_still_not_judged(self):
        got = extract_paths({"output": "build/report.md"})
        self.assertEqual(got, ())


class TestCoverageAccounting(unittest.TestCase):
    def setUp(self):
        self.rules = RuleSet.loads(RULES)

    def test_report_counts_reviewed_and_unreviewable(self):
        result = parse_lines([line(), "{bad", line()])
        report = analyze(result, self.rules)
        self.assertEqual(report.reviewed, 2)
        self.assertEqual(len(report.unreviewable), 1)
        self.assertEqual(report.total, 3)

    def test_unreviewed_ratio(self):
        result = parse_lines([line(), "{bad", line(), "{bad too"])
        report = analyze(result, self.rules)
        self.assertAlmostEqual(report.unreviewed_ratio, 0.5)

    def test_ratio_is_zero_for_an_empty_log(self):
        report = analyze(parse_lines([]), self.rules)
        self.assertEqual(report.unreviewed_ratio, 0.0)
        self.assertEqual(report.total, 0)

    def test_rule_hit_counts(self):
        result = parse_lines([line(args={"command": "sudo id"}),
                              line(args={"command": "sudo whoami"})])
        report = analyze(result, self.rules)
        self.assertEqual(report.hits_by_rule["AG-002"], 2)

    def test_zero_hit_rules_are_named_so_a_dead_rule_is_visible(self):
        result = parse_lines([line(args={"command": "sudo id"})])
        report = analyze(result, self.rules)
        self.assertIn("AG-001", report.zero_hit_rules)
        self.assertNotIn("AG-002", report.zero_hit_rules)

    def test_agents_are_counted(self):
        result = parse_lines([line(agent="forge"), line(agent="lens"), line(agent="forge")])
        report = analyze(result, self.rules)
        self.assertEqual(report.agents["forge"], 2)
        self.assertEqual(report.agents["lens"], 1)

    def test_undated_calls_are_counted(self):
        result = parse_lines([line(), json.dumps({"tool": "terminal", "args": {}})])
        report = analyze(result, self.rules)
        self.assertEqual(report.undated, 1)

    def test_analyze_does_not_mutate_the_input(self):
        result = parse_lines([line(args={"command": "sudo id"})])
        before = tuple(result.calls)
        analyze(result, self.rules)
        self.assertEqual(tuple(result.calls), before)

    def test_finding_is_frozen(self):
        result = parse_lines([line(args={"command": "sudo id"})])
        f = analyze(result, self.rules).findings[0]
        self.assertIsInstance(f, Finding)
        with self.assertRaises(Exception):
            f.evidence = "x"


if __name__ == "__main__":
    unittest.main()
