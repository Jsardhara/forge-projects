"""Command line: two saved payloads in, a verdict and an exit code out.

Exit codes are the contract a CI gate binds to:
  0  all clear
  1  gate failed (a finding at or above --fail-on)
  2  could not measure -- unreadable payload, unstated timestamp, unusable
     interval, or too little overlap to difference. 2 outranks 1: a run that
     measured nothing must never be reported as a run that measured something
     and found it clean.
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .delta import PairError, compute_deltas, interval_hours
from .model import ParseError, TimestampError, load_snapshot, parse_timestamp
from .render import render_json, render_text
from .rules import DEFAULT_PARAMS, evaluate
from .verdict import assess, exit_code, unmeasured

EPILOG = """\
exit codes: 0 clear / 1 gate failed / 2 could not measure (2 outranks 1)

example:
  starvelocity prior.json later.json \\
      --old-at 2026-11-10T05:36:00Z --new-at 2026-11-11T05:36:00Z
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="starvelocity",
        description="Delta a GitHub star result set between two saved payloads.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("old", help="earlier gh api search/repositories payload")
    parser.add_argument("new", help="later gh api search/repositories payload")
    parser.add_argument("--old-at", dest="old_at", default=None,
                        help="fetch time of the earlier payload (ISO-8601, e.g. "
                             "2026-11-10T05:36:00Z). Required: an interval is "
                             "never guessed from file mtimes.")
    parser.add_argument("--new-at", dest="new_at", default=None,
                        help="fetch time of the later payload (ISO-8601).")
    parser.add_argument("--format", choices=("text", "json"), default="text",
                        help="report format (default: text)")
    parser.add_argument("--fail-on", dest="fail_on", default="flag",
                        choices=("flag", "warn", "info", "never"),
                        help="exit 1 at or above this severity (default: flag)")
    parser.add_argument("--min-common", dest="min_common", type=int, default=None,
                        help=f"repositories that must appear in both snapshots "
                             f"(default: {DEFAULT_PARAMS.min_common})")
    parser.add_argument("--quiet", action="store_true",
                        help="verdict and findings only, no per-repo table")
    parser.add_argument("--version", action="version",
                        version=f"starvelocity {__version__}")
    return parser


def _measure(args):
    """Open both payloads and difference them; raises the format exceptions."""
    if not args.old_at or not args.new_at:
        missing = [flag for flag, value in (("--old-at", args.old_at),
                                            ("--new-at", args.new_at)) if not value]
        raise TimestampError(
            f"{' and '.join(missing)} not given: the fetch timestamps are part of "
            "the measurement, and guessing them from file mtimes would fabricate "
            "the interval")
    prior_at = parse_timestamp(args.old_at)
    later_at = parse_timestamp(args.new_at)
    hours = interval_hours(prior_at, later_at)

    prior = load_snapshot(args.old)
    later = load_snapshot(args.new)
    ds = compute_deltas(prior, later, hours)
    return prior, later, ds


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    params = DEFAULT_PARAMS
    if args.min_common is not None:
        params = DEFAULT_PARAMS.__class__(**{**DEFAULT_PARAMS.__dict__,
                                             "min_common": args.min_common})
    try:
        prior, later, ds = _measure(args)
        if ds.common_count < params.min_common:
            raise PairError(
                f"only {ds.common_count} repositories appear in both snapshots "
                f"(need {params.min_common}): too little overlap to difference, "
                f"usually a re-queried window rather than a movement")
        findings = evaluate(prior, later, ds, params)
    except (ParseError, TimestampError, PairError) as exc:
        summary = unmeasured(str(exc))
        print(f"UNMEASURED: {exc}", file=sys.stderr)
        return exit_code(summary, args.fail_on)

    summary = assess(findings)
    if args.format == "json":
        print(render_json(summary, ds, prior, later, "cli",
                          args.old_at, args.new_at))
    else:
        print(render_text(summary, ds, prior, later, "cli", quiet=args.quiet))
    return exit_code(summary, args.fail_on)