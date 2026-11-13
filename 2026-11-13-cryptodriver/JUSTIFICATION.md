# Project Justification — `cryptodriver`

A daily intelligence pipeline has carried a field called *driver* for eight consecutive
sessions and printed it as `[UNATTRIBUTED]` every time, without ever attempting to compute
it. On 2026-11-12 that habit produced a written falsehood: the brief stated *"the crypto
tape is moving with no news coverage at all"* while Cointelegraph had already published the
cause at 15:46Z — *"Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps
down."* The link (Nvidia → AI-capex risk-off → crypto beta) was the same event as the
brief's own lead story, sitting in a feed that returns HTTP 200 in one `curl` and was not
in the endpoint list. That is the highest-yield defect class available: **a field that is
carried but never computed**, where the absence of a value is silently rendered as the
presence of a fact.

The user is anyone who reads a market brief — this rig's own operator first among them,
making crypto and options decisions off a daily paragraph — plus any downstream agent that
consumes the brief's `Driver:` line as though it were a measurement. Existing solutions are
inadequate in a specific way: news-to-price correlation services are hosted, paid, and
opaque (you get a number, not an audit trail); LLM-based "explain this move" tools invent
plausible narratives and cannot be falsified; and a human reading headlines cannot be
systematically prevented from inferring causation from co-occurrence. `cryptodriver` takes
the opposite position: it will only ever say `ATTRIBUTED` when a headline in a supplied feed
**names the subject** (symbol or full name, matched as consumed token n-grams) or names a
macro driver whose transmission scope explicitly includes that subject; it emits the matched
tokens so a reader can audit the link; and when it cannot attribute it says `NO_STORY` — an
*evidenced* absence with the feed's freshness stated — never a silent default and never a
guess. A stale feed is reported as such, because "no story" from a feed that predates the
price window is not evidence of anything.

The calibration cases ship with the build and both are real: today's tape has XMR at −8.65%
as the largest non-stable move with no privacy-coin headline anywhere in the feed (the
correct answer is `NO_STORY`, and inferring the Nvidia story onto Monero is exactly the
mistake the tool exists to refuse), while BTC at −6.85% is `ATTRIBUTED` to a named headline
with a timestamp and a URL.
