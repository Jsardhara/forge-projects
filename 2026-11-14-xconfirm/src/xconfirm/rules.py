"""Findings: a graded read of the run, whose score never moves the verdict.

Severity is dominant, not additive: the worst single finding sets the score. Stacking
warnings into a bigger number is how a grader starts lying (three WARNs are not a
CRITICAL).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Optional, Sequence

from .verdict import CORROBORATED, SINGLE_SOURCE

SEVERITY_WEIGHTS = {"INFO": 10, "WARN": 40, "HIGH": 75, "CRITICAL": 100}
SEVERITY_ORDER = ("INFO", "WARN", "HIGH", "CRITICAL")


@dataclass(frozen=True)
class Finding:
    id: str
    severity: str
    message: str
    subject: str = ""


def _finding(rule_id: str, severity: str, message: str, subject: str = "") -> Finding:
    return Finding(id=rule_id, severity=severity, message=message, subject=subject)


def evaluate(
    payloads: Sequence,
    verdicts: Sequence,
    cutoff: dt.datetime,
    hot_threshold: int = 200,
) -> tuple:
    """All findings for one run, ordered by rule id."""
    findings = []

    for payload in payloads:
        if payload.is_stale(cutoff):
            newest = payload.newest
            detail = newest.isoformat() if newest else "no items at all"
            findings.append(
                _finding(
                    "XC-001",
                    "WARN",
                    f"payload '{payload.label}' cannot be measured: newest {detail} predates the run cutoff "
                    f"{cutoff.isoformat()}; a stale feed's silence is not a clean result",
                    subject=payload.label,
                )
            )
        if payload.dropped:
            findings.append(
                _finding(
                    "XC-008",
                    "INFO",
                    f"payload '{payload.label}' dropped {payload.dropped} item(s) with no date "
                    f"(a missing date is not defaulted)",
                    subject=payload.label,
                )
            )

    unresolved = sum(1 for verdict in verdicts for item in verdict.items if not item.outlet)
    if unresolved:
        findings.append(
            _finding(
                "XC-002",
                "WARN",
                f"{unresolved} item(s) carry no resolvable outlet and cannot be counted in any outlet total",
            )
        )

    for verdict in verdicts:
        if verdict.state != SINGLE_SOURCE:
            continue
        if len(verdict.outlets) == 1 and len(verdict.items) >= 2:
            findings.append(
                _finding(
                    "XC-003",
                    "INFO",
                    f"cluster {verdict.cluster_id}: {len(verdict.items)} items from one outlet "
                    f"({verdict.outlets[0]}) are one outlet, not {len(verdict.items)} confirmations",
                    subject=verdict.cluster_id,
                )
            )
        elif len(verdict.outlets) > 1:
            findings.append(
                _finding(
                    "XC-004",
                    "WARN",
                    f"cluster {verdict.cluster_id}: {len(verdict.outlets)} outlets, 1 origin "
                    f"({verdict.origins[0] if verdict.origins else 'unknown'}) — syndicated wire copy, "
                    f"not independent confirmation",
                    subject=verdict.cluster_id,
                )
            )
        else:
            findings.append(
                _finding(
                    "XC-005",
                    "INFO",
                    f"cluster {verdict.cluster_id}: single source ({verdict.outlets[0] if verdict.outlets else 'unknown'})",
                    subject=verdict.cluster_id,
                )
            )

    if not any(verdict.state == CORROBORATED for verdict in verdicts):
        findings.append(
            _finding(
                "XC-006",
                "WARN",
                "no cluster is corroborated by two independent origins in this run",
            )
        )

    if hot_threshold > 0:
        for verdict in verdicts:
            if verdict.max_points is not None and verdict.max_points > hot_threshold:
                findings.append(
                    _finding(
                        "XC-007",
                        "INFO",
                        f"cluster {verdict.cluster_id}: max {verdict.max_points} points (> {hot_threshold}) — flagged from data, not hand-sorted",
                        subject=verdict.cluster_id,
                    )
                )

    findings.sort(key=lambda finding: (finding.id, finding.subject))
    return tuple(findings)


def score(findings: Optional[Sequence[Finding]]) -> int:
    """0-100, severity-dominant. Unknown severities contribute nothing."""
    if not findings:
        return 0
    worst = max((SEVERITY_WEIGHTS.get(finding.severity, 0) for finding in findings), default=0)
    return min(100, worst)


def worst_severity(findings: Optional[Sequence[Finding]]) -> str:
    if not findings:
        return "NONE"
    rank = {name: index for index, name in enumerate(SEVERITY_ORDER)}
    return max((finding.severity for finding in findings), key=lambda name: rank.get(name, -1))
