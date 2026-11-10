"""Parse a `gh api search/repositories` payload into immutable records.

Missing values are kept as ``None`` (unmeasured) rather than as ``0``: a repo
whose star count was not returned must never be scored as an unpopular one.
"""

from __future__ import annotations

from dataclasses import dataclass


class ParseError(ValueError):
    """The payload is not a GitHub search result we can measure."""


def _as_int(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    return None


def _fold(text):
    return " ".join(str(text).lower().split())


@dataclass(frozen=True)
class Repo:
    full_name: str
    name: str
    description: str
    stars: int | None
    forks: int | None
    open_issues: int | None
    created: str
    topics: tuple[str, ...]
    license_spdx: str
    language: str
    owner: str

    @property
    def text(self) -> str:
        """Lower-cased, whitespace-collapsed haystack for term matching."""
        parts = [self.full_name, self.name, self.description, " ".join(self.topics)]
        return _fold(" ".join(parts))


@dataclass(frozen=True)
class Corpus:
    repos: tuple[Repo, ...]
    total_count: int | None
    incomplete: bool
    skipped: int


def repo_from_item(item: dict) -> Repo:
    """Normalise one ``items[]`` entry. Empty strings, never the word 'none'."""
    owner = item.get("owner") or {}
    license_obj = item.get("license") or {}
    topics = item.get("topics") or []
    return Repo(
        full_name=str(item.get("full_name") or ""),
        name=str(item.get("name") or ""),
        description=str(item.get("description") or ""),
        stars=_as_int(item.get("stargazers_count")),
        forks=_as_int(item.get("forks_count")),
        open_issues=_as_int(item.get("open_issues_count")),
        created=str(item.get("created_at") or "")[:10],
        topics=tuple(str(t) for t in topics if str(t)),
        license_spdx=str(license_obj.get("spdx_id") or ""),
        language=str(item.get("language") or ""),
        owner=str(owner.get("login") or ""),
    )


def parse_payload(data: object) -> Corpus:
    """Turn a decoded JSON payload into a ``Corpus``.

    Raises ``ParseError`` when the shape is wrong: a wrong shape must exit
    non-zero, never look like an empty (clean) result.
    """
    if not isinstance(data, dict):
        raise ParseError("payload is not a JSON object")
    items = data.get("items")
    if not isinstance(items, list):
        raise ParseError("payload has no 'items' list (is this a search result?)")

    repos = []
    skipped = 0
    for item in items:
        if not isinstance(item, dict):
            skipped += 1
            continue
        repo = repo_from_item(item)
        if not repo.full_name:
            skipped += 1
            continue
        repos.append(repo)

    total = _as_int(data.get("total_count"))
    incomplete = bool(data.get("incomplete_results"))
    return Corpus(repos=tuple(repos), total_count=total,
                  incomplete=incomplete, skipped=skipped)
