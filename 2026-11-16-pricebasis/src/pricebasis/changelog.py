"""An append-only changelog, so a price cut is a dated event rather than a vibe."""

from __future__ import annotations

import json
import os

from .diff import CHANGED, RENAMED, UNCHANGED

#: Event identity. Two events with the same values on the same date are one event.
FIELDS = (
    "date", "sheet", "kind", "model", "old_model", "vendor", "serving", "tier",
    "token_class", "old_usd_per_1m", "new_usd_per_1m", "pct", "note",
)


class ChangelogError(Exception):
    """The changelog on disk is not the shape this tool writes."""


def _identity(event):
    return tuple(event.get(field) for field in FIELDS)


def read_changelog(path) -> list:
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError as exc:
        raise ChangelogError(f"could not read changelog {path}: {exc}") from None
    events = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ChangelogError(f"{path} line {number} is not JSON: {exc}") from None
        if not isinstance(event, dict):
            raise ChangelogError(f"{path} line {number} is not a JSON object")
        events.append(event)
    return events


def _events_for(result, date):
    for row in result.rows:
        if row.kind == UNCHANGED:
            continue
        base = {
            "date": date,
            "sheet": result.sheet,
            "kind": row.kind,
            "model": row.model,
            "old_model": row.old_model,
            "vendor": row.vendor,
            "serving": row.serving,
            "tier": row.tier,
            "note": row.note,
        }
        if row.kind in (CHANGED, RENAMED) and row.classes:
            for change in row.classes:
                yield dict(base, token_class=change.token_class,
                           old_usd_per_1m=change.old_usd,
                           new_usd_per_1m=change.new_usd,
                           pct=change.pct)
            continue
        yield dict(base, token_class=None, old_usd_per_1m=None,
                   new_usd_per_1m=None, pct=None)


def append_changelog(path, date, result) -> int:
    """Append any event not already present. Returns how many were written."""
    existing = {_identity(event) for event in read_changelog(path)}
    fresh = []
    for event in _events_for(result, date):
        identity = _identity(event)
        if identity in existing:
            continue
        existing.add(identity)
        fresh.append(event)
    if not fresh:
        return 0
    separator = ""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as handle:
            handle.seek(-1, os.SEEK_END)
            if handle.read(1) != b"\n":
                separator = "\n"
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(separator)
        for event in fresh:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
    return len(fresh)
