"""Human-readable rendering. Every claim in the output is traceable to an input."""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

from .attribution import ATTRIBUTED, Attribution
from .drivers import Match
from .model import Tape
from .movers import Movers
from .rules import Finding

VERSION = "1.0.0"


def _pct(value: Optional[float]) -> str:
    return f"{value:+.2f}%" if value is not None else "unmeasured"


def _match_lines(matches: Sequence[Match]) -> Tuple[str, ...]:
    lines = []
    for match in matches:
        label = "subject" if match.kind == "subject" else f"macro:{match.driver_key}"
        lines.append(f"  [{label}] \"{match.headline.title}\"")
        lines.append(
            f"           {match.headline.source} @ {match.headline.published.isoformat()}"
        )
        if match.headline.url:
            lines.append(f"           {match.headline.url}")
        tokens = ", ".join(match.matched) or "(none)"
        channel = f"  channel: {match.channel}" if match.channel else ""
        lines.append(f"           matched: {tokens}{channel}")
    return tuple(lines)


def _context(attr: Attribution, movers: Movers, fear_greed: Optional[Tuple[int, str]]) -> Tuple[str, ...]:
    lines = [
        f"breadth: {movers.breadth_negative}/{movers.breadth_total} measured non-stablecoins "
        f"negative ({movers.breadth_ratio:.0%} with the leader)"
        if movers.breadth_leader_negative
        else f"breadth: {movers.breadth_total - movers.breadth_negative}/{movers.breadth_total} "
        f"measured non-stablecoins positive ({movers.breadth_ratio:.0%} with the leader)",
        f"stables excluded by symbol: {len(movers.excluded_stable)}",
    ]
    if movers.unmeasured:
        lines.append(
            "unmeasured (no 24h change): " + ", ".join(c.symbol for c in movers.unmeasured)
        )
    if attr.feed_newest is not None:
        lines.append(f"newest feed item: {attr.feed_newest.isoformat()}")
    if fear_greed is not None:
        lines.append(f"fear & greed: {fear_greed[0]} ({fear_greed[1]})")
    return tuple(lines)


def render(
    tape: Tape,
    attr: Attribution,
    movers: Movers,
    findings: Sequence[Finding],
    fear_greed: Optional[Tuple[int, str]] = None,
    materiality: float = 5.0,
) -> str:
    subject = attr.subject
    header = [
        f"cryptodriver {VERSION} -- {len(tape.coins)} coins, {attr.feeds_supplied} feed(s), "
        f"tape as-of {tape.as_of.isoformat()}",
    ]
    if subject is not None:
        header.append(
            f"subject: {subject.coin.symbol.upper()} ({subject.coin.name}) "
            f"{_pct(subject.coin.pct_24h)} -- largest non-stable move "
            f"(materiality {materiality:g}%)"
        )

    verdict_line = [f"verdict: {attr.verdict}"]
    if attr.verdict == ATTRIBUTED:
        verdict_line.append("-- a supplied headline names the driver")
    elif attr.verdict == "NO_STORY":
        verdict_line.append(
            "-- feeds fresh, no headline qualifies"
            if attr.evidenced
            else "-- feed cannot see this move, so silence is not evidence"
        )
    else:
        verdict_line.append("-- could not measure")

    lines = header + [" ".join(verdict_line)]
    for finding in findings:
        lines.append(f"  {finding.severity:<4} {finding.code}  {finding.message}")
    for note in attr.notes:
        lines.append(f"  note: {note}")
    match_lines = _match_lines(attr.matches)
    if match_lines:
        lines.append("matches:")
        lines.extend(match_lines)
    lines.append("context:")
    lines.extend("  " + line for line in _context(attr, movers, fear_greed))
    return "\n".join(lines)
