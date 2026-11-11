# starvelocity

Measure the **flow** of a GitHub star result set, not its stock.

`starvelocity` differences two saved `gh api search/repositories` payloads and reports
what moved between them: per-repo `Δstars`, `Δstars/day`, the fork conversion of that
gain, whether several repositories moved by the same amount, and whether the corpus's
own floor moved. Every flag names the delta that produced it.

Zero dependencies. Standard library only. Read-only, offline, keyless — it reads two
JSON files you saved and writes a report to stdout.

## Why a delta

A star count is a stock. Every shape-based farm classifier — including `starfarm` in
this repository, built the day before this tool — reasons about one snapshot: many
repos on one exact number, an empty band beneath that pile-up, a collision group
sharing a creation day. Yesterday that was enough because the farm sat on one plateau.

Today the same farm moved from 480 to 773, and it is only visible as motion. Measured
across two consecutive daily pulls of the identical query:

| repository | prior | later | Δ 24 h | forks | issues |
|---|---|---|---|---|---|
| `RolandoV3/metatrader-5-bot` | 480 | 774 | **+294** | 0 → 0 | 0 → 2 |
| `abdulmannanmalik13-wq/adobe-substance-3d-studio` | 481 | 773 | **+292** | 0 → 0 | 0 → 0 |
| `mahmoudtawfik1998/secure-pdf-document-processor` | 481 | 773 | **+292** | 0 → 0 | 0 → 0 |
| `thiagoaureliomartins-programmer/chief-architect-premier` | 480 | 775 | **+295** | 0 → 0 | 0 → 0 |

Four projects created on one day, each gaining 292–295 stars in 24 hours, none gaining a
single fork. That is a drip, and no single snapshot can prove it. The same pull also
contains real attention — `NotRexed/Hookshot` gained +1417 and `huamidev/GestaltX` +2584
— which is why magnitude alone is not a signal and the rules below are shape-based.

## Usage

```bash
# save two pulls of the same query, a day apart
gh api 'search/repositories?q=created:%3E2026-11-04&sort=stars&per_page=40' \
   > prior_1110.json
gh api 'search/repositories?q=created:%3E2026-11-04&sort=stars&per_page=40' \
   > later_1111.json

PYTHONPATH=src python3 -m starvelocity prior_1110.json later_1111.json \
    --old-at 2026-11-10T05:36:00Z \
    --new-at 2026-11-11T05:36:00Z
```

`--old-at` / `--new-at` are **required**. The interval is part of the measurement, so
it is never inferred from file mtimes; a copy operation would silently shift every
per-day figure.

Options: `--format text|json`, `--fail-on flag|warn|info|never` (default `flag`),
`--min-common N` (default 5), `--quiet`, `--version`.

## Exit codes

| code | meaning |
|---|---|
| 0 | all clear |
| 1 | gate failed — a finding at or above `--fail-on` |
| 2 | **could not measure** — unreadable payload, unstated timestamp, unusable interval, or fewer comparable repos than `--min-common` |

2 outranks 1. A run that measured nothing must never be reported as a run that
measured something and found it clean.

## Rules

| code | severity | what it measures |
|---|---|---|
| SV-001 | FLAG | ≥3 repos gained a near-identical number of stars in the interval (spread window `max(4, 2% of median)`) |
| SV-002 | FLAG | a repo gained ≥50 stars with **zero** forks and zero issues in both snapshots — attention that left no other trace |
| SV-003 | FLAG | ≥3 repos whose counts converged into a 15-star band from different starting points — the staggered-count evasion of SV-001 |
| SV-004 | WARN | ≥5 repos created on one day, a majority of which share one delta |
| SV-005 | INFO | the corpus's own floor moved by ≥50 stars — population context, never a repo flag |

Rules are independent signals and may co-fire on one repository (SV-001 and SV-002 both
describe the same four repos above, and each is weaker alone). The summary therefore
counts **repositories**, not findings, so corroboration never reads as inflation.

The verdict is the **worst single severity**: three warnings are a `WARN`, never a
`FLAG`. The score (55/25/5 per distinct subject, capped at 100) is a magnitude for the
gate only.

## On today's pair

```
starvelocity 1.0.0 -- 20 comparable repos, 40 churn, interval 24.00 h
verdict: FLAG - score 100/100 - 4 repositories flagged - gate: FAIL
  FLAG SV-001  4 repositories gained 292..295 stars in 24.0 h (spread 3, window 5.9)
  FLAG SV-002  ... 0 forks and 0 issues in both snapshots   (x4)
  WARN SV-004  4 of the 7 repositories created on 2026-11-06 gained 292..295 stars
  INFO SV-005  the corpus floor moved 480 -> 773 (+293 stars)
```

40 repos appear in only one of the two snapshots — the search is star-sorted and capped
at 40, so the page churns as its members move. That churn is reported, never differenced.

## Limits, stated rather than implied

- **A delta needs two pulls with real timestamps.** Without them the tool exits 2. It
  will not guess an interval.
- **Churn is not movement.** A repo that fell off the page has no measured delta here.
- **No precision claim.** The four flagged repositories are falsifiable by inspection and
  the numbers above are reproducible from the two payloads, but that is a measurement of
  these four, not a precision figure over a labelled corpus. No labelled corpus exists
  for star farms.
- **SV-001 needs the drip to be synchronous.** A farmer who varies the amount per repo
  and staggers the destinations defeats SV-001 and SV-002; SV-003 catches the staggered
  variant only when the destinations converge, which is why it exists.
- **Thresholds are judgement, not law.** They live in `rules.RuleParams` with the
  reasoning beside each one; change them there, in one place.

## Tests

```bash
cd 2026-11-11-starvelocity
PYTHONPATH=src python3 -m unittest discover -s tests
```

94 tests, 98.3% statement coverage measured with the stdlib `trace` module (lowest
module 96.2%).