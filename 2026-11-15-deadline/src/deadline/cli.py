"""Command line. Local files in, a report and a fail-closed exit code out."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from typing import List, Optional

from . import clocks, measure, model, render, report, rules, verdict

VERSION = "1.0.0"

EXIT_OK = 0
EXIT_HUMAN = 1
EXIT_UNMEASURABLE = 2


class CliError(ValueError):
    """A refusal that must reach the caller as a message, not a traceback."""


def parse_now(text: str) -> datetime:
    raw = (text or "").strip()
    if not raw:
        raise CliError("--now is mandatory and must carry a UTC offset")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CliError(f"--now '{raw}' is not an ISO-8601 timestamp: {exc}") from exc
    if parsed.tzinfo is None:
        raise CliError(
            f"--now '{raw}' has no UTC offset -- refusing to guess a zone (use Z or +HH:MM)"
        )
    return parsed.astimezone(timezone.utc)


def parse_feed_synced_at(text: str) -> datetime:
    """The same offset rule as --now: a fetch instant with no zone has no instant."""
    raw = (text or "").strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CliError(
            f"--feed-synced-at '{raw}' is not an ISO-8601 timestamp: {exc}"
        ) from exc
    if parsed.tzinfo is None:
        raise CliError(
            f"--feed-synced-at '{raw}' has no UTC offset -- refusing to guess a zone "
            f"(use Z or +HH:MM)"
        )
    return parsed.astimezone(timezone.utc)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="deadline",
        description="Hours-to-due from a local iCalendar feed, with the clock state named.",
    )
    parser.add_argument("feed", help="path to a local .ics file")
    parser.add_argument("--now", required=True,
                        help="timezone-aware reference instant, e.g. 2026-11-15T06:20:00Z")
    parser.add_argument("--clocks", default=None,
                        help="optional TSV: uid<TAB>ISO8601Z<TAB>source")
    parser.add_argument("--due-zone", default="America/New_York",
                        help="zone a bare 'Due 11/15/2026 11:59 PM' line is written in")
    parser.add_argument("--window-hours", type=float, default=48.0,
                        help="flag anything due inside this many hours (default 48)")
    parser.add_argument("--stale-hours", type=float, default=measure.DEFAULT_STALE_HOURS,
                        help="a feed whose FETCH is older than this is STALE (default 24)")
    parser.add_argument("--feed-synced-at", default=None,
                        help="ISO8601Z instant the feed was last fetched; overrides the "
                             "sync stamp and the .ics mtime (keeps the tool testable)")
    parser.add_argument("--overdue-hours", type=float, default=rules.DEFAULT_OVERDUE_HOURS,
                        help="how far past due an item still counts as a finding (default 168)")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    return parser


def run(args) -> int:
    now = parse_now(args.now)
    try:
        with open(args.feed, "r", encoding="utf-8") as handle:
            raw = handle.read()
    except OSError as exc:
        raise CliError(f"cannot read feed '{args.feed}': {exc}") from exc

    calendar = model.parse_calendar(raw)
    overrides, clock_warnings = ({}, ())
    if args.clocks:
        overrides, clock_warnings = clocks.load_clocks(args.clocks)

    synced_override = (parse_feed_synced_at(args.feed_synced_at)
                       if args.feed_synced_at else None)
    freshness = measure.feed_freshness(
        calendar, now, args.stale_hours,
        synced_at=synced_override,
        source="--feed-synced-at override" if synced_override is not None else None,
        feed_path=args.feed,
    )

    measured = measure.measure(calendar, overrides, now, due_zone=args.due_zone)
    extra = tuple(clock_warnings) + freshness.warnings
    if extra:
        measured = measure.MeasureResult(
            items=measured.items,
            warnings=measured.warnings + extra,
            mismatches=measured.mismatches,
            now=measured.now,
        )

    stale = freshness.stale
    findings = rules.evaluate(measured, calendar, window_hours=args.window_hours,
                              clock_uids=tuple(overrides), stale=stale,
                              overdue_hours=args.overdue_hours, freshness=freshness)
    summary = verdict.summarise(measured, findings, stale=stale, window_hours=args.window_hours)
    code = verdict.exit_code(summary, stale)

    if args.json:
        payload = report.as_dict(args.feed, calendar, measured, findings, summary,
                                 stale, now, args.window_hours, code, VERSION,
                                 freshness=freshness)
        print(json.dumps(payload, indent=2, sort_keys=False))
    else:
        print(render.render(args.feed, calendar, measured, findings, summary,
                            stale, now, args.window_hours, code, freshness=freshness))
    return code


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (CliError, clocks.ClockError) as exc:
        print(f"deadline: {exc}", file=sys.stderr)
        return EXIT_UNMEASURABLE
