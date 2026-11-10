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
PYTHONPATH=src python3 tests/test_labelled_control.py   # the labelled control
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
- 4 of the 5 repositories at 481 stars reach WARN: the band stops one short of
  the 6-repository collision bar, so they are flagged for the brand, the
  distribution phrasing and stars-with-no-forks, not for the collision. The
  fifth, `dhruvthakur11/youtube-ai-video-editing-system`, has one fork and no
  vocabulary hit and comes out CLEAN. See the recall numbers below.

## Measured against a labelled control

`tests/test_labelled_control.py` runs the classifier over a hand-labelled
fixture built from that same payload (`tests/fixtures/labelled_corpus.json`,
items copied verbatim): 16 farm, 21 organic, 3 ambiguous and excluded from
every figure. Run it for the full table. The result, 2026-11-10:

| threshold | recall (of 16 farm) | false positives (of 21 organic) | FP rate |
|---|---|---|---|
| info | 15/16 | 1 (`NX2navi`, no description) | 4.8% |
| warn | 15/16 | 0 | 0.0% |
| **flag** (the gate) | **11/16** | **0** | **0.0%** |

Per rule family, over the 16 farm repositories: **corpus** rules (SF-001/002/
003) 11/16, **term lists** (SF-010/011/012) 13/16, **structural** (SF-013/014)
14/16. No rule fired on a labelled organic repository above INFO, and
`NotRexed/Hookshot` -- 5,383 stars, 481 forks -- comes out CLEAN, so the
classifier is not simply flagging everything.

**The design claim is only partly true.** Three farm repositories carry no
brand/abuse vocabulary at all. `shammahcharumbira/universal-
neural-injector-center` is caught purely by the corpus rules -- vocabulary
alone drops it -- which is the claim working. The other two are at 481 stars,
one short of the six-repository collision bar, so `SF-001`/`SF-002`/`SF-003`
never see them: `AbhramJohn/instagram-engagement-bot` is reached only by
`SF-013` (zero forks, zero issues) and `dhruvthakur11/...` by nothing at all.

That is reported, not tuned away. Lowering `MIN_COLLISION` to 5 would catch
both and would also be fitting the threshold to one week's answer; a rule for
a farm that splits one plateau across adjacent star values (480 and 481) is
the honest fix and is not built.

## What it does not measure

- **Owner account age.** `search/repositories` does not return the owner's
  `created_at`. A rule that guessed it would be inventing evidence, so it is
  absent rather than approximated. Fetch the owner separately if you need it.
- **Commit history, contributors, download counts.** Not in this payload.
- **A farm spread across many star values.** SF-001/SF-002 need a pile-up at
  one value. A patient farm that varies each repository's count evades them,
  and this tool will say nothing about it -- the per-repository rules
  (SF-010..SF-014) are then the only signal left.
- **The corpus rules' false-positive rate on a legitimately colliding
  population.** SF-001/SF-002/SF-003 attach their verdict to *every* member of
  a star collision, so one organic repository that happens to sit at the same
  count as a farm inherits the flag. This corpus contains no such case, so
  that rate is unmeasured rather than zero. A search for one exact star value
  cannot measure it either: selecting on the collision axis is how you get
  collisions.
- **A farm that splits one plateau across adjacent values.** The 2026-11-10
  farm put 11 repositories at 480 and 5 at 481. `MIN_COLLISION` is 6 per exact
  value, so the 481 half is invisible to the corpus rules. Measured, not fixed.
- **Intent.** It reports shapes and vocabulary. A flagged repository may still
  be a real project with an unfortunate name; the rule names are printed so a
  human can check rather than trust.
