"""The gate.

Exit codes are fail-closed and ordered by what an operator can act on:

    0  CLEAR / REVIEW  — measured, nothing at or above the --fail-on severity
    1  BLOCK           — measured, and something at or above --fail-on was found
    2  INCOMPLETE / NO_INPUT — the log could not be measured well enough to answer

2 outranks 1 on purpose: "I could not read 40% of this log" is a weaker claim than
"this log is clean", and a run that prints CLEAR after skipping most of its input is
the failure this tool is built to avoid.

The numeric score exists only to give the gate a stable ceiling; it never changes a
verdict, because two criticals are not "one and a half" criticals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .analyze import Finding, Report
from .rules import SEVERITIES, SEVERITY_RANK

EXIT_CLEAR = 0
EXIT_FINDINGS = 1
EXIT_UNMEASURED = 2

WEIGHTS = {"CRITICAL": 50, "HIGH": 20, "MEDIUM": 5, "LOW": 1}
MAX_SCORE = 100


@dataclass(frozen=True)
class Verdict:
    name: str
    code: int
    score: int
    reason: str
    blocking: tuple[Finding, ...] = ()


def score_findings(findings: Sequence[Finding]) -> int:
    return min(sum(WEIGHTS.get(f.severity, 0) for f in findings), MAX_SCORE)


def _threshold(fail_on: str) -> int | None:
    if fail_on == "NONE":
        return None
    if fail_on not in SEVERITY_RANK:
        raise ValueError(
            f"--fail-on must be one of {list(SEVERITIES)} or 'NONE', got {fail_on!r}"
        )
    return SEVERITY_RANK[fail_on]


def decide(
    report: Report,
    fail_on: str = "CRITICAL",
    max_unreviewed: float = 0.2,
) -> Verdict:
    threshold = _threshold(fail_on)
    score = score_findings(report.findings)

    if report.total == 0:
        return Verdict(
            name="NO_INPUT",
            code=EXIT_UNMEASURED,
            score=0,
            reason="the log contained no lines: nothing could be reviewed or ruled out",
        )

    if report.unreviewed_ratio > max_unreviewed:
        return Verdict(
            name="INCOMPLETE",
            code=EXIT_UNMEASURED,
            score=score,
            reason=(
                f"{len(report.unreviewable)} of {report.total} lines could not be read "
                f"({report.unreviewed_ratio:.1%} unread, limit {max_unreviewed:.0%}); "
                f"a partial audit cannot be called clear"
            ),
        )

    blocking = tuple(
        f for f in report.findings
        if threshold is not None and f.rank >= threshold
    )

    if blocking:
        worst = max(f.severity for f in blocking)
        return Verdict(
            name="BLOCK",
            code=EXIT_FINDINGS,
            score=score,
            reason=f"{len(blocking)} finding(s) at or above {fail_on}; worst is {worst}",
            blocking=blocking,
        )

    if report.findings:
        return Verdict(
            name="REVIEW",
            code=EXIT_CLEAR,
            score=score,
            reason=(
                f"{len(report.findings)} finding(s) below the {fail_on} gate; "
                f"review them, but this run does not fail the build"
            ),
        )

    return Verdict(
        name="CLEAR",
        code=EXIT_CLEAR,
        score=0,
        reason=f"{report.reviewed} call(s) reviewed against the rule set, no findings",
    )
