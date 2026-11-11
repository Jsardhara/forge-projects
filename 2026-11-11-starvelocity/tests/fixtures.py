"""Payload builders shared by the starvelocity tests.

These build *GitHub search payloads*, not starvelocity objects: every test drives
the real parser, so a fixture that does not look like `gh api search/repositories`
output fails loudly instead of passing against a convenient shape.
"""

from __future__ import annotations


def make_item(full_name, stars, forks=0, issues=0, created="2026-11-06",
              description="", topics=(), language="Python"):
    """One `items[]` entry, shaped like the GitHub search API."""
    owner, _, name = full_name.partition("/")
    return {
        "full_name": full_name,
        "name": name or full_name,
        "description": description,
        "stargazers_count": stars,
        "forks_count": forks,
        "open_issues_count": issues,
        "created_at": f"{created}T12:00:00Z" if created else "",
        "topics": list(topics),
        "license": {"spdx_id": "MIT"},
        "language": language,
        "owner": {"login": owner},
    }


def make_payload(items, total_count=None, incomplete=False):
    """A full search payload."""
    return {
        "total_count": len(items) if total_count is None else total_count,
        "incomplete_results": incomplete,
        "items": list(items),
    }


def farm_pair():
    """Two consecutive daily pulls reproducing the 2026-11-11 farm.

    Four repositories created on one day, zero forks, moving from ~480 to ~774
    by a near-constant +292..+295 in 24 h, surrounded by honest repositories
    whose deltas are all different.
    """
    prior = [
        make_item("hacker/drip-a", 480, forks=0, issues=0, created="2026-11-06"),
        make_item("hacker/drip-b", 481, forks=0, issues=0, created="2026-11-06"),
        make_item("hacker/drip-c", 481, forks=0, issues=0, created="2026-11-06"),
        make_item("hacker/drip-d", 480, forks=0, issues=0, created="2026-11-06"),
        make_item("honest/recomp", 5383, forks=481, issues=105, created="2026-11-05"),
        make_item("honest/synth", 1300, forks=151, issues=26, created="2026-11-05"),
        make_item("honest/navi", 2508, forks=167, issues=329, created="2026-11-07"),
        make_item("honest/vork", 1309, forks=99, issues=9, created="2026-11-05"),
    ]
    later = [
        make_item("hacker/drip-a", 774, forks=0, issues=0, created="2026-11-06"),
        make_item("hacker/drip-b", 773, forks=0, issues=0, created="2026-11-06"),
        make_item("hacker/drip-c", 773, forks=0, issues=0, created="2026-11-06"),
        make_item("hacker/drip-d", 775, forks=0, issues=0, created="2026-11-06"),
        make_item("honest/recomp", 6800, forks=596, issues=239, created="2026-11-05"),
        make_item("honest/synth", 1757, forks=204, issues=33, created="2026-11-05"),
        make_item("honest/navi", 2947, forks=200, issues=415, created="2026-11-07"),
        make_item("honest/vork", 1365, forks=111, issues=7, created="2026-11-05"),
    ]
    return make_payload(prior), make_payload(later)


def clean_pair():
    """Two snapshots where nothing anomalous moved: every delta distinct."""
    prior = [
        make_item("a/one", 100, forks=10, issues=2, created="2026-11-01"),
        make_item("b/two", 200, forks=20, issues=4, created="2026-11-02"),
        make_item("c/three", 300, forks=30, issues=6, created="2026-11-03"),
        make_item("d/four", 400, forks=40, issues=8, created="2026-11-04"),
        make_item("e/five", 500, forks=50, issues=10, created="2026-11-05"),
        make_item("f/six", 600, forks=60, issues=12, created="2026-11-06"),
    ]
    later = [
        make_item("a/one", 101, forks=11, issues=3, created="2026-11-01"),
        make_item("b/two", 231, forks=23, issues=5, created="2026-11-02"),
        make_item("c/three", 316, forks=34, issues=9, created="2026-11-03"),
        make_item("d/four", 455, forks=48, issues=10, created="2026-11-04"),
        make_item("e/five", 534, forks=57, issues=13, created="2026-11-05"),
        make_item("f/six", 700, forks=71, issues=19, created="2026-11-06"),
    ]
    return make_payload(prior), make_payload(later)


PRIOR_AT = "2026-11-10T05:36:00Z"
LATER_AT = "2026-11-11T05:36:00Z"