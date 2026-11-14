"""CLI: saved payloads in, a three-state corroboration report out.

Exit codes are the pipeline contract: 0 corroborated, 1 measured but nothing
corroborated, 2 cannot measure (outranks 1). Parse failures are exit 2 with a named
offending payload — never a traceback, never a silent zero.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from typing import Optional, Sequence

from .cluster import cluster_items, dedupe_items
from .model import ParseError, load_payload
from .report import build_report
from .render import render
from .rules import evaluate
from .verdict import assess_cluster, run_exit_code

UTC = dt.timezone.utc


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xconfirm",
        description="Count independent origins behind a story cluster across saved payloads.",
    )
    parser.add_argument("payloads", nargs="*", help="saved payload paths (.json HN/WP, .xml/.rss/.atom feed)")
    parser.add_argument("--run-date", default=None, help="run date YYYY-MM-DD (default: today UTC)")
    parser.add_argument(
        "--max-age-hours",
        type=float,
        default=None,
        help="widen freshness to 'newest item within N hours of now' instead of 'on/after the run date'",
    )
    parser.add_argument(
        "--naive-offset",
        type=int,
        default=None,
        help="minutes east of UTC to read naive timestamps in (e.g. -300 for US Eastern); "
        "required for WordPress payloads that lack date_gmt",
    )
    parser.add_argument("--min-shared", type=int, default=2, help="shared tokens required to link two items")
    parser.add_argument("--min-similarity", type=float, default=0.4, help="Jaccard floor for a link")
    parser.add_argument("--hot-threshold", type=int, default=200, help="points above which a cluster is HOT")
    parser.add_argument("--json", action="store_true", help="emit the full report as JSON")
    parser.add_argument("--quiet", action="store_true", help="suppress the text report")
    return parser


def _cutoff(run_date: dt.date, max_age_hours: Optional[float]) -> dt.datetime:
    if max_age_hours is None:
        return dt.datetime.combine(run_date, dt.time(0, 0), tzinfo=UTC)
    return dt.datetime.now(UTC) - dt.timedelta(hours=max_age_hours)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _parser().parse_args(argv)
    if not args.payloads:
        print("error: no payloads given — xconfirm reads saved payloads, it never fetches")
        return 2

    try:
        run_date = dt.date.fromisoformat(args.run_date) if args.run_date else dt.datetime.now(UTC).date()
    except ValueError:
        print(f"error: --run-date must be YYYY-MM-DD, got {args.run_date!r}")
        return 2

    payloads = []
    for path in args.payloads:
        try:
            payloads.append(load_payload(path, naive_offset_minutes=args.naive_offset))
        except ParseError as exc:
            print(f"error: {exc}")
            return 2

    items, duplicates = dedupe_items(item for payload in payloads for item in payload.items)
    clusters = cluster_items(items, min_shared=args.min_shared, min_similarity=args.min_similarity)
    cutoff = _cutoff(run_date, args.max_age_hours)
    stale_labels = frozenset(payload.label for payload in payloads if payload.is_stale(cutoff))
    verdicts = [
        assess_cluster(cluster, stale_labels, hot_threshold=args.hot_threshold) for cluster in clusters
    ]
    findings = evaluate(payloads, verdicts, cutoff, hot_threshold=args.hot_threshold)
    exit_code = run_exit_code(verdicts)

    report = build_report(
        payloads=payloads,
        verdicts=verdicts,
        clusters=clusters,
        findings=findings,
        run_date=run_date,
        cutoff=cutoff,
        config={
            "min_shared": args.min_shared,
            "min_similarity": args.min_similarity,
            "hot_threshold": args.hot_threshold,
            "naive_offset": args.naive_offset,
            "max_age_hours": args.max_age_hours,
        },
        exit_code=exit_code,
        duplicates=duplicates,
    )

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif not args.quiet:
        print(render(report))
    return exit_code


def entry() -> None:
    sys.exit(main(sys.argv[1:]))


if __name__ == "__main__":
    entry()
