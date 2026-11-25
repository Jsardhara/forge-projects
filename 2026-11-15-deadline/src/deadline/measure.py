"""Turn events into three states -- never two.

`CLOCK_VERIFIED`  a real clock exists (a due line, a zoned/UTC start, or an override).
`CLOCK_UNVERIFIED` only a date is known; the date is printed and no hour is invented.
`CANNOT_MEASURE`  the item cannot support a conclusion (floating time, unknown zone).

Every item is `OPEN`: the feed carries no completion state and no Canvas API token
exists on this host, so guessing at "done" would be a fabrication.
"""

from __future__ import annotations

import json
import os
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

SYNC_STAMP_NAME = "canvas-feed-sync.json"

FETCH_SYNC = "sync stamp"
FETCH_MTIME = "file mtime"
FETCH_DTSTAMP = "DTSTAMP (heuristic)"
FETCH_NONE = "unknown"


@dataclass(frozen=True)
class FeedFreshness:
    """How old the FETCH is -- and, only secondarily, how old the item metadata is.

    `stale` is the gate. `fetched_at`/`source` say which fetch signal answered, so a
    reader can tell "synced 40 minutes ago" from "we could not tell at all".
    """

    stale: bool
    fetched_at: Optional[datetime]
    source: str
    hours_old: Optional[float]
    warnings: Tuple[str, ...] = ()


def parse_synced_at(text: str) -> Optional[datetime]:
    """An ISO-8601 fetch stamp as an aware UTC instant, or None if it is unusable.

    `canvas_feed.py` writes `synced_at` from `datetime.now(timezone.utc).isoformat()`,
    so the value always carries an offset. A naive value is read as UTC rather than
    refused: it is a freshness hint about our own file, not a due date a human acts on.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def read_sync_stamp(feed_path: str) -> Tuple[Optional[datetime], Tuple[str, ...]]:
    """(fetch instant, warnings) from the sync stamp that sits beside the .ics file."""
    stamp_path = os.path.join(os.path.dirname(os.path.abspath(feed_path)), SYNC_STAMP_NAME)
    if not os.path.exists(stamp_path):
        return None, ()
    try:
        with open(stamp_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, ValueError) as exc:
        return None, (f"{SYNC_STAMP_NAME} is unreadable ({exc.__class__.__name__}); "
                      f"falling back to the feed file's mtime",)
    if not isinstance(payload, dict):
        return None, (f"{SYNC_STAMP_NAME} is not a JSON object; "
                      f"falling back to the feed file's mtime",)
    fetched = parse_synced_at(payload.get("synced_at", ""))
    if fetched is None:
        return None, (f"{SYNC_STAMP_NAME} carries no readable 'synced_at'; "
                      f"falling back to the feed file's mtime",)
    return fetched, ()


def read_mtime(feed_path: str) -> Optional[datetime]:
    """The .ics file's mtime as an aware UTC instant, or None if it cannot be stat'd."""
    try:
        return datetime.fromtimestamp(os.stat(feed_path).st_mtime, tz=timezone.utc)
    except OSError:
        return None


def feed_freshness(
    calendar: model.Calendar,
    now: datetime,
    stale_hours: float = DEFAULT_STALE_HOURS,
    synced_at: Optional[datetime] = None,
    source: Optional[str] = None,
    feed_path: Optional[str] = None,
) -> FeedFreshness:
    """Age the FETCH, never the item metadata.

    Canvas stamps each VEVENT's DTSTAMP with that item's last-modified time, not with
    the sync time, so a quiet week (Thanksgiving break 2026) yields a feed re-fetched an
    hour ago whose newest DTSTAMP is days old. Reading STALE off DTSTAMP then marked
    every fresh feed unmeasured. Order of evidence: an explicit `synced_at`, then the
    sync stamp beside the feed, then the feed file's mtime. DTSTAMP is only a
    consistency warning -- it can never make a fresh fetch stale.
    """
    warnings: list = []
    fetched: Optional[datetime] = None
    how = FETCH_NONE

    if synced_at is not None:
        fetched, how = synced_at, source or FETCH_SYNC
    elif feed_path is not None:
        fetched, stamp_warnings = read_sync_stamp(feed_path)
        warnings.extend(stamp_warnings)
        if fetched is not None:
            how = FETCH_SYNC
        else:
            fetched = read_mtime(feed_path)
            if fetched is not None:
                how = FETCH_MTIME

    if fetched is None:
        return FeedFreshness(
            stale=True,
            fetched_at=None,
            source=FETCH_NONE,
            hours_old=None,
            warnings=tuple(warnings) + (
                "feed freshness cannot be established: no sync stamp, no readable mtime "
                "and no --feed-synced-at -- refusing to call an unaged feed fresh",
            ),
        )

    hours_old = (now - fetched).total_seconds() / 3600.0
    stale = hours_old > stale_hours

    newest = calendar.newest_dtstamp
    if not stale and newest is not None:
        dtstamp_hours = (now - newest).total_seconds() / 3600.0
        if dtstamp_hours > stale_hours:
            warnings.append(
                f"newest DTSTAMP {newest.strftime('%Y-%m-%dT%H:%MZ')} is {dtstamp_hours:.1f}h old "
                f"while the fetch is {hours_old:.1f}h old -- Canvas stamps DTSTAMP per item, "
                f"not per sync, so freshness follows the fetch and the feed is NOT stale"
            )

    return FeedFreshness(stale=stale, fetched_at=fetched, source=how,
                         hours_old=hours_old, warnings=tuple(warnings))


def stale_feed(
    calendar: model.Calendar,
    now: datetime,
    stale_hours: float = DEFAULT_STALE_HOURS,
    synced_at: Optional[datetime] = None,
    feed_path: Optional[str] = None,
) -> bool:
    """Boolean form of `feed_freshness` -- kept for callers that only need the gate.

    With no fetch evidence at all this falls back to the newest DTSTAMP, which is the
    heuristic that produced the false STALE reports; the CLI always supplies a path or
    an override, so production never relies on it.
    """
    if synced_at is None and feed_path is None:
        if calendar.newest_dtstamp is None:
            return True
        return (now - calendar.newest_dtstamp).total_seconds() / 3600.0 > stale_hours
    return feed_freshness(calendar, now, stale_hours, synced_at=synced_at,
                          feed_path=feed_path).stale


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
