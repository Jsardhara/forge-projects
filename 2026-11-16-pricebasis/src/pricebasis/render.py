"""Rendering: text for a human, JSON for the next tool."""

from __future__ import annotations

import json

from .model import TOKEN_CLASSES
from .units import format_pct, format_per_1m

_COLUMN = "{value:.4f}"


def _money(value):
    return "UNMEASURED" if value is None else _COLUMN.format(value=value)


def _column(value):
    return "UNMEASURED" if value is None else _COLUMN.format(value=value)


def summary(result) -> dict:
    return {
        "compared": result.compared,
        "unchanged": result.unchanged,
        "changed": result.changed,
        "unmeasured": len(result.unmeasured),
    }


def render_text(result, findings, outcome) -> str:
    counts = outcome.counts
    lines = [
        f"sheet: {result.sheet}   old {result.old_fetched_at} -> new {result.new_fetched_at}",
        "compared: {compared}   unchanged: {unchanged}   changed: {changed}   "
        "unmeasured: {unmeasured}".format(**summary(result)),
    ]
    for row in result.rows:
        if row.kind == "UNCHANGED":
            continue
        lines.append(f"  {row.kind:<9} {row.model}  {row.serving}/{row.tier}")
        for change in row.classes:
            lines.append(
                f"      {change.token_class:<12} "
                f"{format_per_1m(change.old_usd)} -> {format_per_1m(change.new_usd)}"
                f"  ({format_pct(change.pct)})"
            )
        if row.work_old is not None or row.work_new is not None:
            lines.append(
                f"      work: {_money(row.work_old)} -> {_money(row.work_new)} "
                f"per task  ({format_pct(row.work_pct)})"
            )
        if row.note:
            lines.append(f"      note: {row.note}")

    lines.append(
        f"findings: {len(findings)}  (FLAG {counts.get('FLAG', 0)}  "
        f"WARN {counts.get('WARN', 0)}  INFO {counts.get('INFO', 0)})"
    )
    for finding in findings:
        lines.append(f"  {finding.severity:<4} {finding.rule}  {finding.message}")
    lines.append(
        f"verdict: {outcome.severity} - score {outcome.score}/100 - exit {outcome.exit_code}"
    )
    return "\n".join(lines)


def render_json(result, findings, outcome) -> str:
    payload = {
        "sheet": result.sheet,
        "old_fetched_at": result.old_fetched_at,
        "new_fetched_at": result.new_fetched_at,
        "summary": summary(result),
        "workload": result.workload,
        "rows": [
            {
                "kind": row.kind,
                "model": row.model,
                "old_model": row.old_model,
                "vendor": row.vendor,
                "serving": row.serving,
                "tier": row.tier,
                "classes": [
                    {
                        "token_class": change.token_class,
                        "old_usd_per_1m": change.old_usd,
                        "new_usd_per_1m": change.new_usd,
                        "pct": change.pct,
                    }
                    for change in row.classes
                ],
                "work_usd_per_task": {"old": row.work_old, "new": row.work_new,
                                      "pct": row.work_pct},
                "note": row.note,
            }
            for row in result.rows
        ],
        "unmeasured": [
            {"model": row.model, "serving": row.serving, "tier": row.tier,
             "reason": row.unmeasured}
            for row in result.unmeasured
        ],
        "findings": [
            {"rule": finding.rule, "name": finding.name,
             "severity": finding.severity, "message": finding.message}
            for finding in findings
        ],
        "verdict": {
            "severity": outcome.severity,
            "score": outcome.score,
            "exit_code": outcome.exit_code,
            "counts": outcome.counts,
        },
    }
    return json.dumps(payload, indent=2, sort_keys=True)


def render_normalize_text(snapshot, rows) -> str:
    header = (
        f"{'model':<44} {'serving':<9} {'tier':<14} "
        + " ".join(f"{cls:>12}" for cls in TOKEN_CLASSES)
        + "  basis"
    )
    lines = [
        f"sheet: {snapshot.sheet}   rows: {len(rows)}   prices are USD per 1M tokens (USD/1M)",
        header,
        "-" * len(header),
    ]
    for row in rows:
        cells = " ".join(f"{_column(row.usd_per_1m.get(cls)):>12}" for cls in TOKEN_CLASSES)
        basis = row.unmeasured or f"{row.unit} {row.currency}"
        lines.append(
            f"{row.model[:44]:<44} {row.serving:<9} {row.tier:<14} {cells}  {basis}"
        )
    unmeasured = sum(1 for row in rows if row.unmeasured)
    lines.append(f"unmeasured: {unmeasured} of {len(rows)}")
    return "\n".join(lines)


def render_normalize_json(snapshot, rows) -> str:
    payload = {
        "sheet": snapshot.sheet,
        "fetched_at": snapshot.fetched_at,
        "canonical_unit": "USD per 1M tokens",
        "rows": [
            {
                "model": row.model,
                "vendor": row.vendor,
                "serving": row.serving,
                "tier": row.tier,
                "declared_unit": row.unit,
                "currency": row.currency,
                "usd_per_1m": {cls: row.usd_per_1m.get(cls) for cls in TOKEN_CLASSES},
                "unmeasured": row.unmeasured,
            }
            for row in rows
        ],
    }
    return json.dumps(payload, indent=2, sort_keys=True)
