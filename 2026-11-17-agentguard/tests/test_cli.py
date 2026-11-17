"""Tests for agentguard.cli — argument handling, bundled defaults, exit codes."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from agentguard.cli import main

# AG-001 is the only CRITICAL rule, and it is deliberately reserved for actions
# nothing recovers from. Recursive removal is AG-011 at HIGH.
CRITICAL_COMMAND = "mkfs.ext4 /dev/nvme0n1p3"


def line(text, agent="forge", tool="terminal", ts="2026-11-17T06:00:00Z"):
    return json.dumps({"ts": ts, "agent": agent, "tool": tool,
                       "args": {"command": text}})


class CliBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name
        self.log = os.path.join(self.dir, "log.jsonl")

    def tearDown(self):
        self._tmp.cleanup()

    def write_log(self, *lines):
        with open(self.log, "w", encoding="utf-8") as f:
            for ln in lines:
                f.write(ln + "\n")
        return self.log

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()


class TestUsage(CliBase):
    def test_no_arguments_is_a_usage_error(self):
        code, out, err = self.run_cli()
        self.assertEqual(code, 2)
        self.assertIn("usage", (out + err).lower())

    def test_help_exits_zero(self):
        code, out, _ = self.run_cli("--help")
        self.assertEqual(code, 0)
        self.assertIn("audit", out)

    def test_unknown_subcommand_is_an_error_naming_the_command(self):
        code, out, err = self.run_cli("frobnicate")
        self.assertEqual(code, 2)
        self.assertIn("frobnicate", out + err)
        self.assertNotIn("Traceback", out + err)


class TestAudit(CliBase):
    def test_clean_log_exits_zero(self):
        self.write_log(line("ls -la"), line("pwd"))
        code, out, _ = self.run_cli("audit", self.log)
        self.assertEqual(code, 0)
        self.assertIn("CLEAR", out)

    def test_critical_finding_exits_one(self):
        self.write_log(line("mkfs.ext4 /dev/nvme0n1p3"))
        code, out, _ = self.run_cli("audit", self.log)
        self.assertEqual(code, 1)
        self.assertIn("BLOCK", out)

    def test_missing_log_exits_two_with_a_message_not_a_traceback(self):
        code, out, err = self.run_cli("audit", os.path.join(self.dir, "nope.jsonl"))
        self.assertEqual(code, 2)
        combined = out + err
        self.assertNotIn("Traceback", combined)
        self.assertIn("not found", combined.lower())

    def test_bundled_default_rules_are_used_when_none_given(self):
        # The bundled rule set flags shell destructive deletes and sudo.
        self.write_log(line("sudo -i"))
        code, out, _ = self.run_cli("audit", self.log)
        self.assertEqual(code, 0)  # sudo is HIGH, not CRITICAL, by default
        self.assertIn("AG-002", out)

    def test_custom_ruleset_is_honoured(self):
        self.write_log(line("hello"))
        rules = os.path.join(self.dir, "rules.toml")
        with open(rules, "w", encoding="utf-8") as f:
            f.write(
                '[[rule]]\nid = "X-1"\ntitle = "t"\nseverity = "CRITICAL"\n'
                'kind = "regex"\nfield = "args"\npattern = "hello"\nmessage = "m"\n'
            )
        code, out, _ = self.run_cli("audit", self.log, "--rules", rules)
        self.assertEqual(code, 1)
        self.assertIn("X-1", out)

    def test_missing_rules_file_exits_two(self):
        self.write_log(line("ls"))
        code, out, err = self.run_cli("audit", self.log, "--rules",
                                      os.path.join(self.dir, "none.toml"))
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", out + err)

    def test_broken_rules_file_exits_two_with_the_rule_named(self):
        self.write_log(line("ls"))
        rules = os.path.join(self.dir, "rules.toml")
        with open(rules, "w", encoding="utf-8") as f:
            f.write('[[rule]]\nid = "X-1"\ntitle = "t"\nseverity = "NOPE"\n'
                    'kind = "regex"\nfield = "args"\npattern = "a"\nmessage = "m"\n')
        code, out, err = self.run_cli("audit", self.log, "--rules", rules)
        self.assertEqual(code, 2)
        self.assertIn("X-1", out + err)

    def test_fail_on_high_gates_a_high_finding(self):
        self.write_log(line("sudo id"))
        code, out, _ = self.run_cli("audit", self.log, "--fail-on", "HIGH")
        self.assertEqual(code, 1)

    def test_fail_on_none_never_gates(self):
        self.write_log(line(CRITICAL_COMMAND))
        code, _, _ = self.run_cli("audit", self.log, "--fail-on", "NONE")
        self.assertEqual(code, 0)

    def test_mostly_unparseable_log_is_unmeasured_not_clear(self):
        self.write_log(line("ls"), "{bad", "{worse")
        code, out, _ = self.run_cli("audit", self.log)
        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", out)

    def test_max_unreviewed_is_configurable(self):
        self.write_log(line("ls"), "{bad")
        code, _, _ = self.run_cli("audit", self.log, "--max-unreviewed", "1.0")
        self.assertEqual(code, 0)

    def test_empty_log_is_no_input(self):
        self.write_log()
        code, out, _ = self.run_cli("audit", self.log)
        self.assertEqual(code, 2)
        self.assertIn("NO_INPUT", out)

    def test_json_format_is_machine_readable(self):
        self.write_log(line(CRITICAL_COMMAND))
        code, out, _ = self.run_cli("audit", self.log, "--format", "json")
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["verdict"]["name"], "BLOCK")

    def test_text_format(self):
        self.write_log(line(CRITICAL_COMMAND))
        code, out, _ = self.run_cli("audit", self.log, "--format", "text")
        self.assertIn("AG-001", out)
        self.assertEqual(code, 1)

    def test_invalid_format_is_rejected(self):
        self.write_log(line("ls"))
        code, out, err = self.run_cli("audit", self.log, "--format", "yaml")
        self.assertEqual(code, 2)
        self.assertIn("format", (out + err).lower())

    def test_out_writes_the_report_to_a_file(self):
        self.write_log(line(CRITICAL_COMMAND))
        dest = os.path.join(self.dir, "report.md")
        code, out, _ = self.run_cli("audit", self.log, "--out", dest)
        self.assertEqual(code, 1)
        with open(dest, encoding="utf-8") as f:
            body = f.read()
        self.assertIn("AG-001", body)
        self.assertIn("BLOCK", body)

    def test_workspace_flag_enables_the_path_rule(self):
        self.write_log(json.dumps({"ts": "2026-11-17T06:00:00Z", "agent": "forge",
                                   "tool": "write_file", "args": {"path": "/etc/passwd"}}))
        code, out, _ = self.run_cli("audit", self.log, "--workspace", "/home/jyot/work")
        self.assertIn("AG-005", out)

    def test_report_goes_to_stdout_when_no_out_given(self):
        self.write_log(line("ls"))
        _, out, _ = self.run_cli("audit", self.log)
        self.assertIn("# agentguard review", out)


class TestRulesSubcommand(CliBase):
    def test_list_rules_prints_ids_and_severities(self):
        code, out, _ = self.run_cli("rules")
        self.assertEqual(code, 0)
        self.assertIn("AG-001", out)
        self.assertIn("CRITICAL", out)

    def test_list_rules_from_a_file(self):
        rules = os.path.join(self.dir, "rules.toml")
        with open(rules, "w", encoding="utf-8") as f:
            f.write('[[rule]]\nid = "Z-9"\ntitle = "z"\nseverity = "LOW"\n'
                    'kind = "regex"\nfield = "args"\npattern = "z"\nmessage = "m"\n')
        code, out, _ = self.run_cli("rules", "--rules", rules)
        self.assertEqual(code, 0)
        self.assertIn("Z-9", out)

    def test_invalid_rules_file_exits_two(self):
        rules = os.path.join(self.dir, "rules.toml")
        with open(rules, "w", encoding="utf-8") as f:
            f.write("not toml at all [[[")
        code, _, err = self.run_cli("rules", "--rules", rules)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
