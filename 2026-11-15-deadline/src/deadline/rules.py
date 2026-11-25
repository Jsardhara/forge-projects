"""Named findings. Severity is per-finding and never summed into a harsher one."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

from . import measure, model

INFO = "INFO"
WARN = "WARN"
FLAG = "FLAG"

# An item this far past due is history. It stays in the table (state unknown, OPEN) but
# stops being a finding, because a report that cries over September teaches its reader
# to skim the October lines too.
DEFAULT_OVERDUE_HOURS = 168.0

# Explicit rank table: comparing the severity strings would sort "PASS"/"FLAG"-style
# labels lexicographically and pick the safe one. Numbers cannot do that.
SEVERITY_RANK = {INFO: 0, WARN: 1, FLAG: 2}


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    message: str
    uid: Optional[str] = None


def _clock(item: measure.Item) -> str:
    if item.due is not None:
        return item.due.strftime("%Y-%m-%dT%H:%MZ")
    return "unknown clock"


def evaluate(
    measured: measure.MeasureResult,
    calendar: model.Calendar,
    window_hours: float = 48.0,
    clock_uids: Iterable[str] = (),
    stale: bool = False,
    overdue_hours: float = DEFAULT_OVERDUE_HOURS,
    freshness: Optional[measure.FeedFreshness] = None,
) -> Tuple[Finding, ...]:
    findings = []

    if stale:
        newest = calendar.newest_dtstamp
        stamp = newest.strftime("%Y-%m-%dT%H:%MZ") if newest else "never"
        if freshness is not None and freshness.hours_old is not None and freshness.fetched_at is not None:
            fetched = freshness.fetched_at.strftime("%Y-%m-%dT%H:%MZ")
            age = (f"the last fetch is {freshness.hours_old:.1f}h old ({fetched} "
                   f"via {freshness.source})")
        else:
            age = ("no fetch time could be established from the sync stamp, the file "
                   "mtime or --feed-synced-at")
        findings.append(Finding(
            "DL-004", FLAG,
            f"feed is STALE: {age} -- older than the staleness horizon before the run "
            f"time, so the item set is unmeasured and 'nothing due' must not be read as a "
            f"clean week (newest item DTSTAMP {stamp} is not the sync time)",
        ))

    day_window = math.ceil(window_hours / 24.0)
    unverified_far = 0

    for item in measured.items:
        label = item.summary or item.uid or "(untitled)"
        if item.state == measure.CLOCK_VERIFIED and item.hours is not None:
            if item.hours < 0 and abs(item.hours) > overdue_hours:
                # A deadline three weeks gone is history, not a task. Reporting it as a
                # finding is how a daily report teaches its reader to skim.
                continue
            if item.hours < 0:
                findings.append(Finding(
                    "DL-002", FLAG,
                    f"{item.uid} '{label}': due {measure.format_hours(abs(item.hours))}h ago at "
                    f"{_clock(item)} has passed -- OPEN, submission state unknown "
                    f"(the feed carries no completion state)",
                    uid=item.uid or None,
                ))
            elif item.hours <= window_hours:
                findings.append(Finding(
                    "DL-001", FLAG,
                    f"{item.uid} '{label}' is due in {measure.format_hours(item.hours)}h at "
                    f"{_clock(item)} (clock: {item.clock_source}) -- OPEN",
                    uid=item.uid or None,
                ))
        elif item.state == measure.CLOCK_UNVERIFIED and item.due_date is not None:
            days = (item.due_date - measured.now.date()).days
            if days < -1:
                continue  # a date-only deadline from last month is history
            if days <= day_window:
                when = ("passed 1d ago" if days == -1 else
                        f"is dated {item.due_date.isoformat()} (today)" if days == 0 else
                        f"is dated {item.due_date.isoformat()} (in {days}d)")
                findings.append(Finding(
                    "DL-003", FLAG,
                    f"{item.uid} '{label}' {when} with an UNVERIFIED clock -- it may already be "
                    f"due; the hour is not invented here",
                    uid=item.uid or None,
                ))
            else:
                unverified_far += 1
        elif item.state == measure.CANNOT_MEASURE:
            findings.append(Finding(
                "DL-008", FLAG,
                f"{item.uid} '{label}' CANNOT be measured: {item.reason}",
                uid=item.uid or None,
            ))

    if unverified_far:
        findings.append(Finding(
            "DL-009", INFO,
            f"{unverified_far} item(s) beyond the {day_window}d horizon carry an unverified clock; "
            f"any plan built on them is a date, not a time",
        ))

    for mismatch in measured.mismatches:
        findings.append(Finding("DL-005", WARN, f"clock disagreement: {mismatch}"))

    feed_uids = {event.uid for event in calendar.events if event.uid}
    for uid in sorted(set(clock_uids) - feed_uids):
        findings.append(Finding(
            "DL-006", WARN,
            f"clock override for '{uid}' matches no event in this feed -- stale or misspelled, "
            f"and it will silently verify nothing",
        ))

    for uid, count in sorted(Counter(e.uid for e in calendar.events if e.uid).items()):
        if count > 1:
            findings.append(Finding(
                "DL-007", FLAG,
                f"uid '{uid}' appears {count} times in the feed -- the same deadline would be "
                f"counted and flagged twice",
            ))

    return tuple(sorted(
        findings,
        key=lambda f: (-SEVERITY_RANK[f.severity], f.code, f.uid or ""),
    ))
