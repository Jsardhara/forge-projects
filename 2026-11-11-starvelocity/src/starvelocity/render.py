"""Text and JSON rendering.

The JSON report is the one a later run consumes, so it carries the provenance of
the measurement (both payloads, both timestamps, who supplied them, the interval)
beside the verdict. A report that says FLAG without saying over what interval is
not reproducible.
"""

from __future__ import annotations

import json

from . import __version__
from .delta import DeltaSet
from .model import Snapshot
from .verdict import Summary


def _rate(value) -> str:
    return "n/a" if value is None else f"{value:+.1f}"


def render_text(summary: Summary, ds: DeltaSet, prior: Snapshot, later: Snapshot,
                timestamp_source: str, quiet: bool = False) -> str:
    lines = [
        f"starvelocity {__version__} -- {ds.common_count} comparable repos, "
        f"{ds.churn_count} churn, interval {ds.interval_hours:.2f} h "
        f"(timestamps: {timestamp_source})",
        f"verdict: {summary.verdict} - score {summary.score}/100 - "
        f"{len(summary.flagged_repos)} repositories flagged - "
        f"gate: {'FAIL' if summary.verdict in ('FLAG', 'WARN') else 'pass'}",
    ]
    if summary.reason:
        lines.append(f"reason: {summary.reason}")

    for finding in summary.findings:
        lines.append(f"  {finding.severity:4s} {finding.code}  {finding.message}")
    if not summary.findings:
        lines.append("  no rule fired on this pair")

    if not quiet:
        lines.append("")
        lines.append(f"{'name':46s} {'prior':>7s} {'later':>7s} {'delta':>7s} "
                     f"{'per day':>9s} {'forks':>7s}")
        for pair in ds.pairs:
            lines.append(
                f"{pair.full_name[:46]:46s} {pair.prior_stars:7d} "
                f"{pair.later_stars:7d} {pair.delta_stars:+7d} "
                f"{pair.stars_per_day:+9.1f} {_rate(pair.delta_forks):>7s}")
        if ds.only_later:
            lines.append(f"  new in the later snapshot: {', '.join(ds.only_later)}")
        if ds.only_prior:
            lines.append(f"  dropped out since the prior one: "
                         f"{', '.join(ds.only_prior)}")
        lines.append(f"  sources: {prior.source} -> {later.source}")
    return "\n".join(lines)


def render_json(summary: Summary, ds: DeltaSet, prior: Snapshot, later: Snapshot,
                timestamp_source: str, prior_at: str, later_at: str) -> str:
    report = {
        "tool": {"name": "starvelocity", "version": __version__},
        "verdict": summary.verdict,
        "score": summary.score,
        "summary": {
            "verdict": summary.verdict,
            "score": summary.score,
            "counts": summary.counts,
            "flagged_repos": list(summary.flagged_repos),
            "reason": summary.reason,
        },
        "pair": {
            "interval_hours": round(ds.interval_hours, 3),
            "common_count": ds.common_count,
            "churn_count": ds.churn_count,
            "only_prior": list(ds.only_prior),
            "only_later": list(ds.only_later),
            "median_delta": ds.median_delta,
            "prior_source": prior.source,
            "later_source": later.source,
            "prior_at": prior_at,
            "later_at": later_at,
            "timestamp_source": timestamp_source,
            "incomplete": {"prior": prior.incomplete, "later": later.incomplete},
            "skipped": {"prior": prior.skipped, "later": later.skipped},
        },
        "findings": [
            {"code": f.code, "severity": f.severity, "repos": list(f.repos),
             "message": f.message}
            for f in summary.findings
        ],
        "deltas": [
            {
                "full_name": p.full_name,
                "prior_stars": p.prior_stars,
                "later_stars": p.later_stars,
                "delta_stars": p.delta_stars,
                "stars_per_day": round(p.stars_per_day, 2),
                "relative_growth": (None if p.relative_growth is None
                                    else round(p.relative_growth, 4)),
                "delta_forks": p.delta_forks,
                "delta_issues": p.delta_issues,
                "fork_conversion": (None if p.fork_conversion is None
                                    else round(p.fork_conversion, 4)),
                "created": p.created,
            }
            for p in ds.pairs
        ],
    }
    return json.dumps(report, indent=2, sort_keys=True)