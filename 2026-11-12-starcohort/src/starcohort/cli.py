"""Command line entry point.

Exit codes: 0 clear, 1 gate failed, 2 could not measure (2 outranks 1).
"""
import argparse
import os

from . import __version__
from .cohort import build_census
from .coverage import compute_coverage
from .model import ParseError, load_corpus
from .render import render
from .report import build_report
from .rules import RuleParams, evaluate
from .verdict import build_verdict


def build_parser():
    parser = argparse.ArgumentParser(
        prog="starcohort",
        description="Prior-free cohort census of a star-sorted repository payload.")
    parser.add_argument("payload", help="gh api search/repositories JSON to census")
    parser.add_argument("--prior", default=None,
                        help="earlier payload of the SAME query, for the coverage ledger")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--fail-on", choices=("INFO", "WARN", "FLAG"), default="WARN",
                        help="lowest severity that fails the gate (default WARN)")
    parser.add_argument("--min-cohort", type=int, default=5,
                        help="rows a cohort needs before its shape counts (default 5)")
    parser.add_argument("--zero-fork-ratio", type=float, default=0.80)
    parser.add_argument("--span-ratio", type=float, default=0.05)
    parser.add_argument("--coverage-warn", type=float, default=0.40)
    parser.add_argument("--coverage-flag", type=float, default=0.70)
    parser.add_argument("--dominance-ratio", type=float, default=0.50)
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    return parser


def params_from(args):
    return RuleParams(
        min_cohort=args.min_cohort,
        zero_fork_ratio=args.zero_fork_ratio,
        span_ratio=args.span_ratio,
        coverage_warn=args.coverage_warn,
        coverage_flag=args.coverage_flag,
        dominance_ratio=args.dominance_ratio,
    )


def main(argv=None):
    args = build_parser().parse_args(argv)
    params = params_from(args)

    try:
        corpus = load_corpus(args.payload)
        prior = load_corpus(args.prior) if args.prior else None
    except ParseError as exc:
        print("starcohort %s -- could not measure" % __version__)
        print("  %s" % exc)
        return 2

    census = build_census(corpus)
    coverage = compute_coverage(corpus, prior)
    findings = evaluate(census, coverage, params)
    verdict = build_verdict(findings, fail_on=args.fail_on)
    report = build_report(os.path.abspath(args.payload), args.prior, census, coverage,
                          findings, verdict, params)
    print(render(report, args.format))
    return verdict.exit_code
