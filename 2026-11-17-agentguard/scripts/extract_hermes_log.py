#!/usr/bin/env python3
"""Extract real tool calls from a Hermes agent state.db into agentguard JSONL.

Read-only and stdlib-only. This is the bridge between a live agent runtime and
agentguard: the runtime already records every tool call (name, arguments, timestamp)
in `messages.tool_calls`, so there is no instrumentation step — only a reader.

    python3 scripts/extract_hermes_log.py --db ~/.hermes/profiles/forge/state.db \
        --agent forge --out /tmp/forge-calls.jsonl

Nothing is inferred: a tool call whose arguments do not parse is emitted with the raw
argument string so the audit can report it rather than lose it.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone


def extract(db_path: str, agent: str | None, limit: int | None):
    uri = f"file:{db_path}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    query = (
        "SELECT session_id, timestamp, tool_calls FROM messages "
        "WHERE tool_calls IS NOT NULL AND tool_calls != '' ORDER BY id"
    )
    emitted = 0
    bad = 0
    tools: dict[str, int] = {}
    sessions: set[str] = set()

    for session_id, timestamp, blob in connection.execute(query):
        try:
            calls = json.loads(blob)
        except json.JSONDecodeError:
            bad += 1
            continue
        if not isinstance(calls, list):
            bad += 1
            continue
        for call in calls:
            if not isinstance(call, dict):
                bad += 1
                continue
            function = call.get("function") or {}
            name = function.get("name") or call.get("name")
            if not name:
                bad += 1
                continue
            raw_args = function.get("arguments", call.get("arguments"))
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except json.JSONDecodeError:
                args = {"_raw": raw_args}
            if not isinstance(args, dict):
                args = {"_value": args}

            ts = None
            if isinstance(timestamp, (int, float)):
                ts = datetime.fromtimestamp(float(timestamp), tz=timezone.utc)
            record = {
                "ts": ts.strftime("%Y-%m-%dT%H:%M:%S.%fZ") if ts else None,
                "agent": agent,
                "tool": name,
                "args": args,
            }
            yield record
            emitted += 1
            tools[name] = tools.get(name, 0) + 1
            sessions.add(session_id)
            if limit and emitted >= limit:
                break
        if limit and emitted >= limit:
            break

    print(
        f"{db_path}: emitted {emitted} calls across {len(sessions)} sessions, "
        f"{bad} unparsable row(s); {len(tools)} distinct tools",
        file=sys.stderr,
    )
    for name, count in sorted(tools.items(), key=lambda kv: -kv[1]):
        print(f"  {name}: {count}", file=sys.stderr)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--agent", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args(argv)

    handle = open(args.out, "w", encoding="utf-8") if args.out else sys.stdout
    try:
        for record in extract(args.db, args.agent, args.limit):
            handle.write(json.dumps(record, default=str) + "\n")
    except sqlite3.Error as exc:
        print(f"cannot read {args.db}: {exc}", file=sys.stderr)
        return 2
    finally:
        if args.out:
            handle.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
