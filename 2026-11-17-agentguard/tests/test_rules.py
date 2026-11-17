"""Tests for agentguard.rules — declarative rule loading that refuses to half-load."""

import os
import tempfile
import unittest

from agentguard.rules import (
    RULE_KINDS,
    SEVERITIES,
    SEVERITY_RANK,
    Rule,
    RuleError,
    RuleSet,
)


MINIMAL = """
[[rule]]
id = "AG-001"
title = "destructive shell"
severity = "CRITICAL"
kind = "regex"
field = "args"
pattern = 'rm -rf'
message = "recursive delete"
"""


class TestSeverityModel(unittest.TestCase):
    def test_severity_order_is_total_and_descending(self):
        self.assertEqual(SEVERITIES, ("CRITICAL", "HIGH", "MEDIUM", "LOW"))
        self.assertGreater(SEVERITY_RANK["CRITICAL"], SEVERITY_RANK["HIGH"])
        self.assertGreater(SEVERITY_RANK["HIGH"], SEVERITY_RANK["MEDIUM"])
        self.assertGreater(SEVERITY_RANK["MEDIUM"], SEVERITY_RANK["LOW"])

    def test_rule_kinds_are_declared(self):
        self.assertIn("regex", RULE_KINDS)
        self.assertIn("path_outside", RULE_KINDS)


class TestLoadRules(unittest.TestCase):
    def test_minimal_ruleset_loads(self):
        rs = RuleSet.loads(MINIMAL)
        self.assertEqual(len(rs.rules), 1)
        rule = rs.rules[0]
        self.assertEqual(rule.id, "AG-001")
        self.assertEqual(rule.severity, "CRITICAL")
        self.assertEqual(rule.kind, "regex")

    def test_defaults_are_explicit_not_inferred(self):
        rule = RuleSet.loads(MINIMAL).rules[0]
        self.assertIsNone(rule.tool)
        self.assertTrue(rule.enabled)
        self.assertIsNone(rule.remediation)

    def test_empty_document_is_a_rule_error_not_an_empty_ruleset(self):
        with self.assertRaises(RuleError):
            RuleSet.loads("")

    def test_document_without_rules_table_is_a_rule_error(self):
        with self.assertRaises(RuleError):
            RuleSet.loads("[meta]\nname = 'x'\n")

    def test_missing_id_is_rejected(self):
        text = MINIMAL.replace('id = "AG-001"', "")
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_duplicate_id_is_rejected(self):
        text = MINIMAL + MINIMAL.replace("AG-001", "AG-001")
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_unknown_severity_is_rejected(self):
        text = MINIMAL.replace('"CRITICAL"', '"SEVERE"')
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_unknown_kind_is_rejected(self):
        text = MINIMAL.replace('kind = "regex"', 'kind = "vibes"')
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_regex_without_pattern_is_rejected(self):
        text = MINIMAL.replace("pattern = 'rm -rf'", "")
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_invalid_regex_is_rejected_at_load_time(self):
        text = MINIMAL.replace("pattern = 'rm -rf'", "pattern = 'rm[('")
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_unknown_key_is_rejected_so_a_typo_cannot_silently_disable_a_rule(self):
        text = MINIMAL.replace('field = "args"', 'feild = "args"')
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_unknown_field_target_is_rejected(self):
        text = MINIMAL.replace('field = "args"', 'field = "stdout"')
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_missing_message_is_rejected(self):
        text = MINIMAL.replace('message = "recursive delete"', "")
        with self.assertRaises(RuleError):
            RuleSet.loads(text)

    def test_error_names_the_offending_rule(self):
        text = MINIMAL.replace('"CRITICAL"', '"SEVERE"')
        with self.assertRaises(RuleError) as ctx:
            RuleSet.loads(text)
        self.assertIn("AG-001", str(ctx.exception))

    def test_disabled_rule_is_kept_and_marked(self):
        text = MINIMAL + "\nenabled = false\n"
        rs = RuleSet.loads(text)
        self.assertFalse(rs.rules[0].enabled)

    def test_load_from_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "rules.toml")
            with open(p, "w", encoding="utf-8") as f:
                f.write(MINIMAL)
            rs = RuleSet.load(p)
        self.assertEqual(len(rs.rules), 1)

    def test_missing_file_raises_filenotfound(self):
        with self.assertRaises(FileNotFoundError):
            RuleSet.load("/nonexistent/rules.toml")

    def test_malformed_toml_is_a_rule_error(self):
        with self.assertRaises(RuleError):
            RuleSet.loads("[[rule]\nid='x'")

    def test_ruleset_is_frozen(self):
        rs = RuleSet.loads(MINIMAL)
        with self.assertRaises(Exception):
            rs.rules = ()

    def test_tool_accepts_a_comma_separated_glob_list(self):
        text = MINIMAL.replace('field = "args"', 'field = "args"\ntool = "write_file,patch,edit*"')
        rule = RuleSet.loads(text).rules[0]
        for name in ("write_file", "patch", "edit", "edit_file"):
            self.assertTrue(rule.matches_tool(name), name)
        for name in ("read_file", "terminal"):
            self.assertFalse(rule.matches_tool(name), name)

    def test_no_tool_means_the_rule_applies_to_every_tool(self):
        rule = RuleSet.loads(MINIMAL).rules[0]
        self.assertTrue(rule.matches_tool("anything"))

    def test_blank_entries_in_the_glob_list_are_ignored(self):
        text = MINIMAL.replace('field = "args"', 'field = "args"\ntool = " , write_file , "')
        rule = RuleSet.loads(text).rules[0]
        self.assertTrue(rule.matches_tool("write_file"))
        self.assertFalse(rule.matches_tool(""))

    def test_ids_are_exposed_for_zero_hit_reporting(self):
        rs = RuleSet.loads(MINIMAL)
        self.assertEqual(rs.ids(), ("AG-001",))


if __name__ == "__main__":
    unittest.main()
