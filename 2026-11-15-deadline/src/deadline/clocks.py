"""Where a clock may legitimately come from: the item's own text, or an operator file.

Two sources only, both local, both auditable:

* a `Due MM/DD/YYYY H:MM AM|PM` (or `Due on ... at ...`) line inside DESCRIPTION --
  Canvas writes the real due time there while the DTSTART stays date-only;
* a `--clocks` TSV whose third column NAMES the source, so a reader can go and check it.

A timestamp without a UTC offset is refused rather than assumed. Assuming is how an
8-hour error gets published as fact.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Dict, Optional, Tuple
from zoneinfo import ZoneInfo


class ClockError(ValueError):
    """A clock input that cannot be used without guessing."""


@dataclass(frozen=True)
class DueStatement:
    matched: str
    date: date
    due: Optional[datetime]  # None when the text gave a date but no time

    @property
    def has_time(self) -> bool:
        return self.due is not None


@dataclass(frozen=True)
class DueScan:
    statement: Optional[DueStatement]
    warnings: Tuple[str, ...]


@dataclass(frozen=True)
class Clock:
    due: datetime
    source: str


_DUE_RE = re.compile(
    # `\s*` (not `\s+`) after "due"/"on" because an iCalendar fold at a word boundary
    # eats the space: the live feed carries "Due on" + "12/04/2026".
    r"\bdue(?:\s+on)?\s*"
    r"(\d{1,2})/(\d{1,2})/(\d{4})"
    r"(?:\s*,?\s*(?:at\s+)?(\d{1,2}):(\d{2})\s*([AaPp])\.?\s*[Mm]\.?)?",
    re.IGNORECASE,
)


def resolve_zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except Exception as exc:  # zoneinfo raises several types; all mean "unknown to this host"
        raise ClockError(f"unknown time zone '{name}': {exc}") from exc


def _to_24h(hour: int, meridiem: str) -> int:
    if not 1 <= hour <= 12:
        raise ClockError(f"hour {hour} is not a 12-hour clock hour")
    hour %= 12
    return hour + 12 if meridiem.upper() == "P" else hour


def find_due(description: str, zone_name: str = "America/New_York") -> DueScan:
    """Find the due statement in an item's own description, or say there is none."""
    zone = resolve_zone(zone_name)
    text = description or ""
    statements = []
    warnings = []
    for match in _DUE_RE.finditer(text):
        month, day, year = (int(match.group(i)) for i in (1, 2, 3))
        try:
            found_date = date(year, month, day)
        except ValueError:
            warnings.append(f"description states an impossible date {match.group(0)!r} -- ignored")
            continue
        due = None
        if match.group(4) is not None:
            try:
                hour = _to_24h(int(match.group(4)), match.group(6))
            except ClockError as exc:
                warnings.append(f"description states an unreadable time {match.group(0)!r}: {exc}")
                continue
            due = datetime(found_date.year, found_date.month, found_date.day,
                           hour, int(match.group(5)), tzinfo=zone).astimezone(timezone.utc)
        statements.append(DueStatement(matched=match.group(0), date=found_date, due=due))

    if not statements:
        return DueScan(None, tuple(warnings))

    distinct = {(s.date, s.due) for s in statements}
    if len(distinct) > 1:
        warnings.append(
            "description states conflicting due clocks "
            + ", ".join(sorted(s.matched for s in statements))
            + " -- the first is used"
        )
    return DueScan(statements[0], tuple(warnings))


def _parse_instant(text: str, path: str, line_number: int) -> datetime:
    raw = text.strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ClockError(f"{path}: line {line_number}: '{raw}' is not an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ClockError(
            f"{path}: line {line_number}: '{raw}' has no UTC offset -- refusing to assume a zone"
        )
    return parsed.astimezone(timezone.utc)


def load_clocks(path: str) -> Tuple[Dict[str, Clock], Tuple[str, ...]]:
    """Load `uid<TAB>ISO8601Z<TAB>source` rows. Loud on anything ambiguous."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw_lines = handle.readlines()
    except OSError as exc:
        raise ClockError(f"cannot read clocks file '{path}': {exc}") from exc

    clocks: Dict[str, Clock] = {}
    warnings = []
    for index, raw in enumerate(raw_lines, start=1):
        line = raw.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        raw_fields = line.split("\t")
        fields = [part.strip() for part in raw_fields]
        if len(fields) < 3:
            raise ClockError(
                f"{path}: line {index}: expected 3 tab-separated fields "
                f"(uid, ISO-8601 timestamp, source), got {len(fields)}"
            )
        uid, stamp, source = fields[0], fields[1], "\t".join(fields[2:])
        if not uid:
            raise ClockError(f"{path}: line {index}: empty uid")
        if uid != raw_fields[0]:
            warnings.append(
                f"{path}: line {index}: uid '{raw_fields[0]}' carried surrounding "
                f"whitespace and only matched after trimming"
            )
        due = _parse_instant(stamp, path, index)
        if uid in clocks:
            warnings.append(
                f"{path}: line {index}: duplicate uid '{uid}' -- the first clock wins "
                f"({clocks[uid].source})"
            )
            continue
        clocks[uid] = Clock(due=due, source=source)
    return clocks, tuple(warnings)
