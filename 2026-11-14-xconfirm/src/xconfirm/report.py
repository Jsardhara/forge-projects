"""Assemble the machine-readable report. Pure: no I/O, no clock reads."""

from __future__ import annotations

import datetime as dt
from typing import Optional, Sequence

from .rules import score, worst_severity
from .verdict import summarise


def _headline(items) -> str:
    """The item a reader should look at first: most points, then earliest."""
    if not items:
        return ""

    def key(item):
        return (-(item.points or 0), item.published, item.item_id)

    return sorted(items, key=key)[0].title


def _item_json(item) -> dict:
    return {
        "id": item.item_id,
        "title": item.title,
        "url": item.url,
        "outlet": item.outlet,
        "published": item.published.isoformat(),
        "points": item.points,
        "payload": item.payload,
    }


def _link_json(link) -> dict:
    return {"a": link.a, "b": link.b, "shared": sorted(link.shared), "similarity": link.similarity}


def _cluster_json(verdict, links) -> dict:
    return {
        "cluster_id": verdict.cluster_id,
        "state": verdict.state,
        "headline": _headline(verdict.items),
        "reason": verdict.reason,
        "note": verdict.headline_note,
        "outlets": list(verdict.outlets),
        "origins": list(verdict.origins),
        "item_count": len(verdict.items),
        "max_points": verdict.max_points,
        "hot": verdict.hot,
        "links": [_link_json(link) for link in links],
        "items": [_item_json(item) for item in verdict.items],
    }


def build_report(
    *,
    payloads: Sequence,
    verdicts: Sequence,
    clusters: Sequence,
    findings: Sequence,
    run_date: dt.date,
    cutoff: dt.datetime,
    config: dict,
    exit_code: int,
    duplicates: int = 0,
    generated: Optional[dt.datetime] = None,
) -> dict:
    links_by_cluster = {cluster.cluster_id: cluster.links for cluster in clusters}
    summary = summarise(verdicts)
    summary["duplicates"] = duplicates
    return {
        "tool": "xconfirm",
        "run_date": run_date.isoformat(),
        "cutoff": cutoff.isoformat(),
        "generated": (generated or dt.datetime.now(dt.timezone.utc)).isoformat(),
        "exit_code": exit_code,
        "config": dict(config),
        "payloads": [
            {
                "label": payload.label,
                "kind": payload.kind,
                "items": len(payload.items),
                "dropped": payload.dropped,
                "newest": payload.newest.isoformat() if payload.newest else None,
                "fresh": not payload.is_stale(cutoff),
            }
            for payload in payloads
        ],
        "summary": summary,
        "clusters": [
            _cluster_json(verdict, links_by_cluster.get(verdict.cluster_id, ())) for verdict in verdicts
        ],
        "findings": [
            {"id": finding.id, "severity": finding.severity, "message": finding.message, "subject": finding.subject}
            for finding in findings
        ],
        "score": score(findings),
        "worst_severity": worst_severity(findings),
    }
