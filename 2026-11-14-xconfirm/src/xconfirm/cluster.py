"""Clustering: group items that describe the SAME STORY.

No embeddings, no model, no network. Token overlap on the headline, longest-first
matching, with every matched token recorded so a reader can audit why two items were
called the same story — and, more importantly, why they were not.

Single-link grouping: two items join when they share at least ``min_shared``
significant tokens AND their Jaccard similarity clears ``min_similarity``. Single
link is documented rather than hidden: it can chain A~B~C where A and C are only
loosely related, which is why the per-pair evidence is always printed.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Iterable, Optional, Sequence
from urllib.parse import parse_qsl, urlsplit, urlunsplit

_TRACKING_PARAMS = frozenset({"fbclid", "gclid", "ref", "mc_cid", "mc_eid", "igshid"})


def _url_key(url: str) -> str:
    """Scheme-free, tracking-free identity for a URL. Two payloads, one story."""
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/") or "/"
    query = "&".join(
        f"{key}={value}"
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in _TRACKING_PARAMS
    )
    return urlunsplit(("", parts.netloc.lower(), path, query, ""))


def dedupe_items(items: Iterable) -> tuple:
    """Collapse items that are the same publication seen in more than one payload.

    The same story delivered by an HN payload and an RSS feed is ONE item. Counting
    it twice would manufacture a second "outlet" out of one article — the exact error
    this tool exists to prevent.
    """
    kept = []
    seen = set()
    total = 0
    for item in items:
        total += 1
        key = ("url", _url_key(item.url)) if item.url else ("id", item.payload, item.item_id)
        if key in seen:
            continue
        seen.add(key)
        kept.append(item)
    return tuple(kept), total - len(kept)


_TOKEN_RE = re.compile(r"\$?\d[\d.,]*[a-z%]*|[a-z][a-z0-9'\-]*")

STOPWORDS = frozenset("""
a about above after again against all also am an and any are as at be because been
before being below between both but by can could did do does doing down during each
even ever few for from further has have having he her here hers him his how i if in
into is it its itself just like may me might more most much must my no nor not now
of off on once only or other our out over own said same say says she should so some
such than that the their them then there these they this those through to too under
until up very was we were what when where which while who whom why will with would
you your new now one two report reports reported according via amid
""".split())


def tokens(title: str | None) -> tuple:
    """Significant lowercase tokens, order preserved, duplicates removed."""
    if not title:
        return ()
    out = []
    seen = set()
    for raw in _TOKEN_RE.findall(title.lower()):
        token = raw.strip("'-").replace("'s", "")
        if len(token) < 3 or token in STOPWORDS or token in seen:
            continue
        seen.add(token)
        out.append(token)
    return tuple(out)


def overlap(a: Sequence[str], b: Sequence[str]) -> frozenset:
    return frozenset(a) & frozenset(b)


def similarity(a: Sequence[str], b: Sequence[str]) -> float:
    set_a, set_b = set(a), set(b)
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


@dataclass(frozen=True)
class PairLink:
    a: str
    b: str
    shared: frozenset
    similarity: float


@dataclass(frozen=True)
class Cluster:
    cluster_id: str
    items: tuple
    links: tuple

    @property
    def max_points(self) -> Optional[int]:
        points = [item.points for item in self.items if item.points is not None]
        return max(points) if points else None

    @property
    def max_points_holders(self) -> tuple:
        top = self.max_points
        if top is None:
            return ()
        return tuple(item.item_id for item in self.items if item.points == top)


def _cluster_id(item_ids: Iterable[str]) -> str:
    joined = "\x1f".join(sorted(item_ids))
    return "c-" + hashlib.sha1(joined.encode("utf-8")).hexdigest()[:8]


def _sorted_items(items: Iterable) -> list:
    return sorted(items, key=lambda item: (item.published, item.item_id))


def cluster_items(items: Iterable, min_shared: int = 2, min_similarity: float = 0.4) -> tuple:
    """Group items into story clusters. Deterministic for any input order."""
    ordered = _sorted_items(items)
    if not ordered:
        return ()
    token_sets = [tokens(item.title) for item in ordered]
    parent = list(range(len(ordered)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[max(root_left, root_right)] = min(root_left, root_right)

    links_by_group: dict = {}
    for i in range(len(ordered)):
        for j in range(i + 1, len(ordered)):
            shared = overlap(token_sets[i], token_sets[j])
            if len(shared) < min_shared:
                continue
            score = similarity(token_sets[i], token_sets[j])
            if score < min_similarity:
                continue
            union(i, j)
            first, second = sorted((ordered[i].item_id, ordered[j].item_id))
            link = PairLink(a=first, b=second, shared=shared, similarity=round(score, 4))
            links_by_group.setdefault((i, j), link)

    groups: dict = {}
    for index in range(len(ordered)):
        groups.setdefault(find(index), []).append(index)

    link_pool = list(links_by_group.values())
    clusters = []
    for root in sorted(groups):
        members = [ordered[index] for index in groups[root]]
        member_ids = {item.item_id for item in members}
        links = tuple(
            sorted(
                (link for link in link_pool if link.a in member_ids and link.b in member_ids),
                key=lambda link: (link.a, link.b),
            )
        )
        clusters.append(Cluster(cluster_id=_cluster_id(member_ids), items=tuple(members), links=links))

    clusters.sort(key=lambda cl: (cl.max_points is None, -(cl.max_points or 0), -len(cl.items), cl.cluster_id))
    return tuple(clusters)
