"""Verdict and exit code. 2 (could not measure) outranks 1 (a change was found)."""

from __future__ import annotations

from dataclasses import dataclass

from .diff import ALERTING_KINDS
from .rules import FLAG, INFO, WARN

CLEAR = "CLEAR"

#: Explicit integer ranks: severity is compared as a number, never as a string.
SEVERITY_RANK = {INFO: 0, WARN: 1, FLAG: 2}

_SCORE_PER_FLAG = 50
_SCORE_PER_WARN = 20
_SCORE_CAP = 100

EXIT_CLEAR = 0
EXIT_ALERT = 1
EXIT_UNMEASURED = 2


@dataclass(frozen=True)
class Verdict:
    severity: str
    score: int
    exit_code: int
    counts: dict

    @property
    def worst_rank(self) -> int:
        return SEVERITY_RANK.get(self.severity, -1)


def verdict(result, findings) -> Verdict:
    counts = {FLAG: 0, WARN: 0, INFO: 0}
    for finding in findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1

    severity = CLEAR
    for candidate in (FLAG, WARN, INFO):
        if counts.get(candidate):
            severity = candidate
            break

    score = min(_SCORE_CAP,
                counts[FLAG] * _SCORE_PER_FLAG + counts[WARN] * _SCORE_PER_WARN)

    if result.compared == 0:
        exit_code = EXIT_UNMEASURED
    elif any(row.kind in ALERTING_KINDS for row in result.rows):
        exit_code = EXIT_ALERT
    elif counts[FLAG] or counts[WARN]:
        exit_code = EXIT_ALERT
    else:
        exit_code = EXIT_CLEAR

    return Verdict(severity=severity, score=score, exit_code=exit_code, counts=counts)
