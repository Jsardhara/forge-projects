# Project justification - `pricebasis`

## The real problem

A daily "alert me when an LLM price changes" loop is only as good as the number it stores.
The number is not the price. The price is a *number plus a basis*: a unit (per token, per
1K tokens, per 1M tokens, per character), a token class (input, cached input, cache write,
output), a serving mode (standard, batch, priority, flex), a context tier (one rate below
a threshold, another above it), and a currency. Drop any of those and the diff starts
inventing events that did not happen:

- A vendor switching its published unit from per-1K to per-1M produces a **1000x "price
  cut"** with no price change at all.
- A batch rate compared against a standard rate produces a phantom **50% cut**.
- A long-context tier replacing a base tier reads as **the model being retired**.
- A cached-input cut is reported as a general price cut, while the actual cost of a
  workload that is 80% cache hits does not move the way the headline says.
- A rename (`Fable 5` -> `GPT-5.6 Sol`) reads as one model retired plus one model added,
  and any "cheapest model" ranking silently reorders.
- A "cost per unit of work" column filled from each vendor's own published task-cost
  figure compares numbers computed over different tasks with different token mixes.

## Why the existing solution does not cover it

`2026-06-26-pricewatch` in this repo is the closest prior art and is **left untouched**.
Read against today's requirement it has a specific, load-bearing gap:

- `ModelPricing` carries exactly two price fields, `input_price_per_mtok` and
  `output_price_per_mtok` (`src/pricewatch/models.py`). The string `cache` appears **zero**
  times in `src/` -- so the price Lens reports as "cut hardest" (cached input) is invisible
  to it.
- There is no unit field, no serving mode, and no context tier. `Tier` in pricewatch is a
  *marketing* segment (FLAGSHIP/MID/FAST/REASONING), not a pricing tier.
- `blended_price` is `(input + output) / 2` -- a 50/50 mix invented in a property, which is
  precisely the "cost per unit of work" claim a reader would trust.
- `providers.py` holds **hardcoded seed rows** (`gpt-4o`, `claude-opus-4`, ...). There is
  no fetch path anywhere in `src/` -- it has never read a real published price sheet.
- `detect_changes` only emits `NEW_MODEL` for a row it has not seen; a model that
  disappears produces nothing at all.

So the gap is not "a price watcher". The gap is **a differ that will not compare two
numbers whose bases differ, and that states when it cannot measure instead of emitting a
percentage.**

## Who the user is

Whoever is holding the routing decision: the person who has to answer "is the hosted lane
still affordable this week, and did that cut apply to the tokens I actually send?" They
have two saved price sheets and a declared workload mix, and they need a dated changelog
they can defend in a review -- not a chart of a blended average.

## Why this is a tool and not a dashboard

Lens's brief says ship the diff loop first and treat the dashboard as optional. The diff
loop is the part that can be wrong in a way nobody notices. `pricebasis` is offline,
stdlib-only, reads saved sheets (no network at run time), and exits fail-closed so an
unmeasured run cannot be read as an all-clear.
