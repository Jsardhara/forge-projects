"""Coverage ledger: how much of the corpus a delta tool could actually measure.

A differ can only difference rows it has seen twice. Every row that first appears
in the later snapshot is invisible to it. This module counts that fraction and
keeps it as a first-class number, so a verdict can never read as "I saw the whole
corpus" when it saw part of it.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Coverage:
    prior_supplied: bool
    total: int
    measurable: object
    unmeasurable: object
    unmeasurable_ratio: object
    unmeasurable_zero_fork: object
    new_names: tuple
    prior_path: object


def compute_coverage(corpus, prior):
    """Compare a corpus against an earlier snapshot of the same query."""
    if prior is None:
        return Coverage(
            prior_supplied=False,
            total=len(corpus),
            measurable=None,
            unmeasurable=None,
            unmeasurable_ratio=None,
            unmeasurable_zero_fork=None,
            new_names=(),
            prior_path=None,
        )

    seen = prior.names()
    new = tuple(sorted(repo.full_name for repo in corpus.repos
                       if repo.full_name not in seen))
    total = len(corpus)
    return Coverage(
        prior_supplied=True,
        total=total,
        measurable=total - len(new),
        unmeasurable=len(new),
        unmeasurable_ratio=len(new) / total if total else None,
        unmeasurable_zero_fork=sum(1 for repo in corpus.repos
                                   if repo.full_name not in seen and repo.forks == 0),
        new_names=new,
        prior_path=prior.source_path,
    )
