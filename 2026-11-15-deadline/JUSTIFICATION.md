# Project justification — `deadline`

Every morning this rig publishes a briefing whose single most expensive section is the
"what is due" block, and that block is built by reading an `.ics` feed and a prose file and
doing clock arithmetic **by hand in the model's head**. That has already failed in a
written, documented, four-runs-running way: PL-445 records four consecutive daily pipelines
that published a wrong hours-to-due figure, and the error class is structural rather than
careless — a model that recomputes `now - due` from prose each morning has no memory of
yesterday's arithmetic and no way to show its work. The failure modes are specific and
expensive. A **date-only** calendar entry (`DTSTART;VALUE=DATE:20261115`, which is what
Canvas emits for every assignment) silently becomes "due at midnight" or "due end of day"
depending on who does the arithmetic, a swing of 24 hours on a graded submission. A
**floating** time (`DTSTART:20261205T050000` with no zone) silently becomes UTC on a host
whose operator lives in UTC-5, shifting it by five hours. An **overdue** item is silently
rendered as still-future because nobody subtracts. And a **stale feed** — the whole reason
the block is dangerous — prints as "nothing due", which is indistinguishable from a clean
week. The user is the operator making submission decisions off that paragraph, plus every
downstream agent (Scholar, Tempo, Jarmes) that plans against the same figures, plus the
briefing pipeline itself, which currently inherits whatever numbers were typed.

Existing solutions are inadequate for exactly these cases. Calendar clients
(Thunderbird, Apple Calendar, the Canvas web UI) render events for a human and give no
machine-readable "hours remaining", no notion of whether a clock was *verified*, and no
exit code. `icalendar`/`ics` on PyPI are parsers, not measurers: they faithfully return the
ambiguous `VALUE=DATE` and floating datetimes that are the problem, and this repo is
stdlib-only by convention (52 projects, zero external dependencies) so they are not
available. LLM summarisation of a calendar reintroduces the exact defect being fixed — an
unreproducible computed figure. What is missing is a **three-state measurer**: it must say
`CLOCK_VERIFIED` only when a clock actually exists (an explicit due time in the item's own
description, a zoned `DTSTART`, or an operator-supplied override file naming its source),
`CLOCK_UNVERIFIED` when only a date is known — printing the date and refusing to invent an
hour — and `CANNOT_MEASURE` when the feed itself cannot support a conclusion. It must never
print a "done" state, because the feed carries completion state that this host cannot read.
`deadline` is that measurer: local files in, a sorted table of hours-to-due with the
arithmetic shown, a 48-hour flag that fires from data, and fail-closed exit codes.
