"""Verdict arithmetic: severity-dominant verdict, capped magnitude, explicit gate.

The verdict is the worst single finding. Three warnings are not a flag, however
large they make the score — that inversion is the classic grader bug, and it is
prevented here by ranking severities in a table instead of comparing their names.

The score is a magnitude for the gate only, computed from DISTINCT subjects at
their worst severity so that a repo flagged by two rules is one flagged repo. It is
capped at 100 because past that the number carries no more information.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .rules import FLAG, INFO, SEVERITY_RANK, WARN, Finding

WEIGHT = {FLAG: 55, WARN: 25, INFO: 5}
SCORE_CAP = 100
CLEAR = "CLEAR"
UNMEASURED = "UNMEASURED"

#: Explicit rank per gate threshold. "never" sits above every verdict rank so the
#: comparison stays the same shape in every case; expressing it as a special case
#: would let a future edit invert it silently.
THRESHOLD_RANK = {"never": 99, "info": SEVERITY_RANK[INFO],
                  "warn": SEVERITY_RANK[WARN], "flag": SEVERITY_RANK[FLAG]}


@dataclass(frozen=True)
class Summary:
    verdict: str
    score: int
    findings: tuple[Finding, ...]
    counts: dict
    flagged_repos: tuple[str, ...]
    reason: str = ""


def assess(findings) -> Summary:
    """Summarise findings: worst severity wins, score is magnitude only."""
    ordered = tuple(sorted(findings, key=lambda f: (-f.rank, f.code, f.repos)))
    counts = {FLAG: 0, WARN: 0, INFO: 0}
    worst: dict[str, str] = {}

    for finding in ordered:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
        # A corpus-level finding has no repos; it is one subject per code, so two
        # SV-005 lines are one fact, not two.
        subjects = finding.repos or (f"*{finding.code}",)
        for subject in subjects:
            current = worst.get(subject)
            if current is None or finding.rank > SEVERITY_RANK[current]:
                worst[subject] = finding.severity

    score = min(SCORE_CAP, sum(WEIGHT[severity] for severity in worst.values()))
    verdict = CLEAR
    if ordered:
        verdict = max((f.severity for f in ordered),
                      key=lambda name: SEVERITY_RANK[name])
    return Summary(
        verdict=verdict,
        score=score,
        findings=ordered,
        counts=counts,
        flagged_repos=tuple(sorted(s for s, sev in worst.items() if sev == FLAG)),
    )


def unmeasured(reason: str) -> Summary:
    """A run that could not measure anything. Never a pass, never a failure."""
    return Summary(verdict=UNMEASURED, score=0, findings=(), counts={},
                   flagged_repos=(), reason=reason)


def should_fail(summary: Summary, threshold: str) -> bool:
    if threshold not in THRESHOLD_RANK:
        raise ValueError(
            f"unknown --fail-on {threshold!r}; expected one of "
            f"{', '.join(sorted(THRESHOLD_RANK))}")
    return SEVERITY_RANK[summary.verdict] >= THRESHOLD_RANK[threshold]


def exit_code(summary: Summary, threshold: str) -> int:
    """0 all clear, 1 gate failed, 2 could not measure. 2 outranks 1."""
    if summary.verdict == UNMEASURED:
        return 2
    return 1 if should_fail(summary, threshold) else 0