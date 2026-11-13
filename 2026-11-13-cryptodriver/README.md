# cryptodriver

Attribute a crypto price move to a headline — or say, with evidence, that there is no story.

Built for a daily intelligence pipeline that carried a field called *driver* for eight
sessions and printed it as `[UNATTRIBUTED]` every time without ever computing it. On
2026-11-12 that habit produced a written falsehood: a brief said "the crypto tape is moving
with no news coverage at all" while Cointelegraph had published the cause at 15:46Z —
*"Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down."*

`cryptodriver` closes that gap. It reads saved payloads only (no network at run time), names
the move, and then either points at a headline that **names** the subject or declares an
evidenced `NO_STORY`.

## What it will not do

- **No causation from co-occurrence.** An Nvidia headline explains crypto beta; it does not
  explain a Monero sell-off. Each macro driver declares the subjects it may explain, and a
  macro story is refused outright when the tape is not moving broadly with the subject.
- **No silent default.** `NO_STORY` is an evidenced absence with the feed's freshness
  printed beside it. If the feed predates the price window, the verdict says so and marks
  the absence as *not* evidence.
- **No guessing when it cannot measure.** No feed, an empty feed, an unparseable feed, or a
  tape that is not today's all exit `2` — never `0`.

## Install / run

Standard library only, Python 3.9+.

```bash
cd 2026-11-13-cryptodriver
PYTHONPATH=src python3 -m cryptodriver TAPE.json --feed FEED.xml
```

## Inputs

| argument | shape |
|---|---|
| `TAPE` (positional) | CoinGecko `/coins/markets` JSON array (`symbol`, `name`, `current_price`, `price_change_percentage_24h`, `last_updated`) |
| `--feed PATH` | RSS 2.0 or Atom payload; repeatable |
| `--fng PATH` | Fear & Greed JSON — printed as context, never used in the verdict |

## Options

```
--subject SYMBOL         explain this coin instead of the largest non-stable move
--window-hours N         price window (default 24)
--max-tape-age-hours N   refuse a tape older than this (default 6)
--materiality N          a move at or above this % is material (default 5)
--breadth-min N          share of the tape that must move with the leader before a
                         macro driver counts (default 0.6)
--now ISO8601            reference instant (default: now, UTC)
--format text|json       output shape
```

## Verdicts and exit codes

| verdict | exit | meaning |
|---|---|---|
| `ATTRIBUTED` | 0 | a supplied headline names the subject, or a macro driver in scope |
| `NO_STORY` | 1 | feeds fresh and clean — an evidenced absence |
| `CANNOT_MEASURE` | 2 | no feed, empty feed, unreadable feed, or a stale tape |

A usage error (missing `--feed`, unknown `--subject`, unreadable file) also exits `2` with a
one-line reason on stderr — never a traceback.

## Findings

| code | severity | meaning |
|---|---|---|
| `CD-001` | INFO | the move is attributed to a named headline; corroborating headlines are counted |
| `CD-002` | INFO | a macro driver matched, with its channel and declared scope |
| `CD-003` | WARN/INFO | no in-window headline names the subject (WARN when the move is material) |
| `CD-004` | FLAG | the newest feed item predates the price window |
| `CD-005` | FLAG | the tape is older than `--max-tape-age-hours` |
| `CD-006` | FLAG | no feed, or a feed with no dated items |
| `CD-007` | WARN | rows with no 24h change that cannot be ranked |
| `CD-008` | WARN | a macro driver was refused because the tape is not moving broadly |

Severity is severity-dominant: the worst single finding, never a promotion from stacked
warnings. The 0–100 score is a capped magnitude for the reader; it never changes the verdict.

## Calibration on real data (2026-11-13)

```bash
# largest non-stable move is XMR at -8.65%, and no headline names it
PYTHONPATH=src python3 -m cryptodriver raw/cg.json --feed raw/ct_1113.xml --feed raw/bn_1113.xml
#   verdict: NO_STORY  -> exit 1

# the same tape, asked about BTC
PYTHONPATH=src python3 -m cryptodriver raw/cg.json --feed raw/ct_1113.xml --subject btc
#   verdict: ATTRIBUTED -> exit 0
#   CD-001 "Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down"
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

Coverage without third-party tooling:

```bash
PYTHONPATH=src python3 -m trace --count --summary --missing --coverdir=cover \
  --module unittest discover -s tests
```

## Limits, stated plainly

- Matching is token n-gram overlap plus a curated driver table. It cannot tell a headline
  that *explains* a move from one that merely *mentions* the subject — it ranks the best
  candidate and counts the rest as corroboration.
- The driver scope table is a judgement call, not a fitted model. It is deliberately
  conservative: a macro story never attributes a privacy-coin move.
- No network. Fetching stays the caller's business.
- One price window, one feed set. It does not look back across days.

## Licence

Same as the containing repository.
