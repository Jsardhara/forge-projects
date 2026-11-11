"""The five measurement rules.

Rules are independent signals and MAY co-fire on one repository: SV-001 says four
projects moved by the same amount, SV-002 says this one gained 300 stars without
gaining a single fork. Both are true of the same repo and each is weaker alone. The
summary therefore counts *repositories*, not findings, so corroboration never looks
like inflation.

SV-003 exists because SV-001 has a known blind spot: a farmer who staggers the
counts (773, 774, 775 from different starting points) produces no matching deltas.
SV-003 measures the convergence of the counts themselves, which staggering cannot
avoid.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median

from .delta import DeltaSet, RepoDelta
from .model import Snapshot

FLAG = "FLAG"
WARN = "WARN"
INFO = "INFO"

SEVERITY_RANK = {"CLEAR": 0, INFO: 1, WARN: 2, FLAG: 3, "UNMEASURED": 4}

#: A zero-delta window is meaningless, so the spread window has an absolute floor;
#: the ratio term lets a fast-moving population (deltas in the thousands) be judged
#: in proportion rather than with the same 4-star ruler.
DRIP_SPREAD_ABS = 4.0
DRIP_SPREAD_RATIO = 0.02


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    message: str
    repos: tuple[str, ...] = ()

    @property
    def rank(self) -> int:
        return SEVERITY_RANK[self.severity]


@dataclass(frozen=True)
class RuleParams:
    """Every threshold in one place, with the reasoning next to it."""

    #: Below this, a delta is ordinary growth and clustering it would flag luck.
    drip_min_delta: int = 25
    #: Two repositories sharing a delta is a coincidence; three is a process.
    drip_cluster_min: int = 3
    #: One more fork per star is 1.0; farms convert at 0.0, real projects at 0.01+.
    forkless_min_gain: int = 50
    #: Post counts this close are one plateau, however the farmer split them.
    stagger_span: int = 15
    stagger_min_gain: int = 25
    stagger_min: int = 3
    #: A cohort needs five members before "a majority of them" means anything.
    cohort_min: int = 5
    cohort_share: float = 0.5
    #: The population's bottom edge must move by this much to be worth reporting.
    band_shift_min: int = 50
    #: Two snapshots with fewer comparable repos than this cannot be differenced.
    min_common: int = 5


DEFAULT_PARAMS = RuleParams()


def spread_window(values) -> float:
    """Allowed spread between "the same" deltas: absolute floor, ratio on top."""
    if not values:
        return 0.0
    scaled = DRIP_SPREAD_RATIO * float(median(values))
    return max(DRIP_SPREAD_ABS, scaled)


def _cluster(items, key, tolerance, min_size):
    """Group items whose ``key`` values sit within ``tolerance`` of each other.

    ``tolerance`` is called with the candidate group so a ratio-based window can
    grow with the group it is judging. Greedy and left-to-right; deterministic.
    """
    ordered = sorted(items, key=key)
    groups = []
    index = 0
    while index < len(ordered):
        end = index
        while end + 1 < len(ordered):
            candidate = ordered[index:end + 2]
            spread = key(candidate[-1]) - key(candidate[0])
            if spread > tolerance([key(item) for item in candidate]):
                break
            end += 1
        if end - index + 1 >= min_size:
            groups.append(ordered[index:end + 1])
        index = end + 1 if end > index else index + 1
    return groups


def _flat_tolerance(span):
    return lambda _values: float(span)


def _delta_key(pair: RepoDelta) -> int:
    return pair.delta_stars


def _later_key(pair: RepoDelta) -> int:
    return pair.later_stars


def _fmt(value) -> str:
    return "n/a" if value is None else f"{value:+.0f}"


def drip_cluster(ds: DeltaSet, params: RuleParams = DEFAULT_PARAMS):
    """SV-001 — several repositories gained a near-identical number of stars."""
    eligible = [p for p in ds.pairs if p.delta_stars >= params.drip_min_delta]
    out = []
    for group in _cluster(eligible, _delta_key, spread_window,
                          params.drip_cluster_min):
        deltas = [p.delta_stars for p in group]
        names = ", ".join(p.full_name for p in group)
        out.append(Finding(
            code="SV-001",
            severity=FLAG,
            repos=tuple(p.full_name for p in group),
            message=(f"{len(group)} repositories gained {min(deltas)}..{max(deltas)} "
                     f"stars in {ds.interval_hours:.1f} h (spread "
                     f"{max(deltas) - min(deltas)}, window "
                     f"{spread_window(deltas):.1f}) -- one drip, not "
                     f"{len(group)} adoptions: {names}"),
        ))
    return out


def forkless_gain(ds: DeltaSet, params: RuleParams = DEFAULT_PARAMS):
    """SV-002 — a three-figure star gain that moved no fork at all."""
    out = []
    for pair in ds.pairs:
        if pair.delta_stars < params.forkless_min_gain:
            continue
        if pair.prior_forks is None or pair.later_forks is None:
            continue
        if pair.prior_forks or pair.later_forks:
            continue
        out.append(Finding(
            code="SV-002",
            severity=FLAG,
            repos=(pair.full_name,),
            message=(f"{pair.full_name} gained {pair.delta_stars} stars "
                     f"({_fmt(pair.stars_per_day)}/day) with 0 forks and 0 issues "
                     f"in both snapshots -- attention that leaves no other trace"),
        ))
    return out


def staggered_plateau(ds: DeltaSet, params: RuleParams = DEFAULT_PARAMS):
    """SV-003 — counts converge on one value from different starting points.

    This is the shape SV-001 cannot see: the gains differ (so no delta cluster) but
    the destinations agree, which is what a farm staggering its counts produces.
    """
    eligible = [p for p in ds.pairs if p.delta_stars >= params.stagger_min_gain]
    out = []
    for group in _cluster(eligible, _later_key, _flat_tolerance(params.stagger_span),
                          params.stagger_min):
        deltas = [p.delta_stars for p in group]
        if max(deltas) - min(deltas) <= spread_window(deltas):
            continue  # identical gains are SV-001's evidence, not SV-003's
        names = ", ".join(f"{p.full_name} ({p.prior_stars}->{p.later_stars})"
                          for p in group)
        out.append(Finding(
            code="SV-003",
            severity=FLAG,
            repos=tuple(p.full_name for p in group),
            message=(f"{len(group)} repositories converged on "
                     f"{min(p.later_stars for p in group)}.."
                     f"{max(p.later_stars for p in group)} stars from different "
                     f"origins (gains {min(deltas)}..{max(deltas)}) -- staggered "
                     f"counts, one target: {names}"),
        ))
    return out


def same_day_cohort(ds: DeltaSet, params: RuleParams = DEFAULT_PARAMS):
    """SV-004 — a creation-day cohort where a majority shares one delta."""
    cohorts: dict[str, list[RepoDelta]] = {}
    for pair in ds.pairs:
        if pair.created:
            cohorts.setdefault(pair.created, []).append(pair)

    out = []
    for day in sorted(cohorts):
        members = cohorts[day]
        if len(members) < params.cohort_min:
            continue
        eligible = [p for p in members if p.delta_stars >= params.drip_min_delta]
        groups = _cluster(eligible, _delta_key, spread_window, 3)
        if not groups:
            continue
        best = max(groups, key=len)
        share = len(best) / len(members)
        if share < params.cohort_share:
            continue
        deltas = [p.delta_stars for p in best]
        out.append(Finding(
            code="SV-004",
            severity=WARN,
            repos=tuple(p.full_name for p in best),
            message=(f"{len(best)} of the {len(members)} repositories created on "
                     f"{day} gained {min(deltas)}..{max(deltas)} stars in "
                     f"{ds.interval_hours:.1f} h ({share:.0%} of the cohort) -- the "
                     f"day, not the project, explains the motion: "
                     f"{', '.join(p.full_name for p in best)}"),
        ))
    return out


def band_drift(prior: Snapshot, later: Snapshot,
               params: RuleParams = DEFAULT_PARAMS):
    """SV-005 — the corpus's own floor moved. Population context, never a repo flag."""
    floors = []
    for snapshot in (prior, later):
        measured = [r.stars for r in snapshot.repos if r.stars is not None]
        if len(measured) != len(snapshot.repos) or not measured:
            return []  # a floor computed over part of the corpus is not the floor
        floors.append(min(measured))
    shift = floors[1] - floors[0]
    if abs(shift) < params.band_shift_min:
        return []
    return [Finding(
        code="SV-005",
        severity=INFO,
        repos=(),
        message=(f"the corpus floor moved {floors[0]} -> {floors[1]} "
                 f"({'%+d' % shift} stars) with nothing below it in either "
                 f"snapshot -- the bottom edge of the ranking was vacated, so a "
                 f"clean low band is not evidence of an honest low band"),
    )]


def evaluate(prior: Snapshot, later: Snapshot, ds: DeltaSet,
             params: RuleParams = DEFAULT_PARAMS):
    """Run every rule; return findings worst-first, then by code, then by repo."""
    findings = []
    findings.extend(drip_cluster(ds, params))
    findings.extend(forkless_gain(ds, params))
    findings.extend(staggered_plateau(ds, params))
    findings.extend(same_day_cohort(ds, params))
    findings.extend(band_drift(prior, later, params))
    return tuple(sorted(findings, key=lambda f: (-f.rank, f.code, f.repos)))