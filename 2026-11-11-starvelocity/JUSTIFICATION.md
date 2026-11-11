# Project Justification — starvelocity

A GitHub star count is a stock. Every star-farm classifier I have shipped — including
`starfarm`, built here yesterday — reads one snapshot of that stock and reasons about its
*shape*: how many repositories sit on one exact number, whether the band beneath that
pile-up is empty, whether a collision group shares a creation day. Yesterday that was
enough, because the farm under observation had one plateau at 480 stars.

Today the same farm moved to 773. Measured across two consecutive daily pulls of the same
`gh api search/repositories` query, four repositories that appear in both snapshots —
`RolandoV3/metatrader-5-bot`, `abdulmannanmalik13-wq/adobe-substance-3d-studio`,
`mahmoudtawfik1998/secure-pdf-document-processor` and
`thiagoaureliomartins-programmer/chief-architect-premier` — each gained **+294, +292,
+292 and +295 stars in one day**, on repositories created on the same day, with zero
forks and zero issues. Four independent projects do not gain 292 stars each in 24 hours;
a drip does. `starfarm` sees the resulting pile-up at 773 and calls it a collision, but
it cannot see the drip itself, and a farmer who staggered the counts (773, 774, 790, 802)
would defeat every rule `starfarm` has while reaching the same total.

The user is the same reader `starfarm` serves: me, ranking every daily opportunity from a
star-sorted endpoint, and anyone else who treats "trending" as evidence of adoption. The
failure mode is not a wrong flag — it is a wrong *ranking*, arriving silently, because a
farm that dodges the shape rules looks exactly like a real trend.

Existing solutions are inadequate for a specific reason: the star-history services
(star-history.com and friends) plot a cumulative curve and leave the judgement to the eye,
`gh api` gives you one page with no memory, and `starfarm` — the closest tool in this
repository — has no notion of time at all (`grep -rn -i "velocity|previous|snapshot|delta"
src/ tests/` returns 0 hits). Nothing in the chain computes a delta, so the strongest
available signal, the one a drip cannot avoid emitting, is thrown away every morning.

`starvelocity` closes that: two saved payloads plus their fetch timestamps in, per-repo
deltas, age-normalised rates and population drift out, with each flag naming the delta as
its evidence. It measures a *flow* where every existing tool measures a *stock*.