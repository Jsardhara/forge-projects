"""One verdict per run, and an exit code that fails closed.

Severity is the worst *single* finding -- stacked warnings never promote to a flag --
while the capped score is a magnitude for the gate, never a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

from . import measure, rules

CLEAR = "CLEAR"

# Magnitude only. A FLAG alone is 50; four WARNs must not reach 100, because stacked
# warnings are not a flag (that promotion is the bug this table exists to avoid).
_WEIGHT = {rules.INFO: 0, rules.WARN: 20, rules.FLAG: 50}


@dataclass(frozen=True)
class Summary:
    severity: str
    score: int
    flags: int
    warns: int
    infos: int
    total: int
    items: int
    measured: int
    unverified: int
    unmeasurable: int
    inside_window: int
    overdue: int

    @property
    def unmeasured(self) -> int:
        return self.unverified + self.unmeasurable


def summarise(
    measured: measure.MeasureResult,
    findings: Iterable[rules.Finding],
    stale: bool,
    window_hours: float,
) -> Summary:
    findings = tuple(findings)
    counts = {rules.INFO: 0, rules.WARN: 0, rules.FLAG: 0}
    for finding in findings:
        counts[finding.severity] += 1

    severity = CLEAR
    for finding in findings:
        if rules.SEVERITY_RANK[finding.severity] > rules.SEVERITY_RANK.get(severity, -1):
            severity = finding.severity

    items = measured.items
    inside = sum(1 for i in items
                 if i.hours is not None and 0 <= i.hours <= window_hours)
    overdue = sum(1 for i in items if i.hours is not None and i.hours < 0)

    return Summary(
        severity=severity,
        score=min(100, sum(_WEIGHT[f.severity] for f in findings)),
        flags=counts[rules.FLAG],
        warns=counts[rules.WARN],
        infos=counts[rules.INFO],
        total=len(findings),
        items=len(items),
        measured=measure.measurable_count(items),
        unverified=sum(1 for i in items if i.state == measure.CLOCK_UNVERIFIED),
        unmeasurable=sum(1 for i in items if i.state == measure.CANNOT_MEASURE),
        inside_window=inside,
        overdue=overdue,
    )


def exit_code(summary: Summary, stale: bool) -> int:
    """0 all clear / 1 needs a human / 2 could not measure. 2 outranks 1."""
    if stale or summary.items == 0 or summary.measured == 0:
        return 2
    if summary.severity == rules.FLAG or summary.inside_window:
        return 1
    return 0
