"""Named rules. Severity is the worst single finding; the score never changes one."""

from __future__ import annotations

from dataclasses import dataclass

from .diff import ADDED, CHANGED, REBASED, RENAMED, RETIRED
from .units import format_pct, format_per_1m

FLAG = "FLAG"
WARN = "WARN"
INFO = "INFO"

RULES = {
    "PB-001": ("PRICE_UP", FLAG, "a price rose on a token class"),
    "PB-002": ("PRICE_DOWN", INFO, "a price fell on a token class"),
    "PB-003": ("REBASED", FLAG, "the basis moved, so no percentage is computed"),
    "PB-004": ("RETIRED", WARN, "a model is gone from the sheet"),
    "PB-005": ("ADDED", INFO, "a model is new in the sheet"),
    "PB-006": ("RENAMED", INFO, "a model id changed and continuity was assumed"),
    "PB-007": ("WORK_COST_UNMEASURABLE", WARN,
               "the declared workload needs a class this row does not price"),
    "PB-008": ("VENDOR_CLAIM_UNCOMPARABLE", INFO,
               "a vendor-claimed task cost is carried and excluded from ranking"),
    "PB-009": ("UNIT_UNMEASURED", WARN, "a row's basis could not be converted"),
}


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    message: str

    @property
    def name(self) -> str:
        return RULES[self.rule][0]


def _finding(rule, message):
    return Finding(rule=rule, severity=RULES[rule][1], message=message)


def evaluate(result) -> tuple:
    """Turn a CompareResult into findings, in rule order."""
    findings = []
    findings.extend(_price_direction(result))
    findings.extend(_basis(result))
    findings.extend(_lifecycle(result))
    findings.extend(_work_cost(result))
    findings.extend(_vendor_claims(result))
    findings.extend(_unmeasured(result))
    return tuple(findings)


def _price_direction(result):
    found = []
    for row in result.rows:
        if row.kind not in (CHANGED, RENAMED):
            continue
        for change in row.classes:
            if change.pct is None:
                continue
            rule = "PB-001" if change.pct > 0 else "PB-002"
            found.append(_finding(
                rule,
                f"{row.model} {change.token_class}: "
                f"{format_per_1m(change.old_usd)} -> {format_per_1m(change.new_usd)} "
                f"USD/1M ({format_pct(change.pct)})",
            ))
    return found


def _basis(result):
    return [
        _finding("PB-003", f"{row.model} {row.serving}/{row.tier}: {row.note}")
        for row in result.by_kind(REBASED)
    ]


def _lifecycle(result):
    found = []
    for row in result.by_kind(RETIRED):
        found.append(_finding(
            "PB-004",
            f"{row.model} ({row.serving}/{row.tier}) is gone from the new sheet; "
            "anything pinned to this id will fail to resolve",
        ))
    for row in result.by_kind(ADDED):
        found.append(_finding(
            "PB-005",
            f"{row.model} ({row.serving}/{row.tier}) is new in this sheet",
        ))
    for row in result.by_kind(RENAMED):
        previous = row.old_model or row.model
        found.append(_finding(
            "PB-006",
            f"{previous} -> {row.model}: continuity assumed on the new id, so the "
            "prices were compared across the rename rather than booked as a "
            "retirement plus an arrival",
        ))
    return found


def _work_cost(result):
    if not result.workload:
        return []
    found = []
    for row in result.rows:
        if row.kind not in (CHANGED, RENAMED):
            continue
        if row.work_pct is not None:
            continue
        found.append(_finding(
            "PB-007",
            f"{row.model}: cost per task is not measurable -- the declared workload "
            "needs a token class this row does not price, and no class is "
            "substituted for another",
        ))
    return found


def _vendor_claims(result):
    found = []
    seen = set()
    for row in result.rows:
        if row.vendor_claimed_task_cost is None or row.model in seen:
            continue
        seen.add(row.model)
        found.append(_finding(
            "PB-008",
            f"{row.model}: vendor-claimed task cost "
            f"{row.vendor_claimed_task_cost} is carried as a claim and excluded "
            "from ranking -- vendor task definitions are not comparable, so it is "
            "not comparable with any other vendor's figure",
        ))
    return found


def _unmeasured(result):
    return [
        _finding("PB-009", f"{row.model}: {row.unmeasured}")
        for row in result.unmeasured
    ]
