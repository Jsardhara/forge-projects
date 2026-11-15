"""Test fixtures.

Every ICS string here is assembled from the same shapes the real feeds on this host
emit (Canvas writes `DTSTART;VALUE=DATE;VALUE=DATE:` -- a repeated parameter -- and
folds long DESCRIPTION lines with CRLF + one leading space).

`DTSTAMP` on the fixtures used by CLI tests is 2026-11-14T21:27Z: the real Canvas feed's
newest stamp. A fixture stamped 2026-10-11 is the live feed's *old* value and is kept as
STALE_FEED, because a stale feed must be distinguishable from a fresh one at 48h.
"""

VCAL_HEAD = (
    "BEGIN:VCALENDAR\r\n"
    "VERSION:2.0\r\n"
    "PRODID:-//test//EN\r\n"
    "METHOD:PUBLISH\r\n"
)

FRESH = "20261114T212700Z"
STALE = "20261011T212900Z"


def event(uid, summary, dtstart_line, description=None, dtstamp=FRESH):
    lines = ["BEGIN:VEVENT"]
    if dtstamp:
        lines.append("DTSTAMP:" + dtstamp)
    lines.append("UID:" + uid)
    lines.append("SUMMARY:" + summary)
    lines.append(dtstart_line)
    if description is not None:
        lines.append("DESCRIPTION:" + description)
    lines.append("END:VEVENT")
    return "\r\n".join(lines) + "\r\n"


def calendar(*events):
    return VCAL_HEAD + "".join(events) + "END:VCALENDAR\r\n"


# A date-only item whose own description carries the clock: the exact shape of
# `event-assignment-96480` in the live Canvas feed.
DATE_ONLY_WITH_DUE_LINE = calendar(
    event(
        "event-assignment-96480",
        "Project description [INFO-103-903 - FA 26-27]",
        "DTSTART;VALUE=DATE;VALUE=DATE:20261115",
        description="Submit one copy as a group.\\n\\n Due 11/15/2026 11:59 PM\\n\\n---",
    )
)

# The same event as it looked on the live feed this morning: a six-day-old DTSTAMP.
STALE_FEED = calendar(
    event(
        "event-assignment-96480",
        "Project description [INFO-103-903 - FA 26-27]",
        "DTSTART;VALUE=DATE;VALUE=DATE:20261115",
        description="Submit one copy as a group.\\n\\n Due 11/15/2026 11:59 PM\\n\\n---",
        dtstamp=STALE,
    )
)

# Date-only with an empty description: clock genuinely unknown.
DATE_ONLY_BARE = calendar(
    event(
        "event-assignment-96425",
        "Quiz 7 [INFO-103-903 - FA 26-27]",
        "DTSTART;VALUE=DATE;VALUE=DATE:20261115",
        description="",
    )
)

UTC_CLOCKED = calendar(
    event(
        "event-assignment-88624",
        "Assignment 7 [SE-201-003 - FA 26-27]",
        "DTSTART:20261114T100000Z",
    )
)

ZONED = calendar(
    event(
        "event-assignment-88631",
        "Course Project Official Reveal [SE-201-003 - FA 26-27]",
        "DTSTART;TZID=America/New_York:20261205T100000",
    )
)

FLOATING = calendar(
    event(
        "event-floating-1",
        "Something with no zone",
        "DTSTART:20261205T050000",
    )
)

UNKNOWN_TZID = calendar(
    event(
        "event-bogus-zone",
        "Something in a zone this host cannot resolve",
        "DTSTART;TZID=Mars/Olympus_Mons:20261205T050000",
    )
)

DUPLICATE_UID = calendar(
    event("dup-1", "First copy", "DTSTART:20261205T100000Z"),
    event("dup-1", "Second copy", "DTSTART:20261205T100000Z"),
)

# The live feed carries one event whose DESCRIPTION spans two folded lines.
FOLDED = calendar(
    event(
        "event-folded",
        "Folded description",
        "DTSTART;VALUE=DATE:20261204",
        description="Please submit your presentation slides. One per group. Due on\r\n 12/04/2026 at 11:59 PM.",
    )
)

# A VEVENT whose VALARM carries its own DESCRIPTION -- the reminder text must not be
# mistaken for the event's description.
WITH_ALARM = calendar(
    "BEGIN:VEVENT\r\n"
    "DTSTAMP:" + FRESH + "\r\n"
    "UID:event-with-alarm\r\n"
    "SUMMARY:Has a reminder\r\n"
    "DTSTART;VALUE=DATE:20261120\r\n"
    "DESCRIPTION:Due 11/20/2026 11:59 PM\r\n"
    "BEGIN:VALARM\r\n"
    "TRIGGER:-PT24H\r\n"
    "ACTION:DISPLAY\r\n"
    "DESCRIPTION:Reminder\r\n"
    "END:VALARM\r\n"
    "END:VEVENT\r\n"
)
