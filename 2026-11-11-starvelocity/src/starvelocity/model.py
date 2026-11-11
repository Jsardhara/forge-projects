"""Parse a saved `gh api search/repositories` payload into immutable records.

An absent measurement stays ``None``. A repo whose star count was not returned must
never be scored as an unpopular one, and a payload of the wrong shape must raise —
a truncated download or a rate-limit body that reads as an empty corpus is the
quietest way for a measurement tool to lie.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

TIMESTAMP_FORMATS = ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z",
                     "%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M%z")


class ParseError(ValueError):
    """The payload is not a GitHub search result we can measure."""


class TimestampError(ValueError):
    """A fetch timestamp that cannot establish an interval."""


def _as_int(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    return None


@dataclass(frozen=True)
class RepoState:
    full_name: str
    stars: int | None
    forks: int | None
    open_issues: int | None
    created: str
    description: str
    topics: tuple[str, ...]
    license_spdx: str
    owner: str


@dataclass(frozen=True)
class Snapshot:
    repos: tuple[RepoState, ...]
    total_count: int | None
    incomplete: bool
    skipped: int
    source: str

    def by_name(self) -> dict[str, RepoState]:
        return {repo.full_name: repo for repo in self.repos}


def repo_from_item(item: dict) -> RepoState:
    """Normalise one ``items[]`` entry. Missing stays ``None``, never ``0``."""
    owner = item.get("owner") or {}
    license_obj = item.get("license") or {}
    topics = item.get("topics") or []
    return RepoState(
        full_name=str(item.get("full_name") or ""),
        stars=_as_int(item.get("stargazers_count")),
        forks=_as_int(item.get("forks_count")),
        open_issues=_as_int(item.get("open_issues_count")),
        created=str(item.get("created_at") or "")[:10],
        description=str(item.get("description") or ""),
        topics=tuple(str(t) for t in topics if str(t)),
        license_spdx=str(license_obj.get("spdx_id") or ""),
        owner=str(owner.get("login") or ""),
    )


def parse_payload(data: object, source: str = "") -> Snapshot:
    """Turn a decoded JSON payload into a ``Snapshot``."""
    if not isinstance(data, dict):
        raise ParseError(f"{_where(source)}payload is not a JSON object")
    items = data.get("items")
    if not isinstance(items, list):
        raise ParseError(
            f"{_where(source)}payload has no 'items' list "
            "(is this really a search result?)")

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

    return Snapshot(repos=tuple(repos),
                    total_count=_as_int(data.get("total_count")),
                    incomplete=bool(data.get("incomplete_results")),
                    skipped=skipped,
                    source=source)


def _where(source: str) -> str:
    return f"{source}: " if source else ""


def load_snapshot(path: str) -> Snapshot:
    """Read and parse one payload file, mapping I/O and JSON faults to ParseError."""
    import json

    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise ParseError(f"{path}: cannot read payload ({exc.strerror})") from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ParseError(f"{path}: not valid JSON ({exc})") from exc
    return parse_payload(data, source=path)


def parse_timestamp(text: str) -> datetime:
    """Parse an ISO-8601 fetch timestamp, always returned timezone-aware UTC.

    A bare date is refused: it cannot establish an interval, and guessing midnight
    would shift every per-day figure by up to 24 hours without saying so.
    """
    raw = (text or "").strip()
    if not raw:
        raise TimestampError("empty timestamp")
    for pattern in TIMESTAMP_FORMATS:
        try:
            parsed = datetime.strptime(raw, pattern)
        except ValueError:
            continue
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TimestampError(
            f"{raw!r} is not an ISO-8601 fetch timestamp "
            "(expected e.g. 2026-11-11T05:36:00Z)") from exc
    if parsed.tzinfo is None:
        raise TimestampError(f"{raw!r} carries no timezone offset")
    return parsed.astimezone(timezone.utc)