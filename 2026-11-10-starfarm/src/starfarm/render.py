"""Text and JSON rendering. Neither adds a timestamp: two runs over the same
payload must produce byte-identical output so a diff means something."""

from __future__ import annotations

from collections import Counter

from . import __version__
from .model import Corpus
from .verdict import Findings

BAND = 250


def histogram(corpus: Corpus):
    """Star counts in fixed BAND-wide buckets, empty buckets included."""
    stars = [r.stars for r in corpus.repos if r.stars is not None]
    if not stars:
        return []
    top = max(stars)
    buckets = []
    low = 0
    while low <= top:
        count = sum(1 for s in stars if low <= s < low + BAND)
        buckets.append({"band": "%d-%d" % (low, low + BAND - 1), "count": count})
        low += BAND
    return buckets


def corpus_summary(corpus: Corpus) -> dict:
    groups = Counter(r.stars for r in corpus.repos if r.stars is not None)
    days = Counter(r.created for r in corpus.repos if r.created)
    return {
        "repositories": len(corpus.repos),
        "total_count": corpus.total_count,
        "incomplete": corpus.incomplete,
        "skipped": corpus.skipped,
        "star_histogram": histogram(corpus),
        "collisions": [
            {"stars": value, "count": n}
            for value, n in sorted(groups.items()) if n >= 2
        ],
        "top_creation_day": (
            {"day": days.most_common(1)[0][0], "count": days.most_common(1)[0][1]}
            if days else None
        ),
    }


def render_text(source: str, corpus: Corpus, findings: Findings,
                threshold: str, top: int | None) -> str:
    counts = findings.counts
    lines = ["starfarm %s - star-manipulation classifier" % __version__,
             "source: %s" % source,
             "corpus: %d repositories (total_count=%s, incomplete=%s, skipped=%d)"
             % (len(corpus.repos), corpus.total_count, corpus.incomplete,
                corpus.skipped)]

    shape = corpus_summary(corpus)
    bands = [b for b in shape["star_histogram"]]
    if bands:
        lines.append("star bands: " + "  ".join(
            "%s:%d" % (b["band"], b["count"]) for b in bands))
    collisions = shape["collisions"]
    if collisions:
        lines.append("shared star counts: " + "  ".join(
            "%d stars x%d" % (c["stars"], c["count"]) for c in collisions))
    day = shape["top_creation_day"]
    if day:
        lines.append("largest creation day: %s x%d" % (day["day"], day["count"]))

    if findings.unmeasured:
        lines.append("")
        lines.append("UNMEASURED - not a pass:")
        for reason in findings.unmeasured:
            lines.append("  - %s" % reason)

    shown = findings if top is None else findings[:top]
    lines.append("")
    if not shown:
        lines.append("no repositories in this payload")
    for finding in shown:
        codes = ",".join(finding.codes)
        lines.append("  %-5s %3d  %-52s %6s stars  %-10s  %s" % (
            finding.severity.upper(), finding.score, finding.repo[:52],
            finding.stars if finding.stars is not None else "?",
            finding.created or "?", codes))
        for hit in finding.hits:
            lines.append("         %s: %s%s" % (
                hit.code, hit.message,
                (" [" + ", ".join(hit.evidence) + "]") if hit.evidence else ""))

    lines.append("")
    lines.append("summary: %d flag / %d warn / %d info / %d clean"
                 % (counts["flag"], counts["warn"], counts["info"],
                    counts["clean"]))
    lines.append("gate: fail on any single finding at or above '%s'; "
                 "worst=%s -> %s" % (threshold, findings.overall,
                                     "FAIL" if _fails(findings, threshold)
                                     else "PASS"))
    return "\n".join(lines)


def _fails(findings: Findings, threshold: str) -> bool:
    from .verdict import should_fail
    return should_fail(findings.overall, threshold)


def render_json(source: str, corpus: Corpus, findings: Findings,
                threshold: str, top: int | None) -> dict:
    shown = findings if top is None else findings[:top]
    counts = findings.counts
    return {
        "tool": "starfarm",
        "version": __version__,
        "source": source,
        "threshold": threshold,
        "corpus": corpus_summary(corpus),
        "unmeasured": list(findings.unmeasured),
        "summary": {
            "repositories": len(corpus.repos),
            "flagged_total": counts["flag"] + counts["warn"] + counts["info"],
            "flag": counts["flag"],
            "warn": counts["warn"],
            "info": counts["info"],
            "clean": counts["clean"],
            "overall": findings.overall,
            "gate_failed": _fails(findings, threshold),
        },
        "findings": [
            {
                "repo": f.repo,
                "stars": f.stars,
                "created": f.created,
                "severity": f.severity,
                "score": f.score,
                "codes": list(f.codes),
                "hits": [
                    {"code": h.code, "severity": h.severity,
                     "message": h.message, "evidence": list(h.evidence)}
                    for h in f.hits
                ],
            }
            for f in shown
        ],
    }
