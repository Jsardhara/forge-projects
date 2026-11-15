"""Turn events into three states -- never two.

`CLOCK_VERIFIED`  a real clock exists (a due line, a zoned/UTC start, or an override).
`CLOCK_UNVERIFIED` only a date is known; the date is printed and no hour is invented.
`CANNOT_MEASURE`  the item cannot support a conclusion (floating time, unknown zone).

Every item is `OPEN`: the feed carries no completion state and no Canvas API token
exists on this host, so guessing at "done" would be a fabrication.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, Iterable, Optional, Tuple

from . import clocks, model

CLOCK_VERIFIED = "CLOCK_VERIFIED"
CLOCK_UNVERIFIED = "CLOCK_UNVERIFIED"
CANNOT_MEASURE = "CANNOT_MEASURE"

OPEN = "OPEN"

DEFAULT_TOLERANCE_MINUTES = 60.0


@dataclass(frozen=True)
class Item:
    uid: str
    summary: str
    state: str
    stage: str
    due: Optional[datetime]
    due_date: Optional[date]
    hours: Optional[float]
    clock_source: Optional[str]
    reason: Optional[str]

    def sort_key(self):
        if self.due is not None:
            return (0, self.due, self.uid)
        if self.due_date is not None:
            return (1, datetime(self.due_date.year, self.due_date.month, self.due_date.day,
                                tzinfo=timezone.utc), self.uid)
        return (2, datetime.max.replace(tzinfo=timezone.utc), self.uid)


@dataclass(frozen=True)
class MeasureResult:
    items: Tuple[Item, ...]
    warnings: Tuple[str, ...]
    mismatches: Tuple[str, ...]
    now: datetime


def _resolve_start(start: model.DateSpec, due_zone: str) -> Tuple[Optional[datetime], Optional[date], Optional[str]]:
    """(instant, date, reason-it-could-not-be-measured) for a feed DTSTART."""
    if start.kind == model.UTC:
        return start.instant(), start.date_value(), None
    if start.kind == model.ZONED:
        try:
            zone = clocks.resolve_zone(start.tzid)
        except clocks.ClockError as exc:
            return None, None, f"DTSTART names a zone this host cannot resolve ({exc})"
        naive = datetime.strptime(start.text, "%Y%m%dT%H%M%S")
        return naive.replace(tzinfo=zone).astimezone(timezone.utc), start.date_value(), None
    if start.kind == model.DATE:
        return None, start.date_value(), None
    if start.kind == model.FLOATING:
        return None, None, (
            "DTSTART is a floating local time with no zone; refusing to guess which zone "
            "turns it into an instant"
        )
    return None, None, "DTSTART is unreadable"


def _hours_until(due: datetime, now: datetime) -> float:
    return (due - now).total_seconds() / 3600.0


def measure(
    calendar: model.Calendar,
    overrides: Optional[Dict[str, clocks.Clock]] = None,
    now: Optional[datetime] = None,
    due_zone: str = "America/New_York",
    tolerance_minutes: float = DEFAULT_TOLERANCE_MINUTES,
) -> MeasureResult:
    """Resolve every event against `now`. `now` must be timezone-aware."""
    if now is None:
        raise ValueError("measure() requires an explicit timezone-aware now")
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware; a naive timestamp has no instant")
    overrides = overrides or {}
    warnings = list(calendar.warnings)
    mismatches = []
    items = []

    for event in calendar.events:
        start_due, start_date, start_reason = _resolve_start(event.start, due_zone)
        override = overrides.get(event.uid) if event.uid else None
        due = None
        due_date = start_date
        source = None
        reason = None

        if override is not None:
            due, source = override.due, f"clocks: {override.source}"
        else:
            scan = clocks.find_due(event.description, due_zone)
            warnings.extend(scan.warnings)
            if scan.statement is not None and scan.statement.has_time:
                due, source = scan.statement.due, "feed description"
            elif scan.statement is not None:
                due_date, source = scan.statement.date, None
            elif event.start.kind in (model.UTC, model.ZONED):
                due, source = start_due, "feed DTSTART"

        if due is not None and start_due is not None:
            delta = abs((due - start_due).total_seconds()) / 60.0
            if delta > tolerance_minutes:
                mismatches.append(
                    f"{event.uid}: clock source '{source.split(': ', 1)[-1]}' says "
                    f"{due.strftime('%Y-%m-%dT%H:%MZ')} but the feed DTSTART is "
                    f"{start_due.strftime('%Y-%m-%dT%H:%MZ')} ({delta:.0f}m apart)"
                )

        if due is not None:
            state, hours = CLOCK_VERIFIED, _hours_until(due, now)
        elif start_reason is not None and due_date is None:
            state, hours, reason = CANNOT_MEASURE, None, start_reason
        elif due_date is not None:
            state, hours = CLOCK_UNVERIFIED, None
        else:
            state, hours, reason = CANNOT_MEASURE, None, "no due date could be derived"

        items.append(Item(uid=event.uid, summary=event.summary, state=state, stage=OPEN,
                          due=due, due_date=due_date, hours=hours,
                          clock_source=source, reason=reason))

    ordered = tuple(sorted(items, key=Item.sort_key))
    return MeasureResult(items=ordered, warnings=tuple(warnings), mismatches=tuple(mismatches),
                         now=now)


DEFAULT_STALE_HOURS = 24.0


def stale_feed(calendar: model.Calendar, now: datetime, stale_hours: float = DEFAULT_STALE_HOURS) -> bool:
    """A feed whose newest DTSTAMP is older than the horizon cannot measure its item set.

    The horizon is hours, not a date comparison. Canvas stamps DTSTAMP with each item's
    last-modified time, not with the sync time: the live feed was re-synced at 05:48Z
    today while its newest DTSTAMP read 21:27Z yesterday, so a "older than the run date"
    test would call a nine-hour-old feed stale and cry wolf every morning.
    """
    if calendar.newest_dtstamp is None:
        return True
    return (now - calendar.newest_dtstamp).total_seconds() / 3600.0 > stale_hours


def format_hours(hours: Optional[float]) -> str:
    """One decimal place, rounded half away from zero.

    `f"{22.65:.1f}"` prints 22.6 because 22.65 is stored a hair below 22.65; a reader
    checking 22h39m against "22.6h" would call that wrong.

    """
    if hours is None:
        return "--"
    exact = Decimal(str(round(hours, 4)))
    return str(exact.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def measurable_count(items: Iterable[Item]) -> int:
    return sum(1 for item in items if item.state == CLOCK_VERIFIED)
