"""Command line.

Every failure path returns an exit code and a message; nothing here raises a
traceback at the operator. A crash in an audit tool is indistinguishable from a
passing audit to whatever called it.
"""

from __future__ import annotations

import argparse
import io
import sys
from datetime import datetime, timezone
from importlib.resources import files
from typing import Sequence

from .analyze import analyze
from .loader import load_jsonl
from .render import RENDERERS
from .rules import RuleError, RuleSet
from .verdict import EXIT_UNMEASURED, decide

FORMATS = tuple(RENDERERS)


class CliError(Exception):
    """A usage or input error the operator can fix."""


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):  # noqa: D401 - argparse contract
        raise CliError(message)


def bundled_rules() -> RuleSet:
    resource = files("agentguard").joinpath("default_rules.toml")
    return RuleSet.loads(resource.read_text(encoding="utf-8"))


def _build_parser() -> _Parser:
    parser = _Parser(
        prog="agentguard",
        description="Audit an agent tool-call log against a declarative rule set.",
        add_help=True,
    )
    sub = parser.add_subparsers(dest="command")

    audit = sub.add_parser("audit", help="audit a JSONL tool-call log")
    audit.add_argument("log", help="path to a JSONL tool-call log")
    audit.add_argument("--rules", help="path to a rules.toml (default: bundled set)")
    audit.add_argument("--workspace", help="the directory the agent was allowed to write in")
    audit.add_argument("--format", default="markdown", choices=FORMATS,
                       help="output format (default: markdown)")
    audit.add_argument("--fail-on", default="CRITICAL",
                       help="lowest severity that fails the run: CRITICAL|HIGH|MEDIUM|LOW|NONE")
    audit.add_argument("--max-unreviewed", default="0.2",
                       help="fraction of unreadable lines tolerated before INCOMPLETE (default 0.2)")
    audit.add_argument("--out", help="write the report here instead of stdout")

    rules = sub.add_parser("rules", help="list the rules that would be applied")
    rules.add_argument("--rules", help="path to a rules.toml (default: bundled set)")
    return parser


def _resolve_rules(path: str | None) -> tuple[RuleSet, str]:
    if path:
        return RuleSet.load(path), path
    return bundled_rules(), f"bundled:{files('agentguard').joinpath('default_rules.toml')}"


def _cmd_rules(args: argparse.Namespace) -> int:
    try:
        rule_set, source = _resolve_rules(args.rules)
    except FileNotFoundError as exc:
        print(f"agentguard: rules file not found: {exc.filename}", file=sys.stderr)
        return EXIT_UNMEASURED
    except RuleError as exc:
        print(f"agentguard: unusable rules file: {exc}", file=sys.stderr)
        return EXIT_UNMEASURED

    print(f"# {len(rule_set.rules)} rule(s) from {source}")
    for rule in rule_set.rules:
        state = "" if rule.enabled else "  (disabled)"
        print(f"{rule.id:<8} {rule.severity:<9} {rule.kind:<13} {rule.title}{state}")
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    try:
        max_unreviewed = float(args.max_unreviewed)
    except ValueError:
        print(f"agentguard: --max-unreviewed must be a number, got {args.max_unreviewed!r}",
              file=sys.stderr)
        return EXIT_UNMEASURED
    if not 0.0 <= max_unreviewed <= 1.0:
        print("agentguard: --max-unreviewed must be between 0.0 and 1.0", file=sys.stderr)
        return EXIT_UNMEASURED

    try:
        rule_set, rules_source = _resolve_rules(args.rules)
    except FileNotFoundError as exc:
        print(f"agentguard: rules file not found: {exc.filename}", file=sys.stderr)
        return EXIT_UNMEASURED
    except RuleError as exc:
        print(f"agentguard: unusable rules file: {exc}", file=sys.stderr)
        return EXIT_UNMEASURED

    try:
        loaded = load_jsonl(args.log)
    except FileNotFoundError:
        print(f"agentguard: log file not found: {args.log}", file=sys.stderr)
        return EXIT_UNMEASURED
    except IsADirectoryError:
        print(f"agentguard: log path is a directory, not a file: {args.log}", file=sys.stderr)
        return EXIT_UNMEASURED
    except OSError as exc:
        print(f"agentguard: cannot read {args.log}: {exc.strerror or exc}", file=sys.stderr)
        return EXIT_UNMEASURED

    report = analyze(loaded, rule_set, workspace=args.workspace)

    try:
        verdict = decide(report, fail_on=args.fail_on.upper(), max_unreviewed=max_unreviewed)
    except ValueError as exc:
        print(f"agentguard: {exc}", file=sys.stderr)
        return EXIT_UNMEASURED

    meta = {
        "log": args.log,
        "rules": rules_source,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "workspace": args.workspace,
        "fail_on": args.fail_on.upper(),
    }
    body = RENDERERS[args.format](report, verdict, meta)

    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(body)
        except OSError as exc:
            print(f"agentguard: cannot write {args.out}: {exc.strerror or exc}", file=sys.stderr)
            return EXIT_UNMEASURED
        print(f"agentguard: {verdict.name} (exit {verdict.code}) — report written to {args.out}",
              file=sys.stderr if verdict.code else sys.stdout)
    else:
        try:
            sys.stdout.write(body)
            sys.stdout.flush()
        except BrokenPipeError:
            # `agentguard ... | head` closes the pipe early. That is the reader's
            # choice, not an audit failure: report the verdict, not a traceback.
            return verdict.code

    return verdict.code


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()

    if not argv:
        parser.print_usage(sys.stderr)
        print("agentguard: a command is required (audit | rules)", file=sys.stderr)
        return EXIT_UNMEASURED

    try:
        args = parser.parse_args(argv)
    except CliError as exc:
        parser.print_usage(sys.stderr)
        print(f"agentguard: {exc}", file=sys.stderr)
        return EXIT_UNMEASURED
    except SystemExit as exc:  # --help
        return int(exc.code or 0)

    if args.command == "audit":
        return _cmd_audit(args)
    if args.command == "rules":
        return _cmd_rules(args)

    print(f"agentguard: unknown command {args.command!r} (audit | rules)", file=sys.stderr)
    return EXIT_UNMEASURED


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
