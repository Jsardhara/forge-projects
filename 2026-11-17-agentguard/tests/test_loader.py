"""Tests for agentguard.loader — JSONL ingestion that reports what it could not read."""

import json
import os
import tempfile
import unittest

from agentguard.loader import load_jsonl, parse_lines


def call_line(**kw):
    base = {
        "ts": "2026-11-17T06:20:00Z",
        "agent": "forge",
        "tool": "terminal",
        "args": {"command": "ls"},
    }
    base.update(kw)
    return json.dumps(base)


class TestParseLinesHappyPath(unittest.TestCase):
    def test_single_call_is_parsed(self):
        result = parse_lines([call_line()])
        self.assertEqual(len(result.calls), 1)
        self.assertEqual(result.unreviewable, ())
        self.assertEqual(result.total_lines, 1)

    def test_index_is_one_based_line_number(self):
        result = parse_lines([call_line(), call_line()])
        self.assertEqual([c.index for c in result.calls], [1, 2])

    def test_blank_lines_are_skipped_and_not_counted(self):
        result = parse_lines(["", call_line(), "   "])
        self.assertEqual(result.total_lines, 1)
        self.assertEqual(len(result.calls), 1)

    def test_timestamp_is_parsed_to_utc(self):
        result = parse_lines([call_line(ts="2026-11-17T06:20:00Z")])
        call = result.calls[0]
        self.assertIsNotNone(call.ts)
        self.assertEqual(call.ts.year, 2026)
        self.assertEqual(call.ts.hour, 6)
        self.assertEqual(call.ts.utcoffset().total_seconds(), 0)

    def test_offset_timestamp_is_normalised_to_utc(self):
        result = parse_lines([call_line(ts="2026-11-17T01:20:00-05:00")])
        self.assertEqual(result.calls[0].ts.hour, 6)

    def test_epoch_seconds_timestamp_is_accepted(self):
        # 1794873600 = 2026-11-17T00:00:00Z, computed not remembered.
        result = parse_lines([call_line(ts=1794873600)])
        self.assertEqual(result.calls[0].ts.isoformat(), "2026-11-17T00:00:00+00:00")

    def test_missing_timestamp_is_undated_not_dropped(self):
        line = json.dumps({"agent": "a", "tool": "terminal", "args": {"command": "ls"}})
        result = parse_lines([line])
        self.assertEqual(len(result.calls), 1)
        self.assertTrue(result.calls[0].is_undated)

    def test_alternate_key_names_are_accepted(self):
        line = json.dumps(
            {"timestamp": "2026-11-17T00:00:00Z", "agent_id": "tempo",
             "tool_name": "write_file", "arguments": {"path": "/tmp/a"}}
        )
        call = parse_lines([line]).calls[0]
        self.assertEqual(call.agent, "tempo")
        self.assertEqual(call.tool, "write_file")
        self.assertIn("/tmp/a", call.text("args"))

    def test_arguments_given_as_json_string_are_parsed(self):
        line = json.dumps({"tool": "terminal", "args": "{\"command\": \"sudo id\"}"})
        call = parse_lines([line]).calls[0]
        self.assertEqual(call.text("args.command"), "sudo id")

    def test_arguments_given_as_plain_string_are_kept_verbatim(self):
        line = json.dumps({"tool": "terminal", "args": "sudo id"})
        call = parse_lines([line]).calls[0]
        self.assertIn("sudo id", call.text("args"))

    def test_openai_style_function_wrapper_is_unwrapped(self):
        line = json.dumps(
            {"ts": "2026-11-17T00:00:00Z",
             "tool_calls": [{"function": {"name": "terminal",
                                          "arguments": "{\"command\": \"whoami\"}"}}]}
        )
        call = parse_lines([line]).calls[0]
        self.assertEqual(call.tool, "terminal")
        self.assertIn("whoami", call.text("args"))


class TestParseLinesRefusals(unittest.TestCase):
    def test_invalid_json_is_unreviewable(self):
        result = parse_lines(["{not json"])
        self.assertEqual(result.calls, ())
        self.assertEqual(len(result.unreviewable), 1)
        self.assertIn("json", result.unreviewable[0].reason.lower())

    def test_json_array_line_is_unreviewable(self):
        result = parse_lines(["[1, 2, 3]"])
        self.assertEqual(len(result.unreviewable), 1)

    def test_non_object_scalar_is_unreviewable(self):
        result = parse_lines(["42"])
        self.assertEqual(len(result.unreviewable), 1)

    def test_missing_tool_name_is_unreviewable_with_reason(self):
        result = parse_lines([json.dumps({"agent": "a", "args": {"command": "ls"}})])
        self.assertEqual(result.calls, ())
        self.assertIn("tool", result.unreviewable[0].reason.lower())

    def test_unreviewable_keeps_the_raw_line_for_the_reviewer(self):
        result = parse_lines(['{"agent":"a"}'])
        self.assertEqual(result.unreviewable[0].raw, '{"agent":"a"}')

    def test_unreviewable_keeps_the_line_number(self):
        result = parse_lines([call_line(), "{bad"])
        self.assertEqual(result.unreviewable[0].index, 2)

    def test_total_lines_counts_reviewable_and_unreviewable(self):
        result = parse_lines([call_line(), "{bad", call_line()])
        self.assertEqual(result.total_lines, 3)

    def test_empty_input_yields_empty_result(self):
        result = parse_lines([])
        self.assertEqual(result.total_lines, 0)
        self.assertEqual(result.calls, ())
        self.assertEqual(result.unreviewable, ())


class TestLoadJsonl(unittest.TestCase):
    def test_loads_from_disk(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "log.jsonl")
            with open(p, "w", encoding="utf-8") as f:
                f.write(call_line() + "\n" + call_line() + "\n")
            result = load_jsonl(p)
        self.assertEqual(len(result.calls), 2)

    def test_missing_file_raises_filenotfound(self):
        with self.assertRaises(FileNotFoundError):
            load_jsonl("/nonexistent/agentguard-log.jsonl")

    def test_invalid_utf8_in_a_structural_position_is_unreviewable(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "log.jsonl")
            with open(p, "wb") as f:
                f.write(b'{"tool":\xff\xfe}\n')
                f.write((call_line() + "\n").encode())
            result = load_jsonl(p)
        self.assertEqual(len(result.calls), 1)
        self.assertEqual(len(result.unreviewable), 1)

    def test_invalid_utf8_inside_a_string_does_not_crash_and_is_kept(self):
        # Decoding is lossy, not fatal: the call survives with U+FFFD in place of
        # the bad bytes, so the reviewer still sees that this call happened.
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "log.jsonl")
            with open(p, "wb") as f:
                f.write(b'{"tool":"terminal","args":{"command":"echo \xff\xfe"}}\n')
            result = load_jsonl(p)
        self.assertEqual(len(result.calls), 1)
        self.assertIn("\ufffd", result.calls[0].text("args"))


if __name__ == "__main__":
    unittest.main()
