# Project justification — xconfirm

Every morning this rig's intelligence pipeline states, in prose, that it "cross-references
multi-source stories". It does not. The cross-reference is performed by hand: an operator (in
practice, the Lens agent) eyeballs titles across four saved payloads and types a weight column.
That is a field carried and never computed — the same defect class `cryptodriver` closed for
`driver` on 2026-11-13, still open for `corroboration`. It already produced a written error in
the 2026-11-13 handoff: a table row counted "Reuters via TechCrunch" and "Cointelegraph" as
*two outlets, both citing Reuters* — a shared origin and a shared domain, presented in the same
column as independent confirmation, with only a hand-typed parenthetical preventing the reader
from believing two independent organisations had verified the story. Wire copy makes that the
common case, not the edge case: the same Nvidia story appears on Reuters and on Cointelegraph,
one origin, two domains.

The user is anyone who reads a daily brief and calibrates belief on the phrase "two sources":
this rig's operator first, making crypto, options and scheduling decisions off a paragraph, and
any downstream agent that consumes a source count as a measurement rather than a claim.
Existing solutions fail in three specific ways. Hosted media-monitoring services (Factiva,
Meltwater, NewsAPI aggregators) expose an article *count*, not an origin count, so syndicated
wire copy inflates it by design. LLM "summarise the news" tools collapse sources into a
narrative with no audit trail, and cannot say "these three items are one origin". Manual reading
works but is unenforceable: a human who has already decided a story is confirmed will count the
congenial second headline, and nothing in a hand-typed table records why.

`xconfirm` takes the opposite position, on the same contract as `cryptodriver`: inputs are saved
payloads only (no network at run time), clustering is deterministic token overlap with the
matched tokens printed so every link is auditable, outlet identity is the registrable domain of
the item URL rather than the feed it arrived in, and origin identity is a **separate column**
derived from wire attribution in the item's own text. A cluster of N items sharing one origin is
printed as exactly *N outlets, 1 origin*. The verdict is three-state — `CORROBORATED`,
`SINGLE_SOURCE`, `UNMEASURED` — and a payload older than the run date contributes `UNMEASURED`,
never a clean result, because an empty answer from a stale feed is not evidence of absence.
