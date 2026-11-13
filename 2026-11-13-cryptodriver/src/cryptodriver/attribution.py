"""The three-state decision.

``ATTRIBUTED``  a supplied headline names the subject, or names a macro driver in scope
``NO_STORY``    feeds are fresh and clean -- an *evidenced* absence
``CANNOT_MEASURE`` no feed, an empty feed, an unreadable feed, or a tape that is not today's

Staleness is checked before anything else, because a stale input can produce a confident
answer that means nothing.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Optional, Sequence, Tuple

from .drivers import MACRO_DRIVERS, Driver, Match, match_headlines
from .model import Feed, Headline, Tape, merge_feeds
from .movers import Mover, Movers

ATTRIBUTED = "ATTRIBUTED"
NO_STORY = "NO_STORY"
CANNOT_MEASURE = "CANNOT_MEASURE"

EXIT_CODES = {ATTRIBUTED: 0, NO_STORY: 1, CANNOT_MEASURE: 2}

#: Fraction of the measured tape that must move with the leader before a macro driver is
#: allowed to explain it. Below this the move is idiosyncratic and a macro story is a guess.
DEFAULT_BREADTH_MIN = 0.6


@dataclass(frozen=True)
class Attribution:
    verdict: str
    subject: Optional[Mover]
    matches: Tuple[Match, ...]
    in_window: Tuple[Headline, ...]
    feed_stale: bool
    feed_newest: Optional[dt.datetime]
    tape_stale: bool
    tape_age_hours: float
    evidenced: bool
    notes: Tuple[str, ...] = field(default=())
    breadth_refused: Tuple[str, ...] = field(default=())
    reason: str = "ok"
    window_start: Optional[dt.datetime] = None
    feeds_supplied: int = 0

    @property
    def exit_code(self) -> int:
        return EXIT_CODES[self.verdict]

    @property
    def subject_matches(self) -> Tuple[Match, ...]:
        return tuple(m for m in self.matches if m.kind == "subject")

    @property
    def macro_matches(self) -> Tuple[Match, ...]:
        return tuple(m for m in self.matches if m.kind == "macro")


@dataclass(frozen=True)
class _Frame:
    """The facts every branch of the decision needs to render itself."""

    subject: Mover
    age_hours: float
    window_start: dt.datetime
    feeds_supplied: int


def _cannot(frame: _Frame, reason: str, note: str) -> Attribution:
    return Attribution(
        verdict=CANNOT_MEASURE,
        subject=frame.subject,
        matches=(),
        in_window=(),
        feed_stale=False,
        feed_newest=None,
        tape_stale=reason == "tape_stale",
        tape_age_hours=frame.age_hours,
        evidenced=False,
        notes=(note,),
        reason=reason,
        window_start=frame.window_start,
        feeds_supplied=frame.feeds_supplied,
    )


def _stale_feed(frame: _Frame, newest: dt.datetime, in_window: Tuple[Headline, ...]) -> Attribution:
    return Attribution(
        verdict=NO_STORY,
        subject=frame.subject,
        matches=(),
        in_window=in_window,
        feed_stale=True,
        feed_newest=newest,
        tape_stale=False,
        tape_age_hours=frame.age_hours,
        evidenced=False,
        notes=(
            f"newest feed item is {newest.isoformat()}, older than the price window "
            f"({frame.window_start.isoformat()}) -- the feed cannot see this move, so its "
            "silence is not evidence of no story",
        ),
        reason="feed_stale",
        window_start=frame.window_start,
        feeds_supplied=frame.feeds_supplied,
    )


def _decided(
    frame: _Frame,
    verdict: str,
    newest: dt.datetime,
    in_window: Tuple[Headline, ...],
    matches: Tuple[Match, ...],
    notes: Tuple[str, ...],
    breadth_refused: Tuple[str, ...] = (),
) -> Attribution:
    return Attribution(
        verdict=verdict,
        subject=frame.subject,
        matches=matches,
        in_window=in_window,
        feed_stale=False,
        feed_newest=newest,
        tape_stale=False,
        tape_age_hours=frame.age_hours,
        evidenced=True,
        notes=notes,
        breadth_refused=breadth_refused,
        window_start=frame.window_start,
        feeds_supplied=frame.feeds_supplied,
    )


def _qualifying(
    tape: Tape,
    movers: Movers,
    subject: Mover,
    in_window: Tuple[Headline, ...],
    drivers: Sequence[Driver],
    breadth_min: float,
) -> Tuple[Tuple[Match, ...], Tuple[str, ...], Tuple[str, ...]]:
    """Matches that survive the scope table and the breadth gate, plus the refusal record."""
    names = tuple(coin.name for coin in tape.coins)
    matches = match_headlines(in_window, subject.coin, drivers=drivers, known_names=names)
    subject_matches = tuple(m for m in matches if m.kind == "subject")
    macro_matches = tuple(m for m in matches if m.kind == "macro")
    if subject_matches or not macro_matches:
        return subject_matches + macro_matches, (), ()
    if movers.breadth_ratio >= breadth_min:
        return macro_matches, (), ()

    refused = tuple(sorted({m.driver_key or "" for m in macro_matches}))
    note = (
        f"macro driver(s) {', '.join(refused)} refused on breadth: only "
        f"{movers.breadth_ratio:.0%} of the tape moved with {subject.coin.symbol} "
        f"(need {breadth_min:.0%}) -- a macro story cannot explain an idiosyncratic move"
    )
    return (), (note,), refused


def _preconditions(
    frame: _Frame,
    tape: Tape,
    feeds: Sequence[Feed],
    max_tape_age_hours: float,
) -> Optional[Attribution]:
    """Everything that must hold before a headline may be matched at all."""
    if frame.age_hours > max_tape_age_hours:
        return _cannot(
            frame,
            "tape_stale",
            f"tape as-of {tape.as_of.isoformat()} is {frame.age_hours:.1f}h old "
            f"(limit {max_tape_age_hours:g}h) -- the price window is not today's, "
            "so no attribution is meaningful",
        )
    if not feeds:
        return _cannot(
            frame,
            "no_feed",
            "no feed supplied -- pass at least one RSS/Atom payload with --feed",
        )
    return None


def attribute(
    tape: Tape,
    movers: Movers,
    subject: Mover,
    feeds: Sequence[Feed],
    *,
    now: dt.datetime,
    window_hours: float = 24.0,
    max_tape_age_hours: float = 6.0,
    drivers: Sequence[Driver] = MACRO_DRIVERS,
    breadth_min: float = DEFAULT_BREADTH_MIN,
) -> Attribution:
    """Decide whether the subject's move can be attributed to a supplied headline."""
    frame = _Frame(
        subject=subject,
        age_hours=(now - tape.as_of).total_seconds() / 3600.0,
        window_start=tape.as_of - dt.timedelta(hours=window_hours),
        feeds_supplied=len(feeds),
    )

    blocked = _preconditions(frame, tape, feeds, max_tape_age_hours)
    if blocked is not None:
        return blocked

    headlines = merge_feeds(feeds)
    if not headlines:
        return _cannot(
            frame,
            "empty_feed",
            "the supplied feed parsed but contains no dated items -- an empty feed is a "
            "broken fetch until proven otherwise",
        )

    newest = headlines[0].published
    in_window = tuple(
        h for h in headlines if frame.window_start <= h.published <= tape.as_of
    )
    if newest < frame.window_start:
        return _stale_feed(frame, newest, in_window)

    matches, notes, refused = _qualifying(tape, movers, subject, in_window, drivers, breadth_min)
    verdict = ATTRIBUTED if matches else NO_STORY
    return _decided(frame, verdict, newest, in_window, matches, notes, refused)
