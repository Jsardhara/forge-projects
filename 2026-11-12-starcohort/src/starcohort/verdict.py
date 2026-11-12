"""Verdict: severity-dominant, with a capped magnitude score that feeds only the gate.

Two WARNs are two WARNs. They never add up to a FLAG, because a flag is a claim
about a single finding and arithmetic is not evidence. The score exists so a CI
threshold has a number; the severity is what the reader must act on.
"""
from dataclasses import dataclass

from .rules import SEVERITY_RANK

POINTS = {"FLAG": 55, "WARN": 25, "INFO": 5, "PASS": 0}
SCORE_CAP = 100


@dataclass(frozen=True)
class Verdict:
    severity: str
    score: int
    findings: tuple
    fail_on: str
    gate_failed: bool
    exit_code: int


def score_of(findings):
    """Capped sum, counted once per (rule code, subject) pair.

    Two cohorts tripping the same rule are two problems, so the pair is the unit;
    the same finding reported twice is one problem.
    """
    total = 0
    seen = set()
    for finding in findings:
        key = (finding.code, finding.subject)
        if key in seen:
            continue
        seen.add(key)
        total += POINTS[finding.severity]
    return min(total, SCORE_CAP)


def should_fail(severity, fail_on):
    if fail_on not in SEVERITY_RANK:
        raise ValueError("unknown fail-on severity %r" % (fail_on,))
    return SEVERITY_RANK[severity] >= SEVERITY_RANK[fail_on]


def build_verdict(findings, fail_on="WARN"):
    findings = tuple(findings)
    severity = "PASS"
    for finding in findings:
        if SEVERITY_RANK[finding.severity] > SEVERITY_RANK[severity]:
            severity = finding.severity
    failed = should_fail(severity, fail_on)
    return Verdict(
        severity=severity,
        score=score_of(findings),
        findings=findings,
        fail_on=fail_on,
        gate_failed=failed,
        exit_code=1 if failed else 0,
    )
