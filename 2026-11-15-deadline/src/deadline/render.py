"""Plain-text report. Every number printed here was computed, never typed."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from . import measure, model, verdict


def _stamp(value: Optional[datetime]) -> str:
    return value.strftime("%Y-%m-%dT%H:%MZ") if value is not None else "unknown"


def _hours_label(item: measure.Item) -> str:
    if item.hours is None:
        return "    -- "
    return f"{measure.format_hours(item.hours):>5}h"


def _row(item: measure.Item) -> List[str]:
    title = item.summary or "(untitled)"
    lines = [f"{_hours_label(item)}  {item.state:<16} {item.uid or '(no uid)':<28} {title}"]
    if item.state == measure.CLOCK_VERIFIED:
        lines.append(f"           due {_stamp(item.due)}  clock: {item.clock_source}")
    elif item.state == measure.CLOCK_UNVERIFIED:
        dated = item.due_date.isoformat() if item.due_date else "unknown"
        lines.append(f"           dated {dated}  clock unknown -- no hour is invented")
    else:
        lines.append(f"           cannot measure: {item.reason}")
    lines.append(f"           {item.stage}")
    return lines


def _freshness_line(freshness: Optional[measure.FeedFreshness]) -> str:
    if freshness is None or freshness.hours_old is None:
        return "fetch: unknown -- no sync stamp, no readable mtime, no --feed-synced-at"
    return (f"fetch: {_stamp(freshness.fetched_at)} ({freshness.hours_old:.1f}h old) "
            f"via {freshness.source}")


def render(
    path: str,
    calendar: model.Calendar,
    measured: measure.MeasureResult,
    findings,
    summary: verdict.Summary,
    stale: bool,
    now,
    window_hours: float,
    exit_code: int,
    freshness: Optional[measure.FeedFreshness] = None,
) -> str:
    out = [
        f"deadline -- run at {_stamp(now)}  (window {window_hours:.1f}h)",
        f"feed: {path}  {len(calendar.events)} item(s)  "
        f"newest DTSTAMP {_stamp(calendar.newest_dtstamp)}  "
        f"{'STALE' if stale else 'FRESH'}",
        _freshness_line(freshness),
    ]
    if stale:
        out.append(
            "FEED STALE: the fetch is older than the staleness horizon before this "
            "run, so the item set is UNMEASURED -- absence below is not a clean week"
        )
    out.append("")
    out.append("state: CLOCK_VERIFIED = a real clock exists | CLOCK_UNVERIFIED = only a date is "
               "known | CANNOT_MEASURE = the feed cannot support a conclusion")
    out.append("every item is OPEN: the feed carries no completion state")
    out.append("")

    if measured.items:
        out.extend(line for item in measured.items for line in _row(item))
    else:
        out.append("(no items)")

    out.append("")
    if findings:
        out.append(f"findings: {len(findings)}  (FLAG {summary.flags}  WARN {summary.warns}  "
                   f"INFO {summary.infos})")
        out.extend(f"  {f.severity:<4} {f.code}  {f.message}" for f in findings)
    else:
        out.append("findings: none")

    if measured.warnings:
        out.append("")
        out.append(f"parser warnings: {len(measured.warnings)}")
        out.extend(f"  ! {w}" for w in measured.warnings)

    out.append("")
    out.append(
        f"summary: {summary.items} item(s) -- measured {summary.measured}  "
        f"unverified {summary.unverified}  unmeasurable {summary.unmeasurable}  "
        f"inside {window_hours:.0f}h {summary.inside_window}  overdue {summary.overdue}"
    )
    out.append(f"verdict: {summary.severity} - score {summary.score}/100 - exit {exit_code}")
    return "\n".join(out) + "\n"
