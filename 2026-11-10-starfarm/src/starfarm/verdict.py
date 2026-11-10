"""Turn fired rules into per-repository verdicts.

The verdict is **severity-dominant**: a repository earns the worst single
severity among its fired rules. The score is a capped magnitude that exists
only to order the report and feed a gate -- it never promotes a verdict,
because stacking three warnings is not the same evidence as one flag.
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import Corpus, Repo
from .rules import (MIN_CLUSTER, MIN_COLLISION, Hit, corpus_hits,  # noqa: F401
                    repo_hits)

SEVERITY_RANK = {"clean": 0, "info": 1, "warn": 2, "flag": 3}
SEVERITY_WEIGHT = {"info": 5, "warn": 20, "flag": 45}
MAX_SCORE = 100


def worst(hits) -> str:
    """The single worst severity among hits; 'clean' when there are none."""
    severity = "clean"
    for hit in hits:
        if SEVERITY_RANK[hit.severity] > SEVERITY_RANK[severity]:
            severity = hit.severity
    return severity


def should_fail(severity: str, threshold: str) -> bool:
    """Explicit rank comparison -- no inverted predicate, no silent pass."""
    for value in (severity, threshold):
        if value not in SEVERITY_RANK:
            raise ValueError("unknown severity %r" % (value,))
    return SEVERITY_RANK[severity] >= SEVERITY_RANK[threshold]


@dataclass(frozen=True)
class Finding:
    repo: str
    severity: str
    score: int
    hits: tuple[Hit, ...]
    stars: int | None
    created: str

    @property
    def codes(self) -> tuple[str, ...]:
        return tuple(hit.code for hit in self.hits)

    @classmethod
    def for_repo(cls, repo: Repo, hits) -> "Finding":
        hits = tuple(hits)
        score = min(MAX_SCORE,
                    sum(SEVERITY_WEIGHT[h.severity] for h in hits))
        return cls(repo=repo.full_name, severity=worst(hits), score=score,
                   hits=hits, stars=repo.stars, created=repo.created)


class Findings(list):
    """A list of findings that also carries the reasons it could not measure."""

    def __init__(self, items=(), unmeasured=()):
        super().__init__(items)
        self.unmeasured = tuple(unmeasured)

    @property
    def counts(self) -> dict:
        counts = {"flag": 0, "warn": 0, "info": 0, "clean": 0}
        for finding in self:
            counts[finding.severity] += 1
        return counts

    @property
    def overall(self) -> str:
        return worst([hit for finding in self for hit in finding.hits])


def aggregate(corpus: Corpus, min_collision: int = MIN_COLLISION,
              min_cluster: int = MIN_CLUSTER) -> Findings:
    """Score every repository, attaching corpus-level evidence to its members."""
    corpus_found, unmeasured = corpus_hits(corpus, min_collision, min_cluster)

    by_repo: dict[str, list[Hit]] = {}
    for hit in corpus_found:
        for name in hit.repos:
            by_repo.setdefault(name, []).append(hit)

    findings = [
        Finding.for_repo(repo, repo_hits(repo) + tuple(by_repo.get(repo.full_name, ())))
        for repo in corpus.repos
    ]
    findings.sort(key=lambda f: (-SEVERITY_RANK[f.severity], -f.score,
                                 -(f.stars if f.stars is not None else -1),
                                 f.repo))
    return Findings(findings, unmeasured)
