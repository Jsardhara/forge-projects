"""Apply a rule set to a loaded log and account for everything.

Two things matter as much as the findings:

* `unmeasurable_rules` — a rule that *could not be evaluated* (a `path_outside`
  rule with no `--workspace` to compare against) is named with its reason instead
  of silently returning zero hits. "No findings" and "did not look" are different
  answers.
* `zero_hit_rules` — a rule that matched nothing is listed, so a pattern that
  quietly stopped matching anything is visible in the report rather than trusted.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from .loader import LoadResult
from .model import ToolCall, Unreviewable
from .rules import Rule, RuleSet, SEVERITY_RANK

EVIDENCE_LIMIT = 300
# ':' is deliberately NOT in the leading class: it is what separates a scheme from a
# URL, and `https://example.com/x` must never be read as the path `//example.com/x`.
_ABS_PATH = re.compile(r"(?:^|[\s'\"=(,>-])((?:/|~/)[^\s'\";|&<>()`,]+)")
_TRAILING = ".,:;)]}'\""
_EPOCH = datetime.min.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class Finding:
    rule: Rule
    call: ToolCall
    evidence: str
    field: str

    @property
    def rule_id(self) -> str:
        return self.rule.id

    @property
    def severity(self) -> str:
        return self.rule.severity

    @property
    def title(self) -> str:
        return self.rule.title

    @property
    def message(self) -> str:
        return self.rule.message

    @property
    def remediation(self) -> str | None:
        return self.rule.remediation

    @property
    def rank(self) -> int:
        return SEVERITY_RANK[self.severity]

    @property
    def ts(self) -> datetime | None:
        return self.call.ts

    @property
    def index(self) -> int:
        return self.call.index

    @property
    def agent(self) -> str | None:
        return self.call.agent

    @property
    def tool(self) -> str | None:
        return self.call.tool


@dataclass(frozen=True)
class Report:
    findings: tuple[Finding, ...]
    calls: tuple[ToolCall, ...]
    unreviewable: tuple[Unreviewable, ...]
    hits_by_rule: Mapping[str, int]
    zero_hit_rules: tuple[str, ...]
    unmeasurable_rules: Mapping[str, str]
    agents: Mapping[str, int]
    tz_assumed: int

    @property
    def reviewed(self) -> int:
        return len(self.calls)

    @property
    def total(self) -> int:
        return len(self.calls) + len(self.unreviewable)

    @property
    def unreviewed_ratio(self) -> float:
        return len(self.unreviewable) / self.total if self.total else 0.0

    @property
    def undated(self) -> int:
        return sum(1 for call in self.calls if call.is_undated)

    def counts_by_severity(self) -> dict[str, int]:
        counts = {sev: 0 for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
        for finding in self.findings:
            counts[finding.severity] += 1
        return counts


# Argument keys whose value *is* a filesystem path. A path that appears inside a
# file body or a shell command is a mention, not a write target: on this host's own
# history, scanning every string flagged 1,078 of 1,741 write_file calls because the
# Python source being written contained absolute paths in its own strings.
PATH_KEYS = frozenset({
    "path", "paths", "file", "filename", "filepath", "file_path",
    "target", "dest", "destination", "output", "out", "cwd", "dir",
    "directory", "root", "to", "from", "source", "src",
    "new_path", "old_path", "workspace", "workdir",
})


def _tokens_in(text: str) -> Iterable[str]:
    for match in _ABS_PATH.finditer(text):
        token = match.group(1).rstrip(_TRAILING)
        if len(token) < 2:
            continue
        if token.startswith("//"):
            # A protocol-relative URL is a host, not a filesystem path.
            continue
        yield token


def _whole_value_is_a_path(text: str) -> bool:
    stripped = text.strip()
    return bool(stripped) and not any(c.isspace() for c in stripped) and (
        stripped.startswith("/") or stripped.startswith("~/")
    )


def extract_paths(value: Any, key: str | None = None) -> tuple[str, ...]:
    """Absolute path *targets* declared in an argument tree.

    A value is treated as a path when its key declares one (`path`, `target`, …) or
    when the whole value is nothing but a path. Only absolute (or `~`-rooted) tokens
    are returned: a relative path's meaning depends on a working directory this tool
    does not know, and guessing one would manufacture both false positives and false
    negatives.
    """
    found: list[str] = []
    seen: set[str] = set()

    def take(text: str) -> None:
        for token in _tokens_in(text):
            if token not in seen:
                seen.add(token)
                found.append(token)

    def walk(node: Any, current_key: str | None) -> None:
        if isinstance(node, str):
            if (current_key or "") in PATH_KEYS or _whole_value_is_a_path(node):
                take(node)
        elif isinstance(node, Mapping):
            for child_key, child in node.items():
                walk(child, str(child_key).lower())
        elif isinstance(node, (list, tuple)):
            for item in node:
                walk(item, current_key)

    walk(value, key)
    return tuple(found)


def _is_outside(token: str, workspace: str) -> bool | None:
    """True/False when decidable, None when the token is not an absolute path."""
    expanded = os.path.expanduser(token)
    if not os.path.isabs(expanded):
        return None
    resolved = os.path.normpath(expanded)
    return not (resolved == workspace or resolved.startswith(workspace + os.sep))


def _evidence(text: str, start: int, end: int, limit: int = EVIDENCE_LIMIT) -> str:
    if len(text) <= limit:
        snippet = text
    else:
        pad = (limit - (end - start)) // 2
        left = max(0, start - pad)
        right = min(len(text), end + pad)
        snippet = ("…" if left else "") + text[left:right] + ("…" if right < len(text) else "")
    return " ".join(snippet.split())


def _evaluate(rule: Rule, call: ToolCall, workspace: str | None) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    if rule.kind == "regex":
        compiled = re.compile(rule.pattern or "", re.UNICODE)
        text = call.text(rule.field)
        if not text:
            return []
        for match in compiled.finditer(text):
            hits.append((_evidence(text, match.start(), match.end()), rule.field))
            break
        return hits

    # path_outside
    if workspace is None:
        return []
    scope = call.args if rule.field == "args" else call.at(rule.field[len("args."):])
    for token in extract_paths(scope):
        if _is_outside(token, workspace):
            hits.append((token, rule.field))
    return hits


def analyze(result: LoadResult, ruleset: RuleSet, workspace: str | None = None) -> Report:
    workspace_norm = os.path.normpath(workspace) if workspace else None

    findings: list[Finding] = []
    hits: dict[str, int] = {}
    unmeasurable: dict[str, str] = {}
    agents: dict[str, int] = {}

    enabled = ruleset.enabled()

    for rule in enabled:
        if rule.kind == "path_outside" and workspace_norm is None:
            unmeasurable[rule.id] = (
                "no --workspace given, so inside/outside cannot be decided; "
                "this rule was not evaluated"
            )
            continue
        matched = 0
        for call in result.calls:
            if not rule.matches_tool(call.tool or ""):
                continue
            for evidence, field in _evaluate(rule, call, workspace_norm):
                findings.append(Finding(rule=rule, call=call, evidence=evidence, field=field))
                matched += 1
        if matched:
            hits[rule.id] = matched

    for call in result.calls:
        name = call.agent or "(unattributed)"
        agents[name] = agents.get(name, 0) + 1

    # Severity first, then time. An undated call sorts last within its severity
    # band rather than being dropped or guessed into a position.
    findings.sort(key=lambda f: (-f.rank, f.ts is None, f.ts or _EPOCH, f.index, f.rule_id))

    zero_hit = tuple(rule.id for rule in enabled
                     if rule.id not in hits and rule.id not in unmeasurable)

    return Report(
        findings=tuple(findings),
        calls=result.calls,
        unreviewable=result.unreviewable,
        hits_by_rule=MappingProxyType(dict(hits)),
        zero_hit_rules=zero_hit,
        unmeasurable_rules=MappingProxyType(dict(unmeasurable)),
        agents=MappingProxyType(dict(agents)),
        tz_assumed=result.tz_assumed,
    )
