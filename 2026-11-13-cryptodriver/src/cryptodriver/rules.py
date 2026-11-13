"""Findings and the magnitude score.

The verdict is causal (three states); severity is a separate, severity-dominant read of the
findings -- the worst single finding, never a promotion from stacked warnings. The score is
a capped magnitude for the reader and for a CI threshold; it never changes the verdict.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from .attribution import ATTRIBUTED, NO_STORY, Attribution
from .movers import Movers

SEVERITY_RANK = {"INFO": 0, "WARN": 1, "FLAG": 2}
WEIGHTS = {"INFO": 0, "WARN": 25, "FLAG": 55}
SCORE_CAP = 100


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    subject: str
    message: str


def _stale_tape(attr: Attribution) -> Finding:
    return Finding(
        "CD-005",
        "FLAG",
        _symbol(attr),
        f"tape is {attr.tape_age_hours:.1f}h old -- the price window is not today's, "
        "so nothing on it can be attributed",
    )


def _missing_feed(attr: Attribution) -> Finding:
    if attr.reason == "empty_feed":
        message = (
            "the supplied feed parsed but holds no dated items -- an empty feed is a broken "
            "fetch until proven otherwise, not an absence of news"
        )
    else:
        message = "no feed supplied -- an unattributed move here would be an assumption, not a finding"
    return Finding("CD-006", "FLAG", _symbol(attr), message)


def _symbol(attr: Attribution) -> str:
    return attr.subject.coin.symbol if attr.subject else "-"


def _primary_subject_match(attr: Attribution):
    """The headline that best explains the move.

    A headline that names the subject *and* a macro driver beats one that only mentions it;
    among equals, the most recent wins. Everything else is corroboration, not a second cause.
    """
    subject_matches = attr.subject_matches
    if not subject_matches:
        return None
    driver_urls = {m.headline.url for m in attr.macro_matches}
    return max(
        subject_matches,
        key=lambda m: (m.headline.url in driver_urls, m.headline.published),
    )


def _attributed(attr: Attribution) -> Tuple[Finding, ...]:
    subject = attr.subject
    if subject is None:
        return ()
    coin = subject.coin
    primary = _primary_subject_match(attr)
    findings = []
    if primary is not None:
        message = (
            f'{coin.symbol.upper()} {_pct(coin.pct_24h)} attributed to '
            f'"{primary.headline.title}" ({primary.headline.source}, '
            f"{primary.headline.published.isoformat()})"
        )
        others = len(attr.subject_matches) - 1
        if others:
            message += f"; {others} other in-window headline(s) also name {coin.symbol.upper()}"
        findings.append(Finding("CD-001", "INFO", coin.symbol, message))

    seen = set()
    for match in attr.macro_matches:
        if match.driver_key in seen:
            continue
        seen.add(match.driver_key)
        findings.append(
            Finding(
                "CD-002",
                "INFO",
                coin.symbol,
                f"matched macro driver '{match.driver_key}' ({match.channel}) whose declared "
                f"scope includes {coin.symbol}",
            )
        )
    return tuple(findings)


def _no_story(attr: Attribution, materiality: float) -> Tuple[Finding, ...]:
    subject = attr.subject
    if subject is None:
        return ()
    coin = subject.coin
    material = subject.magnitude >= materiality
    findings = [
        Finding(
            "CD-003",
            "WARN" if material else "INFO",
            coin.symbol,
            f"no headline among {len(attr.in_window)} in-window item(s) names "
            f"{coin.symbol.upper()} ({coin.name}) -- the {_pct(coin.pct_24h)} move is unattributed",
        )
    ]
    if attr.feed_stale:
        findings.append(
            Finding(
                "CD-004",
                "FLAG",
                coin.symbol,
                "newest feed item "
                f"({attr.feed_newest.isoformat() if attr.feed_newest else 'none'}) predates the "
                "price window -- absence is not evidence",
            )
        )
    if attr.breadth_refused:
        findings.append(
            Finding(
                "CD-008",
                "WARN",
                coin.symbol,
                f"macro driver(s) {', '.join(attr.breadth_refused)} refused: the tape is not "
                f"moving broadly with {coin.symbol.upper()}, so a macro story would be a guess",
            )
        )
    return tuple(findings)


def _pct(value: Optional[float]) -> str:
    return f"{value:+.2f}%" if value is not None else "unmeasured"


def _unmeasured(movers: Movers) -> Tuple[Finding, ...]:
    if not movers.unmeasured:
        return ()
    total = len(movers.ranked) + len(movers.unmeasured) + len(movers.excluded_stable)
    return (
        Finding(
            "CD-007",
            "WARN",
            "tape",
            f"{len(movers.unmeasured)} of {total} rows carry no 24h change and cannot be ranked",
        ),
    )


def evaluate(
    attr: Attribution,
    movers: Movers,
    materiality: float = 5.0,
) -> Tuple[Finding, ...]:
    """Findings in reading order: the verdict first, then the tape-level caveats."""
    if attr.reason == "tape_stale":
        findings = (_stale_tape(attr),)
    elif attr.reason in ("no_feed", "empty_feed"):
        findings = (_missing_feed(attr),)
    elif attr.verdict == ATTRIBUTED:
        findings = _attributed(attr)
    elif attr.verdict == NO_STORY:
        findings = _no_story(attr, materiality)
    else:  # pragma: no cover - the three states above are exhaustive
        findings = ()
    return tuple(findings) + _unmeasured(movers)


def severity(findings: Sequence[Finding]) -> str:
    if not findings:
        return "INFO"
    return max(findings, key=lambda f: SEVERITY_RANK[f.severity]).severity


def score(findings: Sequence[Finding]) -> int:
    total = sum(WEIGHTS[f.severity] for f in findings)
    return min(SCORE_CAP, total)
