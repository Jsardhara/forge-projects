# pricebasis

**Diff two LLM price sheets without ever comparing numbers whose bases differ.**

A price is not a number. It is a number plus a *basis*: a unit (per token, per 1K
tokens, per 1M tokens, per character), a token class (input, cached input, cache write,
output), a serving mode (standard, batch, priority, flex), a context tier (a rate below a
threshold and another above it), and a currency. Drop any component and a daily "alert me
when a price changes" loop starts manufacturing events that never happened.

`pricebasis` reads two saved sheets, converts every price to one canonical unit, and
refuses to compute a percentage when the basis moved. When it cannot measure something it
says so and exits non-zero, because an unmeasured run that reads as an all-clear is worse
than no run at all.

## Why this exists

The closest prior art in this repo, `2026-06-26-pricewatch`, stores exactly two numbers per
model (`input_price_per_mtok`, `output_price_per_mtok`) and never mentions `cache` anywhere
in `src/`. It cannot see a cached-input cut -- the component that price cuts are usually
aimed at -- cannot tell a batch rate from a standard rate, has no context tier, and derives
a "blended price" from a 50/50 input/output split invented in a property. Its prices are
hardcoded seed rows; there is no fetch path.

`pricebasis` is the layer underneath that: the part that decides whether two numbers are
comparable at all. It is offline, stdlib-only, reads saved sheets, and never touches the
network at run time.

## The five things it will not do

1. **Compare across a unit switch.** `0.015` per 1K tokens and `15.0` per 1M tokens are the
   same price. A differ that stores the number and not the unit reports a 1000x cut.
2. **Compare a batch rate to a standard rate.** That is a 50% "cut" that exists only in the
   comparison.
3. **Compare across a context tier.** A base row replaced by an `above:200000` row is a
   `REBASED` event, not a retirement plus an arrival.
4. **Convert characters to tokens.** A per-character price with no declared
   `chars_per_token` is `UNMEASURED`, not zero and not a guess.
5. **Substitute one token class for another when costing a workload.** A row that does not
   price cached input does not get the input price in its place, and does not get zero.

## Install and run

Python 3.11+, no dependencies.

```bash
cd 2026-11-16-pricebasis
PYTHONPATH=src python3 -m pricebasis compare --old old.json --new new.json
```

## Two input shapes

### Native sheet

```json
{
  "sheet": "acme-pricing",
  "fetched_at": "2026-11-08T00:00:00Z",
  "unit": "per_1m_tokens",
  "currency": "USD",
  "rows": [
    {
      "model": "acme/opus-5.5",
      "vendor": "acme",
      "display_name": "Opus 5.5",
      "input": 3.0,
      "cached_input": 0.3,
      "cache_write": 3.75,
      "output": 15.0,
      "serving": "standard",
      "tier": "base",
      "vendor_claimed_task_cost": 1.67
    }
  ]
}
```

`unit` and `currency` are inherited from the sheet and may be overridden per row. An
unstated unit or currency is not defaulted -- the row is reported as unmeasured with the
reason.

### LiteLLM table

A `model_prices_and_context_window.json` payload is detected automatically. Its field names
declare USD and per-token, so those two basis components are stated by the format rather
than assumed: `input_cost_per_token` becomes `input` at `per_token`, and an entry carrying
only `*_batches` fields is read as a `batch` row. An entry with no token price at all is
kept and labelled, not dropped.

## Commands

### `compare`

```bash
PYTHONPATH=src python3 -m pricebasis compare \
  --old prices-1108.json --new prices-1115.json \
  --sheet-name litellm-public \
  --old-fetched-at 2026-11-08T04:32:42Z \
  --new-fetched-at 2026-11-15T00:28:42Z \
  --workload input=20000,cached_input=80000,output=8000 \
  --changelog prices.jsonl --date 2026-11-15
```

| flag | meaning |
|---|---|
| `--sheet-name` | stamp both sides with one identity; two different sheet names are refused |
| `--workload` | token mix per task, used for the cost-per-task column |
| `--chars-per-token` | required to convert a per-character price |
| `--alias old=new` | declare that a renamed model is the same model; repeatable |
| `--tolerance` | relative change below this is float noise (default `1e-9`) |
| `--changelog` | append-only JSONL of dated events, idempotent per event |
| `--format` | `text` or `json` |

### `normalize`

One row per model, every price in USD per 1M tokens, with the declared unit printed
alongside. This is the table a human reads before trusting any diff.

```bash
PYTHONPATH=src python3 -m pricebasis normalize --sheet prices.json --format json
```

## Rules

| rule | name | severity | fires when |
|---|---|---|---|
| PB-001 | PRICE_UP | FLAG | a class got more expensive |
| PB-002 | PRICE_DOWN | INFO | a class got cheaper (a change, not a risk) |
| PB-003 | REBASED | FLAG | the basis moved; the percentage is withheld |
| PB-004 | RETIRED | WARN | a model is gone from the sheet |
| PB-005 | ADDED | INFO | a model is new in the sheet |
| PB-006 | RENAMED | INFO | a model id changed and continuity was assumed |
| PB-007 | WORK_COST_UNMEASURABLE | WARN | the declared workload needs a class this row does not price |
| PB-008 | VENDOR_CLAIM_UNCOMPARABLE | INFO | a vendor-claimed task cost was carried and excluded |
| PB-009 | UNIT_UNMEASURED | WARN | a row's basis could not be converted |

The verdict is **severity-dominant**: it is the worst single finding, so stacked warnings
never promote themselves to a flag. The 0-100 score is a magnitude figure that feeds only
the gate, never a verdict.

## Exit codes

| code | meaning |
|---|---|
| `0` | compared, nothing changed |
| `1` | a change was found (including a cut -- a cut is still an alert) |
| `2` | could not measure: unreadable sheet, mismatched sheet names, nothing comparable, bad workload |

`2` outranks `1`: a run that could not measure is never allowed to read as a clean one.
Row-level unmeasurability does not force `2` (one per-character row should not mask a real
price rise across five thousand rows) -- it is counted in the summary and raised as PB-009.

## Cost per unit of work

The cost-per-task column is computed from the sheet's own prices and the workload you
declare. A vendor's published "cost per task" figure is carried separately as
`vendor_claimed_task_cost` and is never used for ranking: two vendors' task figures are
computed over different tasks with different token mixes, so they are not comparable, and
the tool says so on every run where one appears.

## Tests

```bash
cd 2026-11-16-pricebasis
PYTHONPATH=src python3 -m unittest discover -s tests
```

137 tests. Coverage via stdlib trace (`python3 -m trace --count --summary --module
unittest discover -s tests`) is 90.6-100% per module.

## License

Same as the rest of this repo: personal tooling, no warranty.
