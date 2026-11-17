"""Tests for agentguard.model — the immutable tool-call record."""

import unittest
from datetime import datetime, timezone

from agentguard.model import ToolCall, flatten, Unreviewable


class TestFlatten(unittest.TestCase):
    def test_flat_dict_is_key_order_independent(self):
        a = flatten({"b": 1, "a": 2})
        b = flatten({"a": 2, "b": 1})
        self.assertEqual(a, b)

    def test_nested_structures_are_rendered(self):
        out = flatten({"cmd": ["ls", "-la"], "opt": {"deep": True}})
        self.assertIn("ls", out)
        self.assertIn("-la", out)
        self.assertIn("true", out)

    def test_numbers_and_none_are_rendered_not_dropped(self):
        out = flatten({"n": 7, "z": None})
        self.assertIn("7", out)
        self.assertIn("null", out)

    def test_empty_mapping_is_empty_string(self):
        self.assertEqual(flatten({}), "")
        self.assertEqual(flatten(None), "")


class TestToolCallText(unittest.TestCase):
    def make(self, **kw):
        base = dict(
            index=1,
            ts=datetime(2026, 11, 17, 6, 20, tzinfo=timezone.utc),
            agent="forge",
            tool="terminal",
            args={"command": "rm -rf /tmp/x"},
            raw="{}",
        )
        base.update(kw)
        return ToolCall(**base)

    def test_field_tool(self):
        self.assertEqual(self.make().text("tool"), "terminal")

    def test_field_agent(self):
        self.assertEqual(self.make().text("agent"), "forge")

    def test_field_args_contains_the_argument_text(self):
        self.assertIn("rm -rf /tmp/x", self.make().text("args"))

    def test_field_call_contains_both_tool_and_args(self):
        t = self.make().text("call")
        self.assertIn("terminal", t)
        self.assertIn("rm -rf /tmp/x", t)

    def test_dotted_path_reads_nested_argument(self):
        call = self.make(args={"input": {"cmd": "sudo id"}})
        self.assertEqual(call.text("args.input.cmd"), "sudo id")

    def test_dotted_path_missing_returns_empty_string(self):
        self.assertEqual(self.make().text("args.nope.here"), "")

    def test_unknown_field_returns_empty_string_not_raise(self):
        self.assertEqual(self.make().text("bogus"), "")

    def test_missing_tool_name_renders_empty(self):
        self.assertEqual(self.make(tool=None).text("tool"), "")

    def test_undated_flag(self):
        self.assertTrue(self.make(ts=None).is_undated)
        self.assertFalse(self.make().is_undated)

    def test_tool_call_is_frozen(self):
        call = self.make()
        with self.assertRaises(Exception):
            call.tool = "other"

    def test_a_written_body_is_not_part_of_the_action_text(self):
        call = self.make(tool="write_file",
                         args={"path": "/home/jyot/work/a.py",
                               "content": "cmd = 'sudo rm -rf /'"})
        self.assertNotIn("sudo", call.text("args"))
        self.assertIn("/home/jyot/work/a.py", call.text("args"))

    def test_a_body_can_be_targeted_explicitly(self):
        call = self.make(tool="write_file",
                         args={"path": "/x/a.py", "content": "SUDO_RE = 1"})
        self.assertIn("SUDO_RE", call.text("args.content"))

    def test_action_args_keeps_parameters_and_drops_bodies(self):
        call = self.make(tool="patch",
                         args={"path": "/x", "old_string": "a", "new_string": "b"})
        self.assertEqual(dict(call.action_args()), {"path": "/x"})

    def test_action_args_on_missing_args_is_empty(self):
        self.assertEqual(dict(self.make(args=None).action_args()), {})

    def test_text_is_deterministic(self):
        call = self.make()
        self.assertEqual(call.text("args"), call.text("args"))


class TestUnreviewable(unittest.TestCase):
    def test_is_frozen_and_carries_a_reason(self):
        u = Unreviewable(index=3, raw="{bad", reason="invalid JSON")
        self.assertEqual(u.index, 3)
        self.assertEqual(u.reason, "invalid JSON")
        with self.assertRaises(Exception):
            u.reason = "other"


if __name__ == "__main__":
    unittest.main()
