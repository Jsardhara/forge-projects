"""Machine-readable report. Provenance travels with the verdict."""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

from .attribution import Attribution
from .model import Tape
from .movers import Movers
from .rules import Finding, score, severity


def _match(match) -> dict:
    return {
        "kind": match.kind,
        "driver": match.driver_key,
        "channel": match.channel,
        "tokens": list(match.matched),
        "title": match.headline.title,
        "url": match.headline.url,
        "published": match.headline.published.isoformat(),
        "source": match.headline.source,
    }


def _subject(attr: Attribution) -> Optional[dict]:
    subject = attr.subject
    if subject is None:
        return None
    return {
        "symbol": subject.coin.symbol,
        "name": subject.coin.name,
        "pct_24h": subject.coin.pct_24h,
        "magnitude": subject.magnitude,
    }


def _findings(findings: Sequence[Finding]) -> list:
    return [
        {"code": f.code, "severity": f.severity, "subject": f.subject, "message": f.message}
        for f in findings
    ]


def build_report(
    tape: Tape,
    attr: Attribution,
    movers: Movers,
    findings: Sequence[Finding],
    fear_greed: Optional[Tuple[int, str]] = None,
    materiality: float = 5.0,
    window_hours: float = 24.0,
) -> dict:
    return {
        "tool": "cryptodriver",
        "verdict": attr.verdict,
        "exit": attr.exit_code,
        "reason": attr.reason,
        "evidenced": attr.evidenced,
        "score": score(findings),
        "severity": severity(findings),
        "materiality": materiality,
        "window_hours": window_hours,
        "window_start": attr.window_start.isoformat() if attr.window_start else None,
        "subject": _subject(attr),
        "matches": [_match(m) for m in attr.matches],
        "in_window": len(attr.in_window),
        "breadth": {
            "negative": movers.breadth_negative,
            "total": movers.breadth_total,
            "ratio": movers.breadth_ratio,
        },
        "stables_excluded": len(movers.excluded_stable),
        "unmeasured": [c.symbol for c in movers.unmeasured],
        "feed_stale": attr.feed_stale,
        "feed_newest": attr.feed_newest.isoformat() if attr.feed_newest else None,
        "tape_stale": attr.tape_stale,
        "tape_age_hours": round(attr.tape_age_hours, 3),
        "tape_as_of": tape.as_of.isoformat(),
        "fear_greed": None
        if fear_greed is None
        else {"value": fear_greed[0], "classification": fear_greed[1]},
        "findings": _findings(findings),
        "notes": list(attr.notes),
        "source": tape.source,
        "feeds_supplied": attr.feeds_supplied,
    }
