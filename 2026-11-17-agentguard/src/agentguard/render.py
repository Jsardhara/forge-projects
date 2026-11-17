"""Report rendering.

Every renderer leads with coverage, not findings. A list of findings without the
count of lines that were never read is a half-answer presented as a whole one.
"""

from __future__ import annotations

import json
from typing import Any, Mapping

from .analyze import Report
from .verdict import Verdict


def _one_line(text: str) -> str:
    return " ".join(str(text).split())


def _ts(value: Any) -> str:
    if value is None:
        return "undated"
    return value.isoformat().replace("+00:00", "Z")


def _meta(meta: Mapping[str, Any] | None, key: str, default: str = "—") -> str:
    if not meta:
        return default
    value = meta.get(key)
    return str(value) if value not in (None, "") else default


def _coverage_lines(report: Report) -> list[str]:
    lines = [
        f"- **Reviewed** {report.reviewed} of {report.total} line(s); "
        f"**unreviewable** {len(report.unreviewable)} ({report.unreviewed_ratio:.1%})",
    ]
    if report.undated:
        lines.append(f"- **Undated calls** {report.undated} (no timestamp in the record)")
    if report.tz_assumed:
        lines.append(
            f"- **Timezone assumed** {report.tz_assumed} call(s) had a naive timestamp and "
            f"were read as UTC"
        )
    if report.agents:
        parts = ", ".join(f"{name} {count}" for name, count in sorted(report.agents.items()))
        lines.append(f"- **Agents** {parts}")
    return lines


def render_markdown(report: Report, verdict: Verdict, meta: Mapping[str, Any] | None = None) -> str:
    out: list[str] = []
    out.append("# agentguard review")
    out.append("")
    out.append(f"- **Log:** `{_meta(meta, 'log')}`")
    out.append(f"- **Rules:** `{_meta(meta, 'rules')}`")
    out.append(f"- **Generated:** {_meta(meta, 'generated_at')}")
    out.append(f"- **Workspace:** `{_meta(meta, 'workspace', 'not declared')}`")
    out.append("")
    out.extend(_coverage_lines(report))
    out.append("")
    out.append(f"**Verdict: {verdict.name}** — exit {verdict.code} · score {verdict.score}/100")
    out.append("")
    out.append(f"> {_one_line(verdict.reason)}")
    out.append("")

    counts = report.counts_by_severity()
    if report.findings:
        out.append("## Findings, ranked")
        out.append("")
        out.append("| # | Severity | Rule | When | Agent | Tool | Line |")
        out.append("|---|---|---|---|---|---|---|")
        for i, finding in enumerate(report.findings, start=1):
            out.append(
                f"| {i} | {finding.severity} | {finding.rule_id} {_one_line(finding.title)} "
                f"| {_ts(finding.ts)} | {finding.agent or '—'} | {finding.tool or '—'} "
                f"| {finding.index} |"
            )
        out.append("")
        for i, finding in enumerate(report.findings, start=1):
            out.append(f"### {i}. {finding.severity} — {finding.rule_id} {_one_line(finding.title)}")
            out.append("")
            out.append(f"- **Line {finding.index}**, {_one_line(_ts(finding.ts))}, "
                       f"agent `{finding.agent or 'unattributed'}`, tool `{finding.tool or '—'}`")
            out.append(f"- **Matched on** `{finding.field}`")
            out.append(f"- **Why it matters:** {_one_line(finding.message)}")
            if finding.remediation:
                out.append(f"- **Suggested fix:** {_one_line(finding.remediation)}")
            out.append("")
            out.append(f"  > {_one_line(finding.evidence)}")
            out.append("")
    else:
        out.append("## Findings")
        out.append("")
        out.append("No findings. Nothing in this log matched the rule set.")
        out.append("")

    out.append("## Rules")
    out.append("")
    out.append("| Rule | Severity | Hits | Status |")
    out.append("|---|---|---|---|")
    for rule in report.hits_by_rule:
        out.append(f"| {rule} | | {report.hits_by_rule[rule]} | matched |")
    for rule_id in report.zero_hit_rules:
        out.append(f"| {rule_id} | | 0 hits | evaluated, nothing matched |")
    for rule_id, reason in report.unmeasurable_rules.items():
        out.append(f"| {rule_id} | | not evaluated | {_one_line(reason)} |")
    out.append("")

    if report.unreviewable:
        out.append("## Unreviewable lines")
        out.append("")
        out.append("These lines could not be turned into a tool call. They are listed, not skipped.")
        out.append("")
        for item in report.unreviewable:
            out.append(f"- **line {item.index}** — {_one_line(item.reason)}")
            out.append(f"  > {_one_line(item.raw)[:300]}")
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def render_text(report: Report, verdict: Verdict, meta: Mapping[str, Any] | None = None) -> str:
    out = [
        f"agentguard  {verdict.name}  exit {verdict.code}  score {verdict.score}/100",
        f"reviewed {report.reviewed}/{report.total}  unreviewable {len(report.unreviewable)}"
        f"  undated {report.undated}",
        _one_line(verdict.reason),
    ]
    for finding in report.findings:
        out.append(
            f"{finding.severity:<8} {finding.rule_id:<7} line {finding.index:<5} "
            f"{_one_line(finding.evidence)[:160]}"
        )
    if not report.findings:
        out.append("no findings")
    return "\n".join(out) + "\n"


def render_json(report: Report, verdict: Verdict, meta: Mapping[str, Any] | None = None) -> str:
    payload = {
        "verdict": {
            "name": verdict.name,
            "exit_code": verdict.code,
            "score": verdict.score,
            "reason": verdict.reason,
        },
        "coverage": {
            "reviewed": report.reviewed,
            "total": report.total,
            "unreviewable": len(report.unreviewable),
            "unreviewed_ratio": round(report.unreviewed_ratio, 4),
            "undated": report.undated,
            "tz_assumed": report.tz_assumed,
            "agents": dict(report.agents),
        },
        "findings": [
            {
                "rule_id": f.rule_id,
                "severity": f.severity,
                "title": f.title,
                "message": f.message,
                "remediation": f.remediation,
                "evidence": f.evidence,
                "field": f.field,
                "agent": f.agent,
                "tool": f.tool,
                "line": f.index,
                "ts": _ts(f.ts),
            }
            for f in report.findings
        ],
        "rules": {
            "matched": dict(report.hits_by_rule),
            "zero_hit": list(report.zero_hit_rules),
            "not_evaluated": dict(report.unmeasurable_rules),
        },
        "unreviewable": [
            {"line": u.index, "reason": u.reason, "raw": u.raw[:500]}
            for u in report.unreviewable
        ],
        "meta": {k: str(v) for k, v in (meta or {}).items()},
    }
    return json.dumps(payload, indent=2, sort_keys=False) + "\n"


RENDERERS = {
    "markdown": render_markdown,
    "text": render_text,
    "json": render_json,
}
