"""Plain-text rendering. Every number here is traceable to an item in a saved payload."""

from __future__ import annotations

import textwrap

WIDTH = 96


def _wrap(text: str, indent: str = "    ") -> str:
    return textwrap.fill(text, width=WIDTH, initial_indent=indent, subsequent_indent=indent)


def render_payloads(report: dict) -> list:
    lines = ["payloads:"]
    if not report["payloads"]:
        return lines + ["  (none)"]
    for payload in report["payloads"]:
        newest = payload["newest"] or "n/a"
        fresh = "FRESH" if payload["fresh"] else "STALE"
        dropped = f", {payload['dropped']} undated dropped" if payload["dropped"] else ""
        lines.append(
            f"  {payload['label']:<24} {payload['kind']:<5} {payload['items']:>3} items  "
            f"newest {newest}  {fresh}{dropped}"
        )
    return lines


def render_cluster(report_cluster: dict) -> list:
    header = f"  [{report_cluster['state']}] {report_cluster['headline']}"
    lines = [_wrap(header, indent="  ")]
    meta = (
        f"{report_cluster['note']}  |  {report_cluster['item_count']} "
        f"item{'' if report_cluster['item_count'] == 1 else 's'}  |  max {report_cluster['max_points']} pts"
    )
    if report_cluster["hot"]:
        meta += "  |  HOT"
    lines.append(_wrap(meta, indent="      "))
    if report_cluster["state"] != "CORROBORATED":
        lines.append(_wrap(report_cluster["reason"], indent="      why: "))
    for item in report_cluster["items"]:
        points = "" if item["points"] is None else f" ({item['points']} pts)"
        lines.append(_wrap(f"- {item['outlet'] or '(no outlet)'}  {item['url'] or '(no url)'}{points}", indent="      "))
    for link in report_cluster["links"]:
        shared = " ".join(f'"{token}"' for token in link["shared"])
        lines.append(_wrap(f"linked {link['a']} ~ {link['b']}  jaccard {link['similarity']}  shared: {shared}", indent="      "))
    return lines


def render(report: dict) -> str:
    lines = [
        f"xconfirm {report['run_date']}  (freshness cutoff {report['cutoff']})",
        f"config: min_shared={report['config']['min_shared']} "
        f"min_similarity={report['config']['min_similarity']} "
        f"hot_threshold={report['config']['hot_threshold']}",
        "",
    ]
    lines.extend(render_payloads(report))
    lines.append("")
    lines.append(f"clusters ({len(report['clusters'])}):")
    if not report["clusters"]:
        lines.append("  (no story clusters formed)")
    for cluster in report["clusters"]:
        lines.extend(render_cluster(cluster))
        lines.append("")
    summary = report["summary"]
    lines.append(
        f"summary: {summary['clusters']} clusters / {summary['items']} items — "
        f"CORROBORATED {summary['CORROBORATED']}  SINGLE_SOURCE {summary['SINGLE_SOURCE']}  "
        f"UNMEASURED {summary['UNMEASURED']}"
    )
    if summary.get("duplicates"):
        lines.append(
            f"dedupe: {summary['duplicates']} duplicate item(s) collapsed — the same URL in two payloads is one item"
        )
    if report["findings"]:
        lines.append(f"findings ({len(report['findings'])}):")
        for finding in report["findings"]:
            lines.append(_wrap(f"{finding['id']} {finding['severity']}: {finding['message']}", indent="  "))
    else:
        lines.append("findings: none")
    lines.append(f"score {report['score']} (worst {report['worst_severity']}) — the score never changes a verdict")
    lines.append(f"exit {report['exit_code']} (0 corroborated, 1 measured-not-corroborated, 2 cannot measure)")
    return "\n".join(lines)
