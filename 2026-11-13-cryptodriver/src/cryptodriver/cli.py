"""Command line entry point.

Exit codes are the contract: 0 ATTRIBUTED, 1 NO_STORY, 2 CANNOT_MEASURE. Anything we could
not read exits 2 with a one-line reason -- never a traceback, never a silent pass.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from typing import Optional, Sequence, Tuple

from .attribution import attribute
from .model import ParseError, load_fear_greed, load_feed, load_tape
from .movers import SubjectError, select_movers, select_subject
from .render import render
from .report import build_report
from .rules import evaluate

UTC = dt.timezone.utc

PROG = "cryptodriver"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description=(
            "Attribute a crypto price move to a headline, or say NO_STORY -- with the "
            "matched tokens in the verdict."
        ),
    )
    parser.add_argument("tape", help="CoinGecko /coins/markets JSON payload")
    parser.add_argument(
        "--feed",
        action="append",
        default=[],
        metavar="PATH",
        help="RSS/Atom payload (repeatable)",
    )
    parser.add_argument("--fng", metavar="PATH", help="Fear & Greed JSON (context only)")
    parser.add_argument("--subject", metavar="SYMBOL", help="explain this coin instead of the largest move")
    parser.add_argument("--window-hours", type=float, default=24.0, help="price window (default 24)")
    parser.add_argument(
        "--max-tape-age-hours",
        type=float,
        default=6.0,
        help="refuse a tape older than this (default 6)",
    )
    parser.add_argument("--materiality", type=float, default=5.0, help="material move threshold in percent (default 5)")
    parser.add_argument(
        "--breadth-min",
        type=float,
        default=0.6,
        help="share of the tape that must move with the leader before a macro driver counts (default 0.6)",
    )
    parser.add_argument("--now", metavar="ISO8601", help="reference instant (default: now, UTC)")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def _reference_now(raw: Optional[str]) -> dt.datetime:
    if not raw:
        return dt.datetime.now(UTC)
    text = raw.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    parsed = dt.datetime.fromisoformat(text)
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


def _decide(args) -> Tuple:
    """Load the payloads and reach the verdict. Raises on anything unreadable."""
    tape = load_tape(args.tape)
    feeds = [load_feed(path) for path in args.feed]
    movers = select_movers(tape)
    subject = select_subject(movers, args.subject)
    attr = attribute(
        tape,
        movers,
        subject,
        feeds,
        now=_reference_now(args.now),
        window_hours=args.window_hours,
        max_tape_age_hours=args.max_tape_age_hours,
        breadth_min=args.breadth_min,
    )
    return tape, movers, attr


def _emit(args, tape, movers, attr) -> None:
    findings = evaluate(attr, movers, materiality=args.materiality)
    fear_greed = load_fear_greed(args.fng) if args.fng else None
    if args.format == "json":
        print(
            json.dumps(
                build_report(
                    tape,
                    attr,
                    movers,
                    findings,
                    fear_greed=fear_greed,
                    materiality=args.materiality,
                    window_hours=args.window_hours,
                ),
                indent=2,
            )
        )
        return
    print(render(tape, attr, movers, findings, fear_greed=fear_greed, materiality=args.materiality))


def run(argv: Sequence[str]) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(list(argv))
    except SystemExit as exc:
        return int(exc.code or 0)

    # Validate the CLI's own contract at the boundary: a verdict without a feed would be an
    # assumption wearing a verdict's clothes.
    if not args.feed:
        print(
            f"{PROG}: no feed supplied -- pass at least one RSS/Atom payload with --feed",
            file=sys.stderr,
        )
        return 2

    try:
        tape, movers, attr = _decide(args)
    except (OSError, ParseError, SubjectError, ValueError) as exc:
        print(f"{PROG}: {exc}", file=sys.stderr)
        return 2

    _emit(args, tape, movers, attr)
    return attr.exit_code


def main(argv: Optional[Sequence[str]] = None) -> int:
    return run(sys.argv[1:] if argv is None else argv)
