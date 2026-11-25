"""Machine-readable report, for a downstream agent that would otherwise re-type the hours."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from . import measure, model, verdict


def _stamp(value: Optional[datetime]) -> Optional[str]:
    return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value is not None else None


def _item_payload(item: measure.Item) -> dict:
    return {
        "uid": item.uid,
        "summary": item.summary,
        "state": item.state,
        "stage": item.stage,
        "due": _stamp(item.due),
        "due_date": item.due_date.isoformat() if item.due_date else None,
        "hours": None if item.hours is None else round(item.hours, 3),
        "clock_source": item.clock_source,
        "reason": item.reason,
    }


def as_dict(
    path: str,
    calendar: model.Calendar,
    measured: measure.MeasureResult,
    findings,
    summary: verdict.Summary,
    stale: bool,
    now,
    window_hours: float,
    exit_code: int,
    version: str,
    freshness: Optional[measure.FeedFreshness] = None,
) -> dict:
    return {
        "tool": "deadline",
        "version": version,
        "run_at": _stamp(now),
        "window_hours": window_hours,
        "feed": {
            "path": path,
            "events": len(calendar.events),
            "newest_dtstamp": _stamp(calendar.newest_dtstamp),
            "fetched_at": _stamp(freshness.fetched_at) if freshness else "unknown",
            "freshness_source": freshness.source if freshness else measure.FETCH_NONE,
            "fetch_age_hours": (round(freshness.hours_old, 2)
                                if freshness and freshness.hours_old is not None else None),
            "stale": stale,
        },
        "items": [_item_payload(item) for item in measured.items],
        "findings": [
            {"code": f.code, "severity": f.severity, "message": f.message, "uid": f.uid}
            for f in findings
        ],
        "warnings": list(measured.warnings),
        "verdict": {
            "severity": summary.severity,
            "score": summary.score,
            "flags": summary.flags,
            "warns": summary.warns,
            "infos": summary.infos,
            "items": summary.items,
            "measured": summary.measured,
            "unverified": summary.unverified,
            "unmeasurable": summary.unmeasurable,
            "inside_window": summary.inside_window,
            "overdue": summary.overdue,
            "exit_code": exit_code,
        },
    }
