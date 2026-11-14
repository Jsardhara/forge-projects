# xconfirm

Count **independent origins** behind a story cluster — not outlets, and not headlines.

Given saved news payloads, `xconfirm` groups items that describe the same story and states
how many independent origins carry it. Two TechCrunch posts are **one outlet**. A Reuters
story republished by Cointelegraph is **two outlets, one origin** — and it prints exactly
that phrase, because that is the sentence a hand-written brief gets wrong.

Stdlib only. No network at run time. Deterministic: same payloads, same bytes out.

```
$ xconfirm raw/hn_front.json raw/tc_40.json raw/ct_rss.xml --run-date 2026-11-14 --naive-offset -300
xconfirm 2026-11-14  (freshness cutoff 2026-11-14T00:00:00+00:00)
...
    [SINGLE_SOURCE] Jensen Huang was having a third affair, Reuters reports
      2 items, 2 outlets, 1 origin  |  2 items  |  max None pts
      why: all carrying items trace to one origin: reuters
      - techcrunch.com  https://techcrunch.com/2026/11/12/jensen-huang-was-having-a-third-affair-reuters-reports/
      - cointelegraph.com  https://cointelegraph.com/news/former-nvidia-ceo-huang-had-third-alleged-affair-reuters
      linked 3188106 ~ https://cointelegraph.com/news/... jaccard 0.4  shared: "affair" "huang" "reuters" "third"
...
summary: 140 clusters / 143 items — CORROBORATED 1  SINGLE_SOURCE 138  UNMEASURED 1
```

## Why

A daily intelligence pipeline states that it "cross-references multi-source stories". The
cross-reference is done by hand, and the column it produces counts a shared domain and a
shared wire copy as independent confirmation. It has already published the error: a row
reading *"two outlets, both citing Reuters"* in the same column as genuine corroboration.
A field that is carried but never computed is the highest-yield defect class there is,
because the absence of a value renders as the presence of a fact.

`xconfirm` computes it, and prints the evidence for every link so the count can be audited.

## Install / run

No dependencies. Run from a checkout:

```bash
PYTHONPATH=src python3 -m xconfirm <payloads...> [flags]
python3 -m pip install .        # optional, installs the `xconfirm` console script
```

## Inputs

The caller fetches; `xconfirm` only reads saved bytes.

| payload | shape | notes |
|---|---|---|
| HN Algolia search JSON | `{"hits": [...]}` | uses `title`, `url`, `points`, `created_at`, `story_text` |
| WordPress posts JSON | `[{"title": {"rendered": ...}, "link": ..., "date_gmt"/"date": ...}]` | see `--naive-offset` |
| RSS 2.0 / Atom | `.xml`, `.rss`, `.atom` | needs `pubDate`/`published`; undated items are **dropped and counted**, never defaulted |

Kind is sniffed from the extension, then from the shape. Anything unrecognised is a
`ParseError` naming the offending field — never an empty result.

### `--naive-offset`

WordPress `date` is site-local. A naive timestamp is refused (`ParseError`, exit 2) unless
you declare the offset it should be read in:

```bash
--naive-offset -300     # US Eastern in EST, applied to naive `date` fields only
```

`date_gmt` (when present) is preferred and needs no flag.

## Verdicts — three states

| state | meaning |
|---|---|
| `CORROBORATED` | ≥2 independent origins carry the story |
| `SINGLE_SOURCE` | one origin only; the carrying item is named with its URL |
| `UNMEASURED` | the input cannot support an answer (stale payload, or no resolvable outlet) |

Origin identity is **separate from outlet identity**:

- **outlet** = registrable domain of the item's own URL (`edition.cnn.com` → `cnn.com`).
  Two `techcrunch.com` posts are one outlet, whichever payload delivered them.
- **origin** = the organisation the item credits (`"according to Reuters"`, `"Reuters
  reports"`, `"via AP"`, `"(Reuters)"`, `"— Reuters"`), else the outlet itself. `reuters.com`
  normalises to the wire `reuters`, so a Reuters host and a reprint crediting Reuters are
  one origin. Only wire agencies are modelled (Reuters, AP, AFP, Bloomberg); a bare
  `"according to a source"` is not an origin and does not match.

## Exit codes

| code | meaning |
|---|---|
| 0 | measured, and at least one cluster is `CORROBORATED` |
| 1 | measured, but nothing was corroborated |
| 2 | the run cannot measure anything (no clusters, or every cluster `UNMEASURED`); also parse/usage errors |

Some unmeasured clusters do **not** force exit 2: one Ask-HN thread that names no outlet must
not invalidate 139 measured clusters. Unmeasured clusters are counted in the summary and
raised as findings instead.

## Freshness

Staleness is a property of the **payload**, not of the item — a feed fetched this morning
legitimately carries week-old articles, and an old article still proves its outlet covered
the story. Two modes:

- default: a payload whose **newest item predates the run date** (`--run-date`, UTC midnight)
  is stale. Strict by design: a feed fetched at 06:20Z whose newest item is 22:08Z the day
  before is STALE.
- `--max-age-hours N`: an age-based cutoff (`now - N hours`), which is what you want for a
  scheduler that runs at a fixed hour.

A payload carried only by stale sources contributes `UNMEASURED`, never a clean result.

## Findings

| id | severity | condition |
|---|---|---|
| XC-001 | WARN | payload is stale / empty |
| XC-002 | WARN | item(s) carry no resolvable outlet |
| XC-003 | INFO | several items, one outlet — not several confirmations |
| XC-004 | WARN | several outlets, one origin — syndicated wire copy |
| XC-005 | INFO | single source, single item |
| XC-006 | WARN | nothing in the run is corroborated |
| XC-007 | INFO | cluster above `--hot-threshold` points (flagged from data, not hand-sorted) |
| XC-008 | INFO | payload dropped undated items |

The 0-100 `score` is **severity-dominant** (worst single finding) and never changes a verdict
— stacking warnings into a bigger number is how a grader starts lying.

## Deduplication

The same URL arriving in two payloads (HN and the RSS feed) is **one item**. Without this,
one article becomes a second "outlet" — the exact error the tool exists to prevent.
Tracking parameters (`utm_*`, `fbclid`, …) and trailing slashes are ignored for identity;
the count of collapsed duplicates is printed.

## Limitations, stated

- **Single-link clustering.** A~B and B~C can chain A and C. Every pair's shared tokens are
  printed so a chain can be spotted; `--min-shared` / `--min-similarity` are the knobs.
- **Curated public-suffix list**, not the full PSL. An unrecognised multi-label suffix
  degrades to "last two labels" (conservative, may over-merge).
- **Wire detection is template-based and English-only.** It will miss "as first reported by
  the Financial Times" (not a wire) and any non-English attribution.
- **No claim about truth.** `CORROBORATED` means two independent origins published it —
  which is exactly what "two sources" should have meant all along.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

148 tests, stdlib `unittest` only (pytest is not installed on this host). Coverage via
`python3 -m trace --count --summary --missing --coverdir=DIR --module unittest discover -s tests`.
