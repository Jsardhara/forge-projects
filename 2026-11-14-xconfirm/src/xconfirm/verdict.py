"""The three-state verdict.

Scale of belief, not of newsworthiness:

  CORROBORATED   two or more independent origins carry the story
  SINGLE_SOURCE  one origin only, named, with the item that carries it
  UNMEASURED     the input cannot support an answer at all

``UNMEASURED`` is not a failure state of the tool; it is the honest state when the
evidence is stale or names no outlet. A stale feed returning nothing must never be
reported as "nothing happened".
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Optional, Sequence

from .cluster import Cluster
from .origins import WIRE_DOMAINS, declared_origin

CORROBORATED = "CORROBORATED"
SINGLE_SOURCE = "SINGLE_SOURCE"
UNMEASURED = "UNMEASURED"
STATES = (CORROBORATED, SINGLE_SOURCE, UNMEASURED)


@dataclass(frozen=True)
class ClusterVerdict:
    cluster_id: str
    state: str
    outlets: tuple
    origins: tuple
    reason: str
    headline_note: str
    hot: bool
    max_points: Optional[int]
    items: tuple


def effective_origin(item) -> str:
    """Who reported it: the declared wire if any, else the outlet's own identity.

    reuters.com normalises to the wire ``reuters`` so a Reuters host and a reprint
    crediting Reuters are one origin rather than two.
    """
    declared = declared_origin(item.title if not item.text else f"{item.title} {item.text}")
    if declared:
        return declared
    return WIRE_DOMAINS[item.outlet] if item.outlet in WIRE_DOMAINS else item.outlet


def assess_cluster(
    cluster: Cluster,
    stale_labels: frozenset = frozenset(),
    hot_threshold: int = 200,
) -> ClusterVerdict:
    """Classify one cluster. ``stale_labels`` names payloads too old to measure.

    Staleness is a property of the PAYLOAD, not of the item: a feed fetched this
    morning legitimately carries week-old articles, and an old article still proves
    its outlet covered the story. What cannot be measured is a payload that was not
    refreshed — an empty answer from a stale feed is not a clean result.
    """
    hot = bool(cluster.max_points is not None and cluster.max_points > hot_threshold)

    def verdict(state: str, outlets=(), origins=(), reason="", note="") -> ClusterVerdict:
        return ClusterVerdict(
            cluster_id=cluster.cluster_id,
            state=state,
            outlets=tuple(outlets),
            origins=tuple(origins),
            reason=reason,
            headline_note=note,
            hot=hot,
            max_points=cluster.max_points,
            items=cluster.items,
        )

    with_outlet = [item for item in cluster.items if item.outlet]
    if not with_outlet:
        return verdict(
            UNMEASURED,
            reason="no item in this cluster carries a resolvable outlet, so no outlet can be counted",
            note="no outlet",
        )

    measured = [item for item in with_outlet if item.payload not in stale_labels]
    if not measured:
        sources = ", ".join(sorted({item.payload for item in with_outlet})) or "unknown"
        return verdict(
            UNMEASURED,
            reason=f"every payload carrying this cluster is stale ({sources}); its silence is not evidence",
            note="stale evidence",
        )

    outlets = sorted({item.outlet for item in measured})
    origins = sorted({effective_origin(item) for item in measured})
    excluded = len(with_outlet) - len(measured)
    caveat = f"; {excluded} item(s) excluded — carried only by a stale payload" if excluded else ""
    if len(origins) >= 2:
        return verdict(
            CORROBORATED,
            outlets=outlets,
            origins=origins,
            reason=f"{len(origins)} independent origins carry this story{caveat}",
            note=f"{len(outlets)} outlets, {len(origins)} origins",
        )
    note = (
        f"{len(cluster.items)} items, {len(outlets)} outlets, 1 origin"
        if len(outlets) > 1
        else f"{len(measured)} item{'' if len(measured) == 1 else 's'}, 1 outlet"
    )
    return verdict(
        SINGLE_SOURCE,
        outlets=outlets,
        origins=origins,
        reason=f"all carrying items trace to one origin: {origins[0] if origins else 'unknown'}{caveat}",
        note=note,
    )


def summarise(verdicts: Sequence[ClusterVerdict]) -> dict:
    counts = {state: 0 for state in STATES}
    items = 0
    for verdict in verdicts:
        counts[verdict.state] = counts.get(verdict.state, 0) + 1
        items += len(verdict.items)
    counts["clusters"] = len(verdicts)
    counts["items"] = items
    return counts


def run_exit_code(verdicts: Sequence[ClusterVerdict]) -> int:
    """2 = the run cannot measure anything, 1 = measured without corroboration, 0 = corroborated.

    A run with some unmeasured clusters is NOT exit 2: one Ask-HN thread that names no
    outlet must not invalidate 139 measured clusters. Unmeasured clusters are counted
    in the summary and raised as findings; only a run that measured nothing is blind.
    """
    if not verdicts:
        return 2
    measured = [verdict for verdict in verdicts if verdict.state != UNMEASURED]
    if not measured:
        return 2
    return 0 if any(verdict.state == CORROBORATED for verdict in measured) else 1
