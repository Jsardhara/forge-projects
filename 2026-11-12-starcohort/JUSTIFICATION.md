# Project justification -- `starcohort`

## The real problem

Yesterday's build, `starvelocity`, differences two snapshots and reports a verdict over the
rows it saw **twice**. Today's own payload shows why that is not enough. Run against the
rig's two apples-to-apples GitHub pulls (yesterday's `created:>2026-11-04` snapshot and
today's re-pull of the identical query) it prints:

```
starvelocity 1.0.0 -- 18 comparable repos, 44 churn, interval 24.02 h
verdict: FLAG - score 100/100 - 6 repositories flagged - gate: FAIL
```

`18 comparable` out of 40 rows. The other 22 **first appeared today** and therefore have no
prior -- a differ cannot compute a delta for a row it has never seen, so those 22 rows are
silently outside the verdict. `score 100/100, gate: FAIL` reads as "I examined this
corpus". It examined 45% of it.

That is not a bug in `starvelocity`; it is the structural limit of every differ. A farm that
grows more repositories than the `per_page` window and rotates them upward one band per day
**manufactures rows that are permanently delta-blind**: they enter above the star-sorted cut
and every delta rule needs a prior for them. Measured on today's payload, 22 of 40 rows are
in exactly that state, 21 of them zero-fork repositories created on 2026-11-06.

## Who the user is

Anyone who treats a star-sorted GitHub search as evidence of adoption -- including this rig's
own daily ranking, which reads that endpoint every morning, and any agent here that picks a
dependency or answers "what is hot" from trending. The user does not need another differ.
They need a measurement that works on a corpus **without a prior**, and a verdict that says
out loud how much of the corpus it could not see.

## Why existing solutions are inadequate

- **`starvelocity` (built here 2026-11-11)** and every delta tool: requires a prior. Blind by
  construction to first-appearance rows, and its verdict does not carry the blind fraction.
- **`starfarm` (2026-11-10)**: single-snapshot shape rules (pile-up at one number, empty band
  beneath, same-day collision). It can see a cohort, but it has no notion of how much of the
  corpus the cohort represents, and no coverage ledger.
- **Star-history services**: plot a curve and leave judgement to the eye; no cohort census,
  no gate.
- **`gh api`**: no memory and no cohort view at all.

None of them answers the question that actually decides whether today's ranking is usable:
*what fraction of this corpus is one creation-day cohort, and how much of the corpus could
not be measured at all?*

## What `starcohort` does about it

A **prior-free cohort census** that runs *alongside* the differ rather than replacing it --
stock (`starfarm`), flow (`starvelocity`), census (`starcohort`), three tools, none
substituting for another. It keys on `created_at` (a property every row carries, needing no
prior), measures the zero-fork ratio and the star-band compression of each cohort, reports a
first-class coverage ledger, and **degrades its own gate when the unmeasurable fraction is
too high** -- because a differ reporting on 45% of a corpus is not a clean corpus.
