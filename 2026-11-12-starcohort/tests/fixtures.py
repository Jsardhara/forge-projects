"""Payload fixtures for the starcohort test suite.

Every payload here is built in code, never copied from a live pull, so the tests
assert the contract rather than the weather.
"""
import json
import os
import tempfile


def make_item(full_name="owner/repo", stars=100, forks=0, issues=0,
              created="2026-11-06T05:15:48Z"):
    """One row shaped like a `gh api search/repositories` result item."""
    return {
        "full_name": full_name,
        "stargazers_count": stars,
        "forks_count": forks,
        "open_issues_count": issues,
        "created_at": created,
    }


def payload(items, total_count=None, incomplete=False):
    return {
        "total_count": len(items) if total_count is None else total_count,
        "incomplete_results": incomplete,
        "items": list(items),
    }


def write_payload(directory, name, items, **kwargs):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload(items, **kwargs), fh)
    return path


def tempdir():
    return tempfile.mkdtemp(prefix="starcohort-test-")


def farm_corpus():
    """A 30-row corpus whose 11-06 cohort is 26 zero-fork repos in a 104-star band.

    Mirrors the shape measured on the rig's live payload: floor 1200, band
    1200..1304, four honest members carrying forks, five other single-row days.
    """
    items = []
    # 26 zero-fork farm rows, 1200..1304
    for i in range(26):
        items.append(make_item("farm/repo%02d" % i, stars=1200 + i * 4, forks=0,
                               created="2026-11-06T05:00:00Z"))
    # four honest members of the same creation day
    items.append(make_item("honest/pinky", stars=1899, forks=197, issues=24,
                           created="2026-11-06T05:00:00Z"))
    items.append(make_item("honest/sheerid", stars=2045, forks=1108,
                           created="2026-11-06T05:00:00Z"))
    items.append(make_item("honest/one-fork", stars=1305, forks=1,
                           created="2026-11-06T05:00:00Z"))
    items.append(make_item("honest/one-fork-b", stars=1201, forks=1,
                           created="2026-11-06T05:00:00Z"))
    # six rows on other days, all with forks
    items.append(make_item("real/a", stars=6482, forks=2464, created="2026-11-09T05:00:00Z"))
    items.append(make_item("real/b", stars=3316, forks=223, created="2026-11-07T05:00:00Z"))
    items.append(make_item("real/c", stars=2638, forks=489, created="2026-11-08T05:00:00Z"))
    items.append(make_item("real/d", stars=1620, forks=363, created="2026-11-10T05:00:00Z"))
    items.append(make_item("real/e", stars=1500, forks=44, created="2026-11-05T05:00:00Z"))
    items.append(make_item("real/f", stars=1400, forks=12, created="2026-11-05T05:00:00Z"))
    return items


def clean_corpus():
    """A corpus where every row carries forks and the days are spread out."""
    items = []
    for i in range(8):
        items.append(make_item("clean/repo%d" % i, stars=1000 + i * 700,
                               forks=50 + i * 30, issues=i,
                               created="2026-11-%02dT05:00:00Z" % (5 + i)))
    return items
