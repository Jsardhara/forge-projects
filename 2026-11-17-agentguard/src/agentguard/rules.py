"""Declarative rule loading.

A rule set is the only thing standing between a raw log and a review report, so it
is loaded strictly: unknown keys, unknown severities, unknown rule kinds, unknown
field targets, duplicate ids and uncompilable regexes are all hard errors that name
the offending rule. A misspelled key that silently disabled a rule would produce a
clean report over a dangerous log, which is the exact failure this tool exists to
prevent.
"""

from __future__ import annotations

import fnmatch
import re
import tomllib
from dataclasses import dataclass
from typing import Any, Mapping

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
RULE_KINDS = ("regex", "path_outside")
BASE_FIELDS = ("tool", "agent", "args", "call")

RULE_KEYS = {
    "id", "title", "severity", "kind", "field", "pattern",
    "tool", "message", "remediation", "enabled", "note",
}


class RuleError(Exception):
    """A rule set that cannot be used as written."""


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: str
    kind: str
    field: str
    message: str
    pattern: str | None = None
    tool: str | None = None
    remediation: str | None = None
    enabled: bool = True
    note: str | None = None

    @property
    def rank(self) -> int:
        return SEVERITY_RANK[self.severity]

    def matches_tool(self, name: str) -> bool:
        """True if this rule applies to a tool called `name`.

        `tool` is a comma-separated list of fnmatch globs, so one rule can cover the
        write-shaped half of a tool set (`write_file,patch,edit*`) without becoming a
        regex zoo. No `tool` means the rule applies to every tool.
        """
        if not self.tool:
            return True
        return any(
            fnmatch.fnmatch(name, glob.strip())
            for glob in self.tool.split(",")
            if glob.strip()
        )


def _valid_field(field: str) -> bool:
    return field in BASE_FIELDS or (field.startswith("args.") and len(field) > 5)


def _require_str(entry: Mapping[str, Any], key: str, rule_id: str) -> str:
    value = entry.get(key)
    if not isinstance(value, str) or not value.strip():
        raise RuleError(f"rule {rule_id}: '{key}' must be a non-empty string")
    return value


def _build(entry: Any, seen: set[str]) -> Rule:
    if not isinstance(entry, Mapping):
        raise RuleError("each [[rule]] must be a table")

    rule_id = entry.get("id")
    if not isinstance(rule_id, str) or not rule_id.strip():
        raise RuleError("a rule is missing its 'id'")
    rule_id = rule_id.strip()

    unknown = set(entry) - RULE_KEYS
    if unknown:
        raise RuleError(
            f"rule {rule_id}: unknown key(s) {sorted(unknown)}; "
            f"allowed: {sorted(RULE_KEYS)}"
        )
    if rule_id in seen:
        raise RuleError(f"rule {rule_id}: duplicate id")
    seen.add(rule_id)

    severity = _require_str(entry, "severity", rule_id)
    if severity not in SEVERITIES:
        raise RuleError(
            f"rule {rule_id}: severity {severity!r} is not one of {list(SEVERITIES)}"
        )

    kind = _require_str(entry, "kind", rule_id)
    if kind not in RULE_KINDS:
        raise RuleError(f"rule {rule_id}: kind {kind!r} is not one of {list(RULE_KINDS)}")

    field = _require_str(entry, "field", rule_id)
    if not _valid_field(field):
        raise RuleError(
            f"rule {rule_id}: field {field!r} must be one of {list(BASE_FIELDS)} "
            f"or start with 'args.'"
        )

    pattern = entry.get("pattern")
    if kind == "regex":
        if not isinstance(pattern, str) or not pattern:
            raise RuleError(f"rule {rule_id}: kind 'regex' requires a 'pattern'")
        try:
            re.compile(pattern)
        except re.error as exc:
            raise RuleError(f"rule {rule_id}: pattern does not compile: {exc}") from exc
    elif pattern is not None:
        raise RuleError(
            f"rule {rule_id}: kind 'path_outside' takes no 'pattern' (it is decided by "
            f"the --workspace flag), got {pattern!r}"
        )

    tool = entry.get("tool")
    if tool is not None and not isinstance(tool, str):
        raise RuleError(f"rule {rule_id}: 'tool' must be a glob string")

    enabled = entry.get("enabled", True)
    if not isinstance(enabled, bool):
        raise RuleError(f"rule {rule_id}: 'enabled' must be true or false")

    remediation = entry.get("remediation")
    if remediation is not None and not isinstance(remediation, str):
        raise RuleError(f"rule {rule_id}: 'remediation' must be a string")

    return Rule(
        id=rule_id,
        title=_require_str(entry, "title", rule_id),
        severity=severity,
        kind=kind,
        field=field,
        message=_require_str(entry, "message", rule_id),
        pattern=pattern,
        tool=tool,
        remediation=remediation,
        enabled=enabled,
        note=entry.get("note"),
    )


@dataclass(frozen=True)
class RuleSet:
    rules: tuple[Rule, ...]

    @classmethod
    def loads(cls, text: str) -> "RuleSet":
        try:
            doc = tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            raise RuleError(f"rules TOML does not parse: {exc}") from exc

        entries = doc.get("rule")
        if not isinstance(entries, list) or not entries:
            raise RuleError("rules file has no [[rule]] entries")
        unknown_tables = set(doc) - {"rule"}
        if unknown_tables:
            raise RuleError(
                f"unknown top-level table(s) {sorted(unknown_tables)}; only [[rule]] is read"
            )

        seen: set[str] = set()
        built = tuple(_build(entry, seen) for entry in entries)
        return cls(rules=built)

    @classmethod
    def load(cls, path: str) -> "RuleSet":
        with open(path, "r", encoding="utf-8") as handle:
            return cls.loads(handle.read())

    def ids(self) -> tuple[str, ...]:
        return tuple(rule.id for rule in self.rules)

    def enabled(self) -> tuple[Rule, ...]:
        return tuple(rule for rule in self.rules if rule.enabled)

    def get(self, rule_id: str) -> Rule | None:
        for rule in self.rules:
            if rule.id == rule_id:
                return rule
        return None
