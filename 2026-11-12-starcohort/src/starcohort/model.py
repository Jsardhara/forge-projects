"""Payload model.

A payload that cannot be censused raises `ParseError`. It is never degraded into
an empty or partial corpus, because a silent zero looks exactly like a clean
result -- the failure mode this tool exists to make visible.
"""
import json
import re
from dataclasses import dataclass

_DAY = re.compile(r"^(\d{4}-\d{2}-\d{2})")


class ParseError(ValueError):
    """The payload is not a usable `gh api search/repositories` result."""


@dataclass(frozen=True)
class Repo:
    """One repository row. A missing count stays `None`; it is never coerced to 0."""

    full_name: str
    stars: int
    forks: object
    issues: object
    created_at: str
    created_day: object


@dataclass(frozen=True)
class Corpus:
    repos: tuple
    total_count: int
    incomplete_results: bool
    source_path: str

    def __len__(self):
        return len(self.repos)

    def names(self):
        return frozenset(repo.full_name for repo in self.repos)


def _count(item, key, required, where):
    """Read an integer count. Absent optional counts stay None, never 0."""
    if key not in item or item[key] is None:
        if required:
            raise ParseError("%s: missing required field %r" % (where, key))
        return None
    value = item[key]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ParseError("%s: %r must be an integer, got %r" % (where, key, value))
    if value < 0:
        raise ParseError("%s: %r must not be negative, got %d" % (where, key, value))
    return value


def _repo(item, index):
    where = "items[%d]" % index
    if not isinstance(item, dict):
        raise ParseError("%s: not an object" % where)
    name = item.get("full_name")
    if not isinstance(name, str) or not name.strip():
        raise ParseError("%s: missing or empty full_name" % where)
    created = item.get("created_at")
    if not isinstance(created, str):
        raise ParseError("%s (%s): created_at must be a string" % (where, name))
    match = _DAY.match(created.strip())
    return Repo(
        full_name=name.strip(),
        stars=_count(item, "stargazers_count", True, where),
        forks=_count(item, "forks_count", False, where),
        issues=_count(item, "open_issues_count", False, where),
        created_at=created,
        created_day=match.group(1) if match else None,
    )


def parse_payload(doc, source_path="<memory>"):
    """Turn a decoded payload into an immutable `Corpus`."""
    if not isinstance(doc, dict):
        raise ParseError("%s: payload is not an object" % source_path)
    items = doc.get("items")
    if not isinstance(items, list):
        raise ParseError("%s: no 'items' list -- this is not a search result" % source_path)
    if not items:
        raise ParseError("%s: payload contains zero items, nothing to census" % source_path)

    repos = tuple(_repo(item, i) for i, item in enumerate(items))
    seen = set()
    for repo in repos:
        if repo.full_name in seen:
            raise ParseError("%s: duplicate row for %r" % (source_path, repo.full_name))
        seen.add(repo.full_name)

    total = doc.get("total_count")
    return Corpus(
        repos=repos,
        total_count=total if isinstance(total, int) else len(repos),
        incomplete_results=bool(doc.get("incomplete_results", False)),
        source_path=source_path,
    )


def load_corpus(path):
    """Read and parse a payload from disk. Any I/O or JSON problem is a ParseError."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            doc = json.load(handle)
    except OSError as exc:
        raise ParseError("cannot read %s: %s" % (path, exc)) from exc
    except ValueError as exc:
        raise ParseError("%s: not valid JSON (%s)" % (path, exc)) from exc
    return parse_payload(doc, source_path=path)
