# deadline

Hours-to-due from a local iCalendar feed, with the **state of the clock** named.

A daily briefing that prints "due in 22h" and cannot show where that number came from is
a claim, not a measurement. `deadline` reads an `.ics` file (plus an optional override
file), and for every item it says which of three things is actually true:

| state | meaning |
|---|---|
| `CLOCK_VERIFIED` | a real clock exists — a `Due 11/15/2026 11:59 PM` line in the item's own description, a zoned/UTC `DTSTART`, or an operator override that names its source |
| `CLOCK_UNVERIFIED` | only a **date** is known. The date is printed and **no hour is invented** |
| `CANNOT_MEASURE` | the item cannot support a conclusion — a floating local time with no zone, or a zone this host cannot resolve |

Every item is `OPEN`. The feed carries no completion state and no Canvas API token
exists on this host, so guessing at "done" would be a fabrication.

## Install

Nothing to install: standard library only, Python 3.9+ (uses `zoneinfo`).

```
cd 2026-11-15-deadline
PYTHONPATH=src python3 -m deadline path/to/feed.ics --now 2026-11-15T06:20:00Z
```

## Usage

```
deadline FEED.ics --now ISO8601 [--clocks clocks.tsv] [--due-zone America/New_York]
                  [--window-hours 48] [--stale-hours 24] [--feed-synced-at ISO8601]
                  [--overdue-hours 168] [--json]
```

* `--now` is **mandatory and must carry a UTC offset** (`Z` or `+HH:MM`). A naive
  timestamp is refused with exit 2: assuming a zone is how an eight-hour error gets
  published as fact.
* `--feed-synced-at` is the instant the feed was last **fetched**, with a UTC offset.
  It overrides the sync stamp and the `.ics` mtime, which keeps the tool testable
  without the vault. Left out (the normal case), freshness is read from the sync stamp
  beside the feed — `canvas-feed-sync.json`'s `synced_at`, written by
  `~/.hermes/scripts/canvas_feed.py` — and only then from the file's mtime.
* `--due-zone` is the zone an unqualified `Due 11/15/2026 11:59 PM` is written in.
  Default `America/New_York`; it is applied through `zoneinfo`, so EST/EDT is handled.
* `--clocks` takes `uid<TAB>ISO8601Z<TAB>source` rows. A row without an offset is
  refused by line number. Duplicate uids warn and the first wins. A row whose uid is not
  in the feed is reported as `DL-006` — an override that verifies nothing.
* `--json` emits the same numbers for a downstream agent.

### Example

```
$ PYTHONPATH=src python3 -m deadline canvas-feed.ics --now 2026-11-15T06:20:00Z
 22.7h  CLOCK_VERIFIED   event-assignment-96480       Project description [INFO-103-903 - FA 26-27]
        due 2026-11-16T04:59Z  clock: feed description
        OPEN
    --  CLOCK_UNVERIFIED  event-assignment-96425       Quiz 7 [INFO-103-903 - FA 26-27]
        dated 2026-11-15  clock unknown -- no hour is invented
        OPEN
```

## Exit codes

| code | meaning |
|---|---|
| `0` | nothing inside the window, nothing recently overdue, no flag |
| `1` | something needs a human — an item inside the window, a recently overdue item, or any `FLAG` |
| `2` | **it could not measure** — a stale feed, zero measurable items, no events, a bad `--now`, an unreadable clock file. `2` outranks `1` |

## Rules

| code | severity | fires when |
|---|---|---|
| `DL-001` | FLAG | a verified item is due inside `--window-hours`, with the hours printed |
| `DL-002` | FLAG | a verified item passed its time less than `--overdue-hours` ago — still `OPEN`, state unknown |
| `DL-003` | FLAG | a date-only item lands today, yesterday, or inside the day window — the hour is unknown, so it may already be due |
| `DL-004` | FLAG | the feed's **fetch** (sync stamp, then `.ics` mtime, then `--feed-synced-at`) is older than `--stale-hours` — the item set is unmeasured |
| `DL-005` | WARN | a clock override disagrees with the feed's own `DTSTART` by more than an hour |
| `DL-006` | WARN | a clock override names a uid that is not in the feed |
| `DL-007` | FLAG | one uid appears twice in the feed |
| `DL-008` | FLAG | an item cannot be measured, with the reason |
| `DL-009` | INFO | how many items beyond the horizon carry an unverified clock |

Severity is the worst **single** finding: stacked warnings never promote to a flag. The
capped score (`50` per flag, `20` per warn) is a magnitude for a gate, never a verdict.

Two horizons exist so the report stays readable: an item three weeks overdue is history,
not a task. It stays in the table with its true hours; it stops being a finding.

## Decisions this tool makes, and why

1. **Freshness is a property of the FETCH, not of item metadata.** Canvas stamps
   `DTSTAMP` with each item's last-modified time, not with the sync time. On 2026-11-25
   the feed was re-synced at 05:42Z with 55 items (60 the day before) while its newest
   `DTSTAMP` read 2026-11-24T03:34Z; ageing the item metadata called that hour-old feed
   STALE and every report printed UNMEASURED. The gate now reads, in order, an explicit
   `--feed-synced-at`, the `canvas-feed-sync.json` `synced_at` beside the feed, then the
   `.ics` mtime. `DTSTAMP` survives only as a consistency warning: a fresh fetch with old
   stamps is **fresh**, with a note saying why. A feed with no fetch evidence at all is
   STALE, never assumed good — silence is not a clean week.
2. **A floating `DTSTART` is `CANNOT_MEASURE`, not "probably local time".** The repo's
   own feeds contain `DTSTART;TZID=America/New_York` (resolvable) and bare
   `DTSTART:20261205T050000` (not). Guessing UTC for the second one shifts it five hours.
3. **`DTSTART;VALUE=DATE;VALUE=DATE:` is tolerated.** Canvas writes the parameter twice;
   a strict parser rejects the whole feed on it.
4. **A fold at a word boundary eats the space.** RFC 5545 consumes the single whitespace
   character that marks a fold, so `"Due on" + "12/04/2026"` reassembles as
   `"Due on12/04/2026"`. The due-scan tolerates that instead of silently missing the
   clock.
5. **No "done" state, ever.** Completion lives behind an API this host has no token for.
6. **`--overdue-hours` and `--stale-hours` exist** so an operator can widen the net
   without editing code.

## Tests

```
cd 2026-11-15-deadline
PYTHONPATH=src python3 -m unittest discover -s tests
```

Standard library `unittest` only — `pytest` is not installed on this host.

## Layout

```
src/deadline/model.py     .ics read + unfold + DateSpec (date / utc / zoned / floating / malformed)
src/deadline/clocks.py    due-line extraction, --clocks TSV, zone resolution
src/deadline/measure.py   RawEvent -> Item, three states, staleness, hour formatting
src/deadline/rules.py     DL-001..DL-009, severity-dominant
src/deadline/verdict.py   summary, score, fail-closed exit code
src/deadline/render.py    human table          report.py  JSON payload
src/deadline/cli.py       argv, refusals as messages (never tracebacks)
```
