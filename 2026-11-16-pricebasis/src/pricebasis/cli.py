"""Command line: two subcommands, three exit codes, no tracebacks."""

from __future__ import annotations

import argparse
import re
import sys

from .changelog import ChangelogError, append_changelog
from .diff import compare
from .model import SheetError, normalize_row
from .render import (render_json, render_normalize_json, render_normalize_text,
                     render_text)
from .rules import evaluate
from .sheet import FORMATS, load_snapshot
from .verdict import EXIT_CLEAR, EXIT_UNMEASURED, verdict
from .workload import WorkloadError, parse_workload

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pricebasis",
        description="Diff two LLM price sheets without comparing numbers whose bases differ.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    compare_cmd = sub.add_parser("compare", help="diff two saved sheets")
    compare_cmd.add_argument("--old", required=True, help="the earlier sheet")
    compare_cmd.add_argument("--new", required=True, help="the later sheet")
    compare_cmd.add_argument("--sheet-format", default="auto", choices=FORMATS)
    compare_cmd.add_argument("--sheet-name", default=None,
                             help="stamp both sides with one sheet identity")
    compare_cmd.add_argument("--old-fetched-at", default=None)
    compare_cmd.add_argument("--new-fetched-at", default=None)
    compare_cmd.add_argument("--chars-per-token", type=float, default=None,
                             help="required to convert a per-character price")
    compare_cmd.add_argument("--workload", default=None,
                             help="input=N,cached_input=N,cache_write=N,output=N")
    compare_cmd.add_argument("--alias", action="append", default=[],
                             help="old-model=new-model; repeatable")
    compare_cmd.add_argument("--tolerance", type=float, default=1e-9,
                             help="relative change below this is float noise")
    compare_cmd.add_argument("--changelog", default=None, help="append-only JSONL path")
    compare_cmd.add_argument("--date", default=None, help="YYYY-MM-DD for the changelog")
    compare_cmd.add_argument("--format", dest="output_format", default="text",
                             choices=("text", "json"))

    normalize_cmd = sub.add_parser("normalize", help="print one row per model in USD per 1M")
    normalize_cmd.add_argument("--sheet", required=True)
    normalize_cmd.add_argument("--sheet-format", default="auto", choices=FORMATS)
    normalize_cmd.add_argument("--sheet-name", default=None)
    normalize_cmd.add_argument("--chars-per-token", type=float, default=None)
    normalize_cmd.add_argument("--format", dest="output_format", default="text",
                               choices=("text", "json"))
    return parser


def _parse_aliases(pairs) -> dict:
    aliases = {}
    for pair in pairs:
        if "=" not in pair:
            raise WorkloadError(f"alias: {pair!r} is not old-model=new-model")
        previous, _, current = pair.partition("=")
        if not previous.strip() or not current.strip():
            raise WorkloadError(f"alias: {pair!r} is not old-model=new-model")
        aliases[previous.strip()] = current.strip()
    return aliases


def _date_from(fetched_at):
    if fetched_at and _DATE.match(str(fetched_at)):
        return str(fetched_at)[:10]
    return None


def _compare(args) -> int:
    old = load_snapshot(args.old, fmt=args.sheet_format, name=args.sheet_name,
                        fetched_at=args.old_fetched_at,
                        chars_per_token=args.chars_per_token)
    new = load_snapshot(args.new, fmt=args.sheet_format, name=args.sheet_name,
                        fetched_at=args.new_fetched_at,
                        chars_per_token=args.chars_per_token)
    workload = parse_workload(args.workload) if args.workload else None
    result = compare(old, new, workload=workload, tolerance=args.tolerance,
                     chars_per_token=args.chars_per_token,
                     aliases=_parse_aliases(args.alias))
    findings = evaluate(result)
    outcome = verdict(result, findings)

    if args.output_format == "json":
        print(render_json(result, findings, outcome))
    else:
        print(render_text(result, findings, outcome))

    if args.changelog:
        date = args.date or _date_from(result.new_fetched_at)
        if date is None:
            raise SheetError(
                "no date for the changelog: the new sheet carries no fetched_at date, "
                "so pass --date YYYY-MM-DD")
        written = append_changelog(args.changelog, date, result)
        print(f"changelog: {written} appended to {args.changelog}")
    return outcome.exit_code


def _normalize(args) -> int:
    snapshot = load_snapshot(args.sheet, fmt=args.sheet_format, name=args.sheet_name,
                             chars_per_token=args.chars_per_token)
    ratio = args.chars_per_token
    if ratio is None:
        ratio = snapshot.chars_per_token
    rows = [normalize_row(row, ratio) for row in snapshot.rows]
    if args.output_format == "json":
        print(render_normalize_json(snapshot, rows))
    else:
        print(render_normalize_text(snapshot, rows))
    if not rows:
        return EXIT_UNMEASURED
    return EXIT_UNMEASURED if any(row.unmeasured for row in rows) else EXIT_CLEAR


def run(argv) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else EXIT_UNMEASURED
    try:
        if args.command == "compare":
            return _compare(args)
        if args.command == "normalize":
            return _normalize(args)
    except (SheetError, ChangelogError, WorkloadError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_UNMEASURED
    print(f"error: unknown command {args.command!r}", file=sys.stderr)
    return EXIT_UNMEASURED


def main(argv=None) -> int:
    return run(sys.argv[1:] if argv is None else argv)
