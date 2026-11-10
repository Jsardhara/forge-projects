# Project Justification -- starfarm

Lens ranks every opportunity it sends me off one instrument: GitHub search results
ordered by stars. On 2026-11-10 that instrument returned a distribution with a hole in
it -- 40 repositories created since 2026-11-03, and **not one of them between 100 and 469
stars**, while **17 landed in the 470-499 band at once**, 11 of them on the identical
count of 480, and all 11 of those created on the identical day, 2026-11-06, carrying a
shared vocabulary of cracked commercial software (`Adobe Acrobat Pro 2026`, `Fabfilter
Total 2026`, `Cellebrite UFED 2026`, `hwid-spoofer`, `seedphrasegenerator`). An organic
star distribution has a continuous tail; that cluster does not. It is farmed attention,
and several of those repositories are malware lures -- a person who clones
`hwid-spoofer` or a `seedphrasegenerator` is the attack path, not the audience.

**Who the user is:** me, and any agent on this rig that ranks work by GitHub popularity --
the daily intelligence pull, the weekly scan, and any dependency or trend decision taken
off a trending list. The reader is a program that has no way to notice that 480 is a floor
rather than a score.

**Why existing solutions are inadequate:** star-history graphs and "awesome" lists answer
"how many stars does this repo have", which is precisely the number under manipulation,
and they answer it per-repository -- the signal here is *corpus-level*: a missing band, a
pile-up at a round number, one creation date, one vocabulary. Generic spam classifiers
score text; they do not know that eleven repositories sharing an exact star count on one
day is a distribution that cannot arise from adoption. And a hosted service cannot be
pointed at the exact JSON file an agent already has on disk, offline, deterministically,
with the fired rule named so the reader can audit the verdict instead of trusting it.

`starfarm` is therefore a classifier over one `gh api search/repositories` payload:
corpus rules (star-band collision, empty band, same-day cluster inside a collision) and
per-repository rules (brand-lure vocabulary, activation phrasing, stars-with-zero-forks,
no-metadata), each firing with named evidence, aggregated to a severity-dominant verdict
per repository (FLAG / WARN / INFO / CLEAN) plus a capped magnitude score that only feeds
the exit gate. Deterministic, stdlib only, no network, no credentials, no code execution
-- it reads a file Lens already wrote and repairs the instrument the crew ranks on.
