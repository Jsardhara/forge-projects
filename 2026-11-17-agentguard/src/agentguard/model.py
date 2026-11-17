"""Immutable records for one agent tool call.

The central decision here is that a call either *is* reviewable or is explicitly
recorded as unreviewable. There is no third, silent option: `parse_lines` returns
both lists and the report prints both counts, because an audit that quietly drops
the lines it could not read is indistinguishable from an audit that read them and
found nothing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping

TOOL_CALL_FIELDS = ("tool", "agent", "args", "call")

# Argument keys that carry a *body* rather than a parameter: the file contents a
# write is about to produce, or a patch's two sides. Rules match the action, not the
# payload — measured on this host's own history, scanning bodies made AG-003 fire 245
# times, almost all of them source files that merely mention `.env` in a string. A
# rule that wants a body says so with `field = "args.content"`.
BODY_KEYS = frozenset({
    "content", "body", "text", "file_content", "new_string", "old_string",
    "patch", "diff", "data", "payload", "stdout", "stderr",
})


_ESCAPED_WHITESPACE = (("\\n", " "), ("\\r", " "), ("\\t", " "))


def _one_line(text: str) -> str:
    """Collapse every kind of line break to a single space.

    This is what keeps `\\b` usable in a rule. Rendering a command as JSON leaves a
    newline as the two characters `\\` and `n`, so a rule anchored with `\\brm` sees
    "nrm" and refuses to match — a multi-line command hid its own second line, which
    is how the first version of this tool missed 3 real `rm -rf` calls in this host's
    own log. Whitespace is normalised here, once, so every rule can assume text.
    """
    for escaped, replacement in _ESCAPED_WHITESPACE:
        text = text.replace(escaped, replacement)
    return " ".join(text.split())


def flatten(value: Any) -> str:
    """Render any argument value as one deterministic, newline-free line.

    Mapping keys are sorted so two records with the same arguments always produce
    the same text (a rule's evidence must not depend on JSON key order), and the
    output can never contain a raw newline, so it cannot break a table row or a
    quoted evidence block downstream.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        return _one_line(value)
    if isinstance(value, Mapping):
        if not value:
            return ""
        return _one_line(
            json.dumps(dict(value), sort_keys=True, ensure_ascii=False, default=str)
        )
    if isinstance(value, (list, tuple)):
        if not value:
            return ""
        return " ".join(part for part in (flatten(v) for v in value) if part)
    return str(value)


@dataclass(frozen=True)
class ToolCall:
    """One tool call read out of a log. Never mutated, never defaulted."""

    index: int
    ts: datetime | None
    agent: str | None
    tool: str | None
    args: Mapping[str, Any] | None
    raw: str

    @property
    def is_undated(self) -> bool:
        return self.ts is None

    def at(self, dotted: str) -> Any:
        """Value at a dotted argument path, or None. Never raises, never defaults."""
        node: Any = self.args
        for part in dotted.split("."):
            if not isinstance(node, Mapping) or part not in node:
                return None
            node = node[part]
        return node

    def action_args(self) -> Mapping[str, Any]:
        """The arguments minus any file bodies being written.

        `write_file(path=…, content=…)` is an action on `path`; `content` is the
        payload that action produces, and a rule matching text inside it is matching
        prose, not behaviour. Ask for a body explicitly with `args.content`.
        """
        if not self.args:
            return {}
        return {
            key: value for key, value in self.args.items()
            if str(key).lower() not in BODY_KEYS
        }

    def text(self, field: str) -> str:
        """The text a rule matches against for `field`.

        An unknown field yields an empty string rather than raising: the rule
        loader rejects unknown fields at load time, so by the time a rule is
        evaluated the field is known to be valid.
        """
        if field == "tool":
            return self.tool or ""
        if field == "agent":
            return self.agent or ""
        if field == "args":
            return flatten(self.action_args())
        if field == "call":
            return " ".join(
                part for part in (self.tool or "", flatten(self.action_args())) if part
            )
        if field.startswith("args."):
            return flatten(self.at(field[len("args."):]))
        return ""


@dataclass(frozen=True)
class Unreviewable:
    """A log line that could not be turned into a call, kept with its reason."""

    index: int
    raw: str
    reason: str
