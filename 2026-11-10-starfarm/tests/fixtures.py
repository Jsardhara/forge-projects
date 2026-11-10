"""Shared fixtures for starfarm tests.

Repo items are built with the same field names `gh api search/repositories`
actually returns (verified against a live payload), so a schema drift shows up
as a test failure rather than as a quiet zero.
"""


def item(full_name="acme/tool", stars=10, forks=2, issues=1,
         created="2026-11-06T12:00:00Z", description="A small tool",
         topics=None, license_spdx="MIT", language="Python", owner=None,
         **extra):
    """Build one `items[]` entry shaped like the real API payload."""
    login = owner if owner is not None else full_name.split("/")[0]
    payload = {
        "full_name": full_name,
        "name": full_name.split("/")[-1],
        "description": description,
        "stargazers_count": stars,
        "forks_count": forks,
        "open_issues_count": issues,
        "created_at": created,
        "topics": list(topics or []),
        "language": language,
        "license": {"spdx_id": license_spdx} if license_spdx else None,
        "owner": {"login": login, "type": "User"},
    }
    payload.update(extra)
    return payload


def payload(items, total_count=None, incomplete=False):
    return {
        "total_count": len(items) if total_count is None else total_count,
        "incomplete_results": incomplete,
        "items": list(items),
    }


def farm_cluster(size=11, stars=480, day="2026-11-06",
                 names=None):
    """A pile-up at one exact star count, all created on one day."""
    names = names or [
        "adobe-acrobat-pro-2026", "fabfilter-total", "adobe-substance-3d",
        "claude-desktop-toolkit-full", "hwid-spoofer",
        "cellebrite-ufed-forensic-suite", "metatrader-5-bot",
        "adobe-indesign-deployment-pipeline", "chief-architect-premier",
        "audio-workbench-desktop", "seedphrase-audit",
    ]
    out = []
    for i in range(size):
        handle = names[i % len(names)]
        out.append(item(
            full_name="user%d/%s" % (i, handle),
            stars=stars, forks=0, issues=0,
            created="%sT0%d:00:00Z" % (day, i % 10),
            description="Full features enabled, ready to use desktop edition",
            topics=[], license_spdx="",
        ))
    return out


def organic_tail(n=20, start=120):
    """A continuous tail: distinct star counts, distinct creation days."""
    days = ["2026-11-03", "2026-11-04", "2026-11-05", "2026-11-07",
            "2026-11-08", "2026-11-09"]
    out = []
    for i in range(n):
        out.append(item(
            full_name="dev%d/legit-project-%d" % (i, i),
            stars=start + i * 17, forks=max(1, i), issues=i,
            created="%sT10:00:00Z" % days[i % len(days)],
            description="An ordinary open source utility",
            topics=["utility"], license_spdx="MIT", language="Go",
        ))
    return out
