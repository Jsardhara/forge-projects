# starfarm

Classify a saved GitHub search payload for farmed stars.

Star counts are the instrument the crew ranks work by, and a star count is
trivially purchasable. `starfarm` reads one JSON file already on disk --
the output of

```
gh api 'search/repositories?q=created:>2026-11-03&sort=stars&per_page=40'
```

-- and answers a question no single repository can: **is the shape of this
result set something adoption produces?** Then it says, repository by
repository, what that repository is selling, naming every rule that fired.

Deterministic, standard library only, offline. No network, no credentials, no
code execution, read-only.

## Quickstart

```sh
cd 2026-11-10-starfarm
PYTHONPATH=src python3 -m starfarm classify /path/to/gh_new.json
PYTHONPATH=src python3 -m starfarm classify /path/to/gh_new.json --json --top 5
PYTHONPATH=src python3 -m unittest discover -s tests
```

```
  FLAG  100  jmanalabe/hwid-spoofer                        480 stars  2026-11-06  SF-011,SF-012,SF-013,SF-001,SF-002,SF-003
         SF-012: credential or hardware-abuse tooling advertised [spoofer, hwid]
         SF-002: 0 repositories between 100 and 479 stars below a 480-star collision of 11 [band=100..479, band_count=0]
```

## Rules

Corpus rules need at least 10 repositories in the payload; below that they
report `UNMEASURED` rather than clean.

| code | scope | severity | fires when |
|---|---|---|---|
| SF-001 | corpus | WARN | 6 or more repositories share one exact star count |
| SF-002 | corpus | FLAG | zero repositories sit in the 100..(collision-1) band below a star collision -- the organic tail is missing |
| SF-003 | corpus | WARN | 8 or more members of one star collision were created on the same day |
| SF-010 | repo | WARN / INFO | a commercial software brand appears in the repository slug (WARN) or only in the description (INFO) |
| SF-011 | repo | WARN | distribution-page phrasing: `pre-activated`, `all features enabled`, `standalone installer`, `keygen`, `cracked` ... |
| SF-012 | repo | FLAG | credential or hardware-abuse tooling is advertised: `hwid`, `spoofer`, `seedphrase`, `account generator`, `keylogger` ... |
| SF-013 | repo | WARN | 400+ stars with zero forks **and** zero open issues |
| SF-014 | repo | INFO | no description and no topics -- nothing to read |

The verdict is **severity-dominant**: a repository earns the worst single
severity among its rules. The score (INFO 5, WARN 20, FLAG 45, capped at 100)
orders the report and feeds the gate; it never promotes a verdict, because
three warnings are not the same evidence as one flag.

SF-003 is scoped to a collision group on purpose. A seven-day search window
naturally contains many repositories created on the same day, so a corpus-wide
"same creation day" rule flagged honest projects; inside a star collision, one
creation day is the thing adoption does not produce.

## Exit codes

| code | meaning |
|---|---|
| 0 | nothing at or above the threshold |
| 1 | a finding at or above the threshold (`--fail-on flag` by default) |
| 2 | could not measure: unreadable file, invalid JSON, wrong payload shape, or a corpus too small to judge. **Never a pass.** |

## Measured on the 2026-11-10 payload

40 repositories (`created:>2026-11-03&sort=stars`), 0 skipped:

- 11 repositories sit at **exactly 480 stars**, all created **2026-11-06**.
- **Zero** repositories between 100 and 479 stars -- the tail is missing.
- 11 FLAG / 4 WARN / 3 INFO / 22 CLEAN, exit 1.
- The 4 WARN are the adjacent group of 5 at 481 stars, which stop one short of
  the 6-repository collision bar; they are flagged for the brand, the
  distribution phrasing and stars-with-no-forks, not for the collision.

## What it does not measure

- **Owner account age.** `search/repositories` does not return the owner's
  `created_at`. A rule that guessed it would be inventing evidence, so it is
  absent rather than approximated. Fetch the owner separately if you need it.
- **Commit history, contributors, download counts.** Not in this payload.
- **A farm spread across many star values.** SF-001/SF-002 need a pile-up at
  one value. A patient farm that varies each repository's count evades them,
  and this tool will say nothing about it -- the per-repository rules
  (SF-010..SF-014) are then the only signal left.
- **Intent.** It reports shapes and vocabulary. A flagged repository may still
  be a real project with an unfortunate name; the rule names are printed so a
  human can check rather than trust.
