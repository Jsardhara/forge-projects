"""Pair two snapshots and compute per-repo deltas.

The delta is the whole point of the tool, so the pairing rules are explicit:

* a repo must appear in BOTH snapshots to have a delta — one-sided presence is
  churn, never a delta of zero (a repo that fell out of the top page did not stop
  gaining stars);
* the interval comes from the caller's fetch timestamps and is never inferred, and
  an interval shorter than ``MIN_INTERVAL_HOURS`` does not get extrapolated into a
  per-day rate;
* the result is sorted, so two runs over the same pair print the same report.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from statistics import median

from .model import Snapshot

MIN_INTERVAL_HOURS = 1.0


class PairError(ValueError):
    """The two snapshots cannot be differenced into a measurement."""


@dataclass(frozen=True)
class RepoDelta:
    full_name: str
    prior_stars: int
    later_stars: int
    prior_forks: int | None
    later_forks: int | None
    prior_issues: int | None
    later_issues: int | None
    created: str
    interval_hours: float

    @property
    def delta_stars(self) -> int:
        return self.later_stars - self.prior_stars

    @property
    def delta_forks(self) -> int | None:
        if self.prior_forks is None or self.later_forks is None:
            return None
        return self.later_forks - self.prior_forks

    @property
    def delta_issues(self) -> int | None:
        if self.prior_issues is None or self.later_issues is None:
            return None
        return self.later_issues - self.prior_issues

    @property
    def stars_per_day(self) -> float:
        return self.delta_stars / (self.interval_hours / 24.0)

    @property
    def relative_growth(self) -> float | None:
        """Fraction of the prior star count gained in the interval."""
        if self.prior_stars <= 0:
            return None
        return self.delta_stars / self.prior_stars

    @property
    def fork_conversion(self) -> float | None:
        """Forks gained per star gained: real attention moves forks too."""
        if self.delta_stars <= 0:
            return None
        if self.delta_forks is None:
            return None
        return self.delta_forks / self.delta_stars


@dataclass(frozen=True)
class DeltaSet:
    pairs: tuple[RepoDelta, ...]
    only_prior: tuple[str, ...]
    only_later: tuple[str, ...]
    interval_hours: float

    @property
    def common_count(self) -> int:
        return len(self.pairs)

    @property
    def churn_count(self) -> int:
        return len(self.only_prior) + len(self.only_later)

    @property
    def median_delta(self) -> float | None:
        if not self.pairs:
            return None
        return float(median([p.delta_stars for p in self.pairs]))


def interval_hours(prior_at: datetime, later_at: datetime) -> float:
    """Hours between two fetch timestamps; refuses an unusable interval."""
    seconds = (later_at - prior_at).total_seconds()
    if seconds <= 0:
        raise PairError(
            f"the later snapshot ({later_at.isoformat()}) is not after the prior "
            f"one ({prior_at.isoformat()}); the pair is reversed or identical")
    hours = seconds / 3600.0
    if hours < MIN_INTERVAL_HOURS:
        raise PairError(
            f"interval is {hours:.2f} h, below the {MIN_INTERVAL_HOURS:.1f} h floor; "
            "a rate extrapolated from minutes is noise")
    return hours


def compute_deltas(prior: Snapshot, later: Snapshot,
                   hours: float) -> DeltaSet:
    """Pair the two snapshots by ``full_name`` and difference every common repo."""
    if hours <= 0:
        raise PairError(f"interval is {hours:.2f} h; a delta needs a positive interval")
    if hours < MIN_INTERVAL_HOURS:
        raise PairError(
            f"interval is {hours:.2f} h, below the {MIN_INTERVAL_HOURS:.1f} h floor")

    before = prior.by_name()
    after = later.by_name()

    pairs = []
    for name in sorted(set(before) & set(after)):
        old, new = before[name], after[name]
        if old.stars is None or new.stars is None:
            # An unmeasured star count cannot produce a delta; it is not zero.
            continue
        pairs.append(RepoDelta(
            full_name=name,
            prior_stars=old.stars,
            later_stars=new.stars,
            prior_forks=old.forks,
            later_forks=new.forks,
            prior_issues=old.open_issues,
            later_issues=new.open_issues,
            created=new.created or old.created,
            interval_hours=hours,
        ))

    return DeltaSet(
        pairs=tuple(pairs),
        only_prior=tuple(sorted(set(before) - set(after))),
        only_later=tuple(sorted(set(after) - set(before))),
        interval_hours=hours,
    )