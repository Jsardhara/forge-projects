"""Read an iCalendar (.ics) feed without guessing at anything it does not say.

The parser is deliberately small and deliberately pedantic. It never invents a clock:
a `VALUE=DATE` start stays a date, a floating `DTSTART` stays floating, and both are
reported as such so the measurer can decide what may and may not be concluded.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Optional, Tuple

DATE = "date"
UTC = "utc"
ZONED = "zoned"
FLOATING = "floating"
MALFORMED = "malformed"

_DATE_RE = re.compile(r"^(\d{4})(\d{2})(\d{2})$")
_DATETIME_RE = re.compile(r"^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})(Z?)$")

# Blocks nested inside a VEVENT whose properties must not be read as the event's own.
_SUBBLOCKS = ("VALARM", "VTODO")


@dataclass(frozen=True)
class DateSpec:
    """What the feed said about *when*, exactly as said."""

    kind: str
    text: str
    tzid: Optional[str] = None

    def is_clocked(self) -> bool:
        """True only for kinds that carry a wall clock (a zone still has to resolve)."""
        return self.kind in (UTC, ZONED)

    def date_value(self) -> Optional[date]:
        match = _DATE_RE.match(self.text) or _DATETIME_RE.match(self.text)
        if not match:
            return None
        year, month, day = (int(match.group(i)) for i in (1, 2, 3))
        try:
            return date(year, month, day)
        except ValueError:
            return None

    def instant(self) -> Optional[datetime]:
        """A tz-aware instant for UTC values only; zone resolution happens in measure."""
        if self.kind != UTC:
            return None
        return _datetime_from(self.text)


@dataclass(frozen=True)
class RawEvent:
    uid: str
    summary: str
    description: str
    start: DateSpec
    dtstamp: Optional[datetime]
    line_number: int


@dataclass(frozen=True)
class Calendar:
    events: Tuple[RawEvent, ...]
    warnings: Tuple[str, ...]
    newest_dtstamp: Optional[datetime]


def unfold(text: str) -> str:
    """Join RFC 5545 folded lines and normalise every line ending to LF.

    A fold is CRLF followed by exactly one space or tab; the marker character is
    consumed, so a value folded after a space keeps its own leading whitespace.
    """
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n[ \t]", "", normalised)


def parse_text_value(value: str) -> str:
    """Undo the TEXT escapes iCalendar applies inside SUMMARY/DESCRIPTION."""
    out = []
    index = 0
    length = len(value)
    while index < length:
        char = value[index]
        if char == "\\" and index + 1 < length:
            following = value[index + 1]
            if following in ("n", "N"):
                out.append("\n")
            elif following in ("\\", ",", ";"):
                out.append(following)
            else:
                out.append(following)
            index += 2
            continue
        out.append(char)
        index += 1
    return "".join(out)


def _datetime_from(text: str) -> Optional[datetime]:
    match = _DATETIME_RE.match(text)
    if not match:
        return None
    parts = [int(match.group(i)) for i in (1, 2, 3, 4, 5, 6)]
    try:
        stamp = datetime(*parts, tzinfo=timezone.utc)
    except ValueError:
        return None
    return stamp if match.group(7) == "Z" else stamp.replace(tzinfo=None)


def parse_dtstamp(value: str) -> Optional[datetime]:
    """A DTSTAMP only measures feed age if it states its zone; a floating one is None."""
    value = (value or "").strip()
    if not value or not value.endswith("Z"):
        return None
    stamp = _datetime_from(value)
    return stamp if stamp is not None and stamp.tzinfo is not None else None


def parse_date_spec(value: str, tzid: Optional[str]) -> DateSpec:
    value = (value or "").strip()
    if _DATE_RE.match(value):
        spec = DateSpec(DATE, value, None)
        return spec if spec.date_value() is not None else DateSpec(MALFORMED, value, tzid)
    if _DATETIME_RE.match(value):
        stamp = _datetime_from(value)
        if stamp is None:
            return DateSpec(MALFORMED, value, tzid)
        if value.endswith("Z"):
            return DateSpec(UTC, value, None)
        if tzid:
            return DateSpec(ZONED, value, tzid)
        return DateSpec(FLOATING, value, None)
    return DateSpec(MALFORMED, value, tzid)


def _split_property(line: str) -> Tuple[str, dict, str]:
    name_part, _, value = line.partition(":")
    pieces = name_part.split(";")
    name = pieces[0].strip().upper()
    params = {}
    for piece in pieces[1:]:
        key, _, raw = piece.partition("=")
        # Canvas writes DTSTART;VALUE=DATE;VALUE=DATE:... -- a repeated parameter.
        params.setdefault(key.strip().upper(), raw.strip())
    return name, params, value


def _drain_event(
    lines, start_index: int, warnings: list
) -> Tuple[Optional[RawEvent], int]:
    """Consume one VEVENT body; return the event (if any) and the next index."""
    fields = {}
    sub_depth = 0
    index = start_index
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line:
            continue
        upper = line.upper()
        if upper.startswith("BEGIN:"):
            if upper[6:] in _SUBBLOCKS:
                sub_depth += 1
            continue
        if upper.startswith("END:"):
            block = upper[4:]
            if block == "VEVENT":
                break
            if block in _SUBBLOCKS and sub_depth:
                sub_depth -= 1
            continue
        if sub_depth:
            continue
        name, params, value = _split_property(line)
        if name in ("UID", "SUMMARY", "DESCRIPTION", "DTSTART", "DTSTAMP"):
            fields.setdefault(name, (params, value))

    if not fields:
        warnings.append(f"line {start_index}: VEVENT contained no readable properties")
        return None, index

    uid_params, uid_value = fields.get("UID", ({}, ""))
    uid = uid_value.strip()
    if not uid:
        warnings.append(f"line {start_index}: event has no UID -- it cannot be tracked or overridden")

    start_params, start_value = fields.get("DTSTART", ({}, ""))
    if "DTSTART" not in fields:
        warnings.append(f"line {start_index}: event {uid or '(no uid)'} has no DTSTART")
        start = DateSpec(MALFORMED, "")
    else:
        start = parse_date_spec(start_value, start_params.get("TZID"))
        if start.kind == MALFORMED:
            warnings.append(
                f"line {start_index}: event {uid or '(no uid)'} has an unreadable DTSTART '{start_value}'"
            )

    summary = parse_text_value(fields.get("SUMMARY", ({}, ""))[1]).strip()
    description = parse_text_value(fields.get("DESCRIPTION", ({}, ""))[1])
    dtstamp = parse_dtstamp(fields.get("DTSTAMP", ({}, ""))[1])

    return RawEvent(uid=uid, summary=summary, description=description, start=start,
                    dtstamp=dtstamp, line_number=start_index), index


def parse_calendar(text: str) -> Calendar:
    """Parse an .ics document into events plus the warnings the parse earned."""
    lines = unfold(text or "").split("\n")
    events = []
    warnings = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if line.upper().startswith("BEGIN:VEVENT"):
            event, index = _drain_event(lines, index, warnings)
            if event is not None:
                events.append(event)

    if not events:
        warnings.append("calendar contains no VEVENT -- there is nothing to measure")

    stamps = [e.dtstamp for e in events if e.dtstamp is not None]
    newest = max(stamps) if stamps else None
    if events and newest is None:
        warnings.append("no VEVENT carried a DTSTAMP -- feed age cannot be measured")
    return Calendar(events=tuple(events), warnings=tuple(warnings), newest_dtstamp=newest)
