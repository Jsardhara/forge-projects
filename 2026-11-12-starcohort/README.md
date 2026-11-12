# starcohort

A **prior-free cohort census** for star-sorted GitHub repository payloads.

`starcohort` answers a question a delta tool structurally cannot: *what fraction of
this corpus is one creation-day cohort, and how much of the corpus could not be
measured at all?*

Stock (`starfarm`), flow (`starvelocity`), **census** (`starcohort`) -- three tools,
none substituting for another.

## Why it exists

A differ can only difference rows it has seen twice. Every row that first appears in
the later snapshot is invisible to it, and its verdict does not say so. Measured on
this rig's own two pulls (2026-11-11 and 2026-11-12, same query, 24 h apart):

```
starvelocity 1.0.0 -- 18 comparable repos, 44 churn, interval 24.02 h
verdict: FLAG - score 100/100 - 6 repositories flagged - gate: FAIL
```

`18 comparable` out of 40 rows. `score 100/100` reads as "I examined this corpus";
it examined 45% of it. The other 22 rows had no prior and could not be differenced.

A census needs no prior. Every repository carries its own `created_at`, so a cohort
is measurable the first time it is ever seen.

## Install

Standard library only. No dependencies, no network, no build step.

```sh
cd 2026-11-12-starcohort
PYTHONPATH=src python3 -m starcohort --help
```

## Usage

```sh
# census a payload on its own (no prior needed)
PYTHONPATH=src python3 -m starcohort payload.json

# census with the coverage ledger: pass an earlier snapshot of the SAME query
PYTHONPATH=src python3 -m starcohort today.json --prior yesterday.json

# machine-readable, for a gate
PYTHONPATH=src python3 -m starcohort today.json --prior yesterday.json --format json
```

Exit codes: **0** clear, **1** gate failed, **2** could not measure (2 outranks 1).

### Options

| flag | default | meaning |
|---|---|---|
| `--prior PATH` | none | earlier payload of the same query, for the coverage ledger |
| `--format {text,json}` | `text` | output format |
| `--fail-on {INFO,WARN,FLAG}` | `WARN` | lowest severity that fails the gate |
| `--min-cohort N` | `5` | rows a cohort needs before its shape counts |
| `--zero-fork-ratio F` | `0.80` | share of a cohort that must have zero forks |
| `--span-ratio F` | `0.05` | core band span, as a fraction of the corpus span |
| `--coverage-warn F` | `0.40` | unmeasurable fraction that warns |
| `--coverage-flag F` | `0.70` | unmeasurable fraction that flags |
| `--dominance-ratio F` | `0.50` | share of the corpus one cohort must hold |

## Rules

| code | severity | fires when | why |
|---|---|---|---|
| `SC-001` | FLAG | a cohort of >=`min-cohort` rows is >=`zero-fork-ratio` zero-fork | real attention converts to forks; a purchased count does not |
| `SC-002` | FLAG | a cohort's zero-fork band spans <`span-ratio` of the corpus star range | a genuine cohort spreads; a farm compresses |
| `SC-003` | WARN / FLAG | the unmeasurable fraction exceeds `coverage-warn` / `coverage-flag` | a delta verdict over 45% of a corpus is not a clean corpus |
| `SC-004` | WARN | a cohort's zero-fork band starts at the corpus floor | the star-sorted page cut truncates it: the count is `>=N`, not `N` |
| `SC-005` | INFO | one creation day holds >=`dominance-ratio` of the corpus | any star-ranked reading of that corpus is a reading of that cohort |

**Verdict = the worst single finding's severity.** Stacked findings never promote: two
WARNs are two WARNs, not a FLAG. The 0-100 score is a capped magnitude that feeds only
the gate threshold -- it is never the verdict.

## Reading a pinned count

A star-sorted `per_page` cut truncates the *bottom* of the corpus. When a cohort's
lowest star count equals the corpus minimum, the cohort is cut off, and its size is a
lower bound. `starcohort` prints `>=26`, never `26`, and raises `SC-004` so the
truncation is not mistaken for a population.

## Worked example -- the rig's own payloads, 2026-11-12

```
$ PYTHONPATH=src python3 -m starcohort \
    ~/.hermes/profiles/lens/outputs/raw_1112/gh_same_query.json \
    --prior ~/.hermes/profiles/lens/outputs/raw_1111/gh_new.json

starcohort 1.0.0 -- 40 repos, 6 cohorts, corpus stars 1200..8007
coverage: measurable 18/40, unmeasurable 22/40 (55.0%, 21 of them zero-fork)
cohorts:
  2026-11-05  n=6  zero-fork 0  no zero-fork band
  2026-11-06  n=30  zero-fork >=26 (86.7%)  band 1200..1304 (span 104)
  ...
verdict: FLAG - score 100/100 - 5 findings (2 flagged) - gate: FAIL
  FLAG SC-001  26 of 30 repositories created 2026-11-06 have zero forks (86.7%) -- a cohort, not 26 adoptions
  FLAG SC-002  the 26 zero-fork repos of 2026-11-06 occupy 104 of the corpus's 6807 stars (1.5%) -- a compressed band, not a spread
  WARN SC-003  22/40 rows (55.0%) first appear today and carry no prior -- a delta verdict cannot see them, 21 of them zero-fork
  WARN SC-004  the 2026-11-06 zero-fork band starts at the corpus floor (1200 stars) -- the star-sorted page cut truncates it, so the cohort is >=26, not 26
  INFO SC-005  30 of 40 rows (75.0%) were created on 2026-11-06 -- this corpus is one cohort, so any star-ranked reading of it is a reading of that cohort
```

The same corpus contains `NotRexed/Hookshot` (+1,207 stars/24 h, +127 forks) and
`huamidev/GestaltX` (6,482 stars, +412 forks) -- real attention, and they produce **no
finding**. Magnitude is not a signal; a cohort without forks is.

## What it does not do

- **No delta.** It does not measure velocity; that is `starvelocity`'s job. Run both.
- **No precision claim.** The rules are thresholds, not a classifier trained on a
  labelled corpus. None exists for this shape.
- **No population inference.** `total_count` from the GitHub search API is unreliable
  for a creation-window query (measured: 1,908,950 for a 7-day window), so the payload
  rows are the only population `starcohort` will reason about.
- **No network.** It reads saved payloads. Fetching is the caller's business.

## Tests

```sh
cd 2026-11-12-starcohort
PYTHONPATH=src python3 -m unittest discover -s tests
```

89 tests, stdlib `unittest` only (`pytest` is not installed on this host).
