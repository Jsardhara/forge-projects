"""Command line: `python3 -m starfarm classify <payload.json>`.

Exit codes: 0 nothing at/above the threshold, 1 at/above the threshold,
2 could not measure (bad path, bad JSON, wrong shape, corpus too small).
Exit 2 is never a pass.
"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .model import ParseError, parse_payload
from .render import render_json, render_text
from .rules import MIN_CLUSTER, MIN_COLLISION, MIN_CORPUS
from .verdict import aggregate, should_fail

USAGE = """usage: starfarm classify PATH [--json] [--top N] [--fail-on LEVEL]

  PATH           a saved `gh api search/repositories` JSON payload
  --json         emit the machine-readable report instead of the table
  --top N        show only the first N findings (summary counts stay complete)
  --fail-on      flag (default) | warn | info
  --min-collision  repositories sharing one exact star count to call it a
                   collision (default %d)
  --min-cluster    repositories created on one day to call it a cluster
                   (default %d)
  --version      print the version and exit

exit 0 = nothing at/above threshold, 1 = at/above, 2 = could not measure
""" % (MIN_COLLISION, MIN_CLUSTER)


def _parser():
    parser = argparse.ArgumentParser(prog="starfarm", add_help=True)
    parser.add_argument("--version", action="store_true")
    sub = parser.add_subparsers(dest="command")

    classify = sub.add_parser("classify", help="classify one saved payload")
    classify.add_argument("path")
    classify.add_argument("--json", action="store_true", dest="as_json")
    classify.add_argument("--top", type=int, default=None)
    classify.add_argument("--fail-on", default="flag",
                          choices=("flag", "warn", "info"))
    classify.add_argument("--min-collision", type=int, default=MIN_COLLISION)
    classify.add_argument("--min-cluster", type=int, default=MIN_CLUSTER)
    return parser


class LoadError(Exception):
    """A payload that could not be read, decoded or parsed."""


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise LoadError("cannot read %s: %s" % (path, exc))
    except ValueError as exc:
        raise LoadError("%s is not valid JSON: %s" % (path, exc))
    try:
        return parse_payload(data)
    except ParseError as exc:
        raise LoadError("%s: %s" % (path, exc))


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        sys.stdout.write(USAGE)
        return 2

    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:          # argparse already printed the reason
        return int(exc.code) if exc.code else 2

    if getattr(args, "version", False):
        print("starfarm %s" % __version__)
        return 0

    if args.command != "classify":
        sys.stdout.write(USAGE)
        return 2

    if args.top is not None and args.top < 1:
        print("starfarm: --top must be at least 1")
        return 2

    try:
        corpus = _load(args.path)
    except LoadError as exc:
        print("starfarm: %s" % exc)
        return 2

    findings = aggregate(corpus, min_collision=args.min_collision,
                         min_cluster=args.min_cluster)

    if len(corpus.repos) < MIN_CORPUS:
        reasons = findings.unmeasured or (
            "corpus too small to measure",)
        if args.as_json:
            print(json.dumps(render_json(args.path, corpus, findings,
                                         args.fail_on, args.top), indent=2))
        else:
            print("starfarm: UNMEASURED - %s" % "; ".join(reasons))
        return 2

    if args.as_json:
        print(json.dumps(render_json(args.path, corpus, findings,
                                     args.fail_on, args.top), indent=2))
    else:
        print(render_text(args.path, corpus, findings, args.fail_on, args.top))

    return 1 if should_fail(findings.overall, args.fail_on) else 0
