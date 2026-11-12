"""Cohort census: group by creation day and measure the band each cohort occupies.

The cohort key is `created_at` day. That is the whole point of the tool: a row
carries its own birth date, so a cohort is measurable the first time it is seen,
with no prior snapshot and no delta.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CohortStats:
    """One creation day, measured."""

    day: str
    size: int
    core_size: int
    core_ratio: float
    core_min: object
    core_max: object
    core_span: object
    core_median: object
    cohort_span: int
    unmeasured_forks: int
    pinned: bool
    members: tuple


@dataclass(frozen=True)
class Census:
    cohorts: tuple
    undated: tuple
    corpus_size: int
    corpus_min_stars: int
    corpus_max_stars: int
    incomplete_results: bool = False

    @property
    def corpus_span(self):
        return self.corpus_max_stars - self.corpus_min_stars

    def cohort(self, day):
        for stats in self.cohorts:
            if stats.day == day:
                return stats
        return None

    def core(self, stats):
        """The zero-fork members of a cohort, in payload order."""
        return tuple(repo for repo in stats.members if repo.forks == 0)


def _median(values):
    ordered = sorted(values)
    count = len(ordered)
    middle = count // 2
    if count % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def _stats(day, members, corpus_min_stars):
    core = [repo for repo in members if repo.forks == 0]
    stars = sorted(repo.stars for repo in members)
    core_stars = sorted(repo.stars for repo in core)
    core_min = core_stars[0] if core_stars else None
    return CohortStats(
        day=day,
        size=len(members),
        core_size=len(core),
        core_ratio=len(core) / len(members) if members else 0.0,
        core_min=core_min,
        core_max=core_stars[-1] if core_stars else None,
        core_span=(core_stars[-1] - core_stars[0]) if core_stars else None,
        core_median=_median(core_stars) if core_stars else None,
        cohort_span=stars[-1] - stars[0],
        unmeasured_forks=sum(1 for repo in members if repo.forks is None),
        # A cohort sitting on the corpus floor is cut off by the star-sorted
        # page limit: its count is a lower bound, never a population.
        pinned=bool(core_stars) and core_min <= corpus_min_stars,
        members=tuple(members),
    )


def build_census(corpus):
    """Group a corpus by creation day. Rows without a date are reported, not dropped."""
    grouped = {}
    undated = []
    for repo in corpus.repos:
        if repo.created_day is None:
            undated.append(repo)
            continue
        grouped.setdefault(repo.created_day, []).append(repo)

    stars = [repo.stars for repo in corpus.repos]
    corpus_min = min(stars)
    return Census(
        cohorts=tuple(_stats(day, grouped[day], corpus_min) for day in sorted(grouped)),
        undated=tuple(undated),
        corpus_size=len(corpus.repos),
        corpus_min_stars=corpus_min,
        corpus_max_stars=max(stars),
        incomplete_results=corpus.incomplete_results,
    )
