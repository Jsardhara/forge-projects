"""JSONL ingestion.

Accepts the shapes agent frameworks actually emit — `ts|timestamp|time`,
`agent|agent_id|actor`, `tool|tool_name|name`, `args|arguments|input|params`,
arguments as an object / a JSON string / a bare shell string, and the OpenAI-style
`tool_calls[].function` wrapper. Anything it cannot turn into a call is returned in
`unreviewable` with a reason and its line number, never dropped.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from .model import ToolCall, Unreviewable

TS_KEYS = ("ts", "timestamp", "time", "datetime", "created_at")
AGENT_KEYS = ("agent", "agent_id", "actor", "agent_name")
TOOL_KEYS = ("tool", "tool_name", "name")
ARGS_KEYS = ("args", "arguments", "input", "params", "parameters")


@dataclass(frozen=True)
class LoadResult:
    calls: tuple[ToolCall, ...]
    unreviewable: tuple[Unreviewable, ...]
    total_lines: int
    tz_assumed: int = 0


def _first_present(obj: Mapping[str, Any], keys: Iterable[str]) -> Any:
    for key in keys:
        if key in obj and obj[key] not in (None, ""):
            return obj[key]
    return None


def _parse_ts(value: Any) -> tuple[datetime | None, bool]:
    """Return (timestamp, timezone_was_assumed).

    A naive string is read as UTC *and counted*, so the assumption shows up in the
    report instead of silently shifting every time in the log.
    """
    if value is None:
        return None, False
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc), False
        except (OverflowError, OSError, ValueError):
            return None, False
    if not isinstance(value, str):
        return None, False
    raw = value.strip()
    if not raw:
        return None, False
    candidate = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return None, False
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc), True
    return parsed.astimezone(timezone.utc), False


def _coerce_args(value: Any) -> Mapping[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                return {"_raw": text}
            if isinstance(parsed, Mapping):
                return dict(parsed)
        return {"_raw": text}
    if isinstance(value, (list, tuple)):
        return {"_list": [v for v in value]}
    return {"_scalar": value}


def _unwrap_tool_calls(obj: Mapping[str, Any]) -> Mapping[str, Any]:
    """Flatten `{"tool_calls": [{"function": {...}}]}` into a plain record."""
    calls = obj.get("tool_calls")
    if not isinstance(calls, list) or not calls:
        return obj
    first = calls[0]
    if not isinstance(first, Mapping):
        return obj
    fn = first.get("function", first)
    if not isinstance(fn, Mapping):
        return obj
    merged = dict(obj)
    merged["tool_name"] = fn.get("name")
    if "arguments" in fn:
        merged["arguments"] = fn.get("arguments")
    return merged


def parse_lines(lines: Iterable[str]) -> LoadResult:
    calls: list[ToolCall] = []
    bad: list[Unreviewable] = []
    total = 0
    tz_assumed = 0

    for index, raw in enumerate(lines, start=1):
        text = raw.strip()
        if not text:
            continue
        total += 1

        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            bad.append(Unreviewable(index, text, f"invalid JSON: {exc.msg}"))
            continue

        if not isinstance(obj, Mapping):
            bad.append(
                Unreviewable(index, text, f"line is a JSON {type(obj).__name__}, not an object")
            )
            continue

        obj = _unwrap_tool_calls(obj)
        tool = _first_present(obj, TOOL_KEYS)
        if not isinstance(tool, str) or not tool.strip():
            bad.append(
                Unreviewable(index, text, "no tool name: cannot attribute this action to a tool")
            )
            continue

        ts, assumed = _parse_ts(_first_present(obj, TS_KEYS))
        tz_assumed += 1 if assumed else 0
        agent = _first_present(obj, AGENT_KEYS)

        calls.append(
            ToolCall(
                index=index,
                ts=ts,
                agent=agent.strip() if isinstance(agent, str) else None,
                tool=tool.strip(),
                args=_coerce_args(_first_present(obj, ARGS_KEYS)),
                raw=text,
            )
        )

    return LoadResult(
        calls=tuple(calls),
        unreviewable=tuple(bad),
        total_lines=total,
        tz_assumed=tz_assumed,
    )


def load_jsonl(path: str) -> LoadResult:
    """Read a log from disk. Undecodable bytes become unreviewable lines."""
    with open(path, "rb") as handle:
        lines = [chunk.decode("utf-8", errors="replace") for chunk in handle]
    return parse_lines(lines)
