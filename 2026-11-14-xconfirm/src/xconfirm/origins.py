"""Origin identity — a column separate from the outlet.

An item's *outlet* is who published it. Its *origin* is who reported it first.
When TechCrunch credits Reuters, the origin is Reuters; the outlet count and the
origin count therefore disagree, and that disagreement is the whole point.

Only wire services and agencies are modelled: organisations whose copy is
republished verbatim by other outlets. A generic "according to a source" is not an
origin and is deliberately not matched.
"""

from __future__ import annotations

import re
from typing import NamedTuple

# key -> (display label, case-sensitive token alternation, domains that ARE the wire)
WIRE_ORGS = {
    "reuters": ("Reuters", ("Reuters",), ("reuters.com",)),
    "associated-press": ("Associated Press", ("(?-i:AP)", "Associated Press"), ("apnews.com",)),
    "afp": ("Agence France-Presse", ("AFP", "Agence France-Presse"), ("afp.com",)),
    "bloomberg": ("Bloomberg", ("Bloomberg",), ("bloomberg.com",)),
}

# domain -> origin key, so a story hosted on reuters.com and a story crediting
# "Reuters" are the SAME origin rather than two.
WIRE_DOMAINS = {domain: key for key, (_, _, domains) in WIRE_ORGS.items() for domain in domains}

# {org} is substituted with the org's token alternation.
_TEMPLATES = (
    r"according to (?:the )?{org}\b",
    r"\b{org} (?:reports|reported|confirms|confirmed|says|said|has reported|first reported)\b",
    r"\breport(?:ed|ing)? by (?:the )?{org}\b",
    r"\bfirst reported (?:by|in) (?:the )?{org}\b",
    r"\bvia (?:the )?{org}\b",
    r"\({org}\)",
    r"[-–—]\s*{org}\s*$",
)


class _Match(NamedTuple):
    start: int
    org_rank: int
    key: str


def _compile_patterns():
    """(org_rank, org_key, compiled_regex) tuples, in a fixed order."""
    out = []
    for org_rank, (key, (_, alternation, _)) in enumerate(WIRE_ORGS.items()):
        org = "(?:" + "|".join(alternation) + ")"
        for template in _TEMPLATES:
            out.append((org_rank, key, re.compile(template.replace("{org}", org), re.IGNORECASE)))
    return tuple(out)


_PATTERNS = _compile_patterns()


def declared_origin(text: str | None) -> str | None:
    """The wire organisation this text credits, or None.

    Earliest match in the text wins; ties break on a fixed organisation order so the
    same input always yields the same answer. A bare mention ("Reuters newsroom
    votes to strike") is not an attribution and does not match.
    """
    if not text or not isinstance(text, str):
        return None
    hits = []
    for org_rank, key, regex in _PATTERNS:
        match = regex.search(text)
        if match is not None:
            hits.append(_Match(match.start(), org_rank, key))
    if not hits:
        return None
    hits.sort()
    return hits[0].key


def org_label(key: str) -> str:
    """Human-readable name for an origin key; unknown keys pass through."""
    entry = WIRE_ORGS.get(key)
    return entry[0] if entry else key
