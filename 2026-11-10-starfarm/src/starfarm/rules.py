"""The rules, each named, each firing with its own evidence.

Corpus rules answer a question no single repository can: is the shape of the
result set something adoption produces? Per-repository rules answer what this
repository is selling.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from .model import Corpus, Repo
from .vocab import ABUSE_TERMS, ACTIVATION_TERMS, BRAND_TERMS

STAR_FLOOR = 400          # below this, high-star semantics do not apply
MIN_COLLISION = 6         # repos at one exact star count
MIN_CLUSTER = 8           # repos created on one day
MIN_CORPUS = 10           # below this, corpus rules are UNMEASURED
BAND_FLOOR = 100          # bottom of the "organic tail" band


@dataclass(frozen=True)
class Hit:
    code: str
    severity: str                 # "info" | "warn" | "flag"
    message: str
    evidence: tuple[str, ...] = ()
    repos: tuple[str, ...] = ()


def matched_terms(text: str, terms) -> tuple[str, ...]:
    """Whole-word / whole-phrase matches, longest term first, no duplicates."""
    found = []
    for term in sorted(terms, key=len, reverse=True):
        if re.search(r"\b" + re.escape(term) + r"\b", text):
            found.append(term)
    return tuple(found)


def repo_hits(repo: Repo) -> tuple[Hit, ...]:
    hits = []

    brand = matched_terms(repo.text, BRAND_TERMS)
    if brand:
        in_slug = bool(matched_terms(repo.full_name.lower(), BRAND_TERMS))
        hits.append(Hit(
            code="SF-010",
            severity="warn" if in_slug else "info",
            message=("commercial software brand in the repository name"
                     if in_slug else
                     "commercial software brand named only in the description"),
            evidence=brand,
        ))

    activation = matched_terms(repo.text, ACTIVATION_TERMS)
    if activation:
        hits.append(Hit(code="SF-011", severity="warn",
                        message="distribution-page phrasing (unlocked, not licensed)",
                        evidence=activation))

    abuse = matched_terms(repo.text, ABUSE_TERMS)
    if abuse:
        hits.append(Hit(code="SF-012", severity="flag",
                        message="credential or hardware-abuse tooling advertised",
                        evidence=abuse))

    if (repo.stars is not None and repo.forks is not None
            and repo.stars >= STAR_FLOOR and repo.forks == 0
            and repo.open_issues == 0):
        hits.append(Hit(code="SF-013", severity="warn",
                        message="%d stars with zero forks and zero issues"
                                % repo.stars,
                        evidence=("stars=%d" % repo.stars, "forks=0",
                                  "open_issues=0")))

    if not repo.description.strip() and not repo.topics:
        hits.append(Hit(code="SF-014", severity="info",
                        message="no description and no topics: nothing to read"))
    return tuple(hits)


def _star_groups(corpus: Corpus, min_collision: int):
    counts = Counter(r.stars for r in corpus.repos if r.stars is not None)
    groups = [(value, n) for value, n in counts.items() if n >= min_collision]
    return sorted(groups, key=lambda pair: (-pair[1], -pair[0]))


def corpus_hits(corpus: Corpus, min_collision: int = MIN_COLLISION,
                min_cluster: int = MIN_CLUSTER):
    """Return (hits, unmeasured_reasons).

    ``unmeasured_reasons`` is non-empty when the corpus is too small for the
    distribution rules to mean anything; the caller must not read that as clean.
    """
    total = len(corpus.repos)
    if total < MIN_CORPUS:
        return (), ("corpus has %d repositories, fewer than the %d needed for "
                    "star-band rules" % (total, MIN_CORPUS),)

    hits = []

    for value, n in _star_groups(corpus, min_collision):
        members = [r for r in corpus.repos if r.stars == value]
        hits.append(Hit(
            code="SF-001",
            severity="warn",
            message="%d repositories share exactly %d stars" % (n, value),
            evidence=("stars=%d" % value, "count=%d" % n),
            repos=tuple(sorted(r.full_name for r in members)),
        ))

        low = min(BAND_FLOOR, value)
        band = [r for r in corpus.repos
                if r.stars is not None and low <= r.stars < value]
        if not band:
            hits.append(Hit(
                code="SF-002",
                severity="flag",
                message=("0 repositories between %d and %d stars below a "
                         "%d-star collision of %d" % (low, value - 1, value, n)),
                evidence=("band=%d..%d" % (low, value - 1), "band_count=0"),
                repos=tuple(sorted(r.full_name for r in members)),
            ))

        # The creation-date signal only means something INSIDE a star
        # collision. A search window is a handful of days wide, so plenty of
        # honest repositories share a creation day; a collision group that
        # also shares one day is the thing adoption does not produce.
        days = Counter(r.created for r in members if r.created)
        if days:
            day, count = max(days.items(), key=lambda pair: (pair[1], pair[0]))
            if count >= min_cluster:
                hits.append(Hit(
                    code="SF-003",
                    severity="warn",
                    message=("%d of the %d repositories at %d stars were "
                             "created on %s" % (count, n, value, day)),
                    evidence=("day=%s" % day, "count=%d" % count),
                    repos=tuple(sorted(r.full_name for r in members
                                       if r.created == day)),
                ))
    return tuple(hits), ()
