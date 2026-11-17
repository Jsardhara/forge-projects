# Project Justification — agentguard

Agents now take consequential actions — they run shell commands, read files from a home
directory, POST to endpoints — and on this host eight Hermes agent profiles do exactly that,
several hundred times a day. What exists afterwards is a log: a JSONL dump of `ts, agent, tool,
args` and a tool result. Nobody reads it. The one question an operator actually has to answer,
after the fact and usually after an incident, is *"what did this agent do that a human must
review?"* — and nothing in this repo answers it from a log.

The nearest prior art is `mcp-shield` (2026-06-19), and it is not a duplicate but it is
instructive, because its own audit record cannot answer the question. `AuditEvent` stores
`arguments_hash` (`src/mcp_shield/audit.py:36`) and `AuditLogger.log()` computes it at line 88 —
the arguments themselves are hashed and thrown away. The stored event is *a hash of the action*,
not the action. Its `PolicyRule` matches only on `agent_pattern` / `tool_pattern` /
`server_pattern` (`policy.py:33-38`), never on argument content, and its whole notion of
dangerous content is five substrings in `_calculate_risk` (`policy.py:208-215`). It is also a
runtime library: you must wire `MCPShield().check(...)` into your agent *before* the call. Every
operator who has logs today has them because they had no governance yesterday.

`2026-06-03-ai-agent-sandbox` has an "Audit Logger" with the same runtime posture.
`2026-06-17-agentiam` ties actions to identities in an append-only log, also as a library you
adopt. `2026-07-16-tokenaudit` reads agent transcripts and is the closest ingestion precedent —
it proves the reader shape works — but it counts tokens, not actions; it will tell you a session
cost $1.40 and never that the agent ran `rm -rf` outside its workspace. `2026-08-29-memguard`
scans memory files, and its README says plainly that "runtime tool-call governors police
execution" — the opposite boundary. `2026-06-08-agent-pulse` renders a dashboard over JSONL and
has no rule concept at all (`grep -rn "rule|policy|danger|risk" src/` = 0 hits).

The gap is a *post-hoc* reader: point it at the log you already have, apply a rule set that can
see the arguments, and produce a ranked list of what a human should look at — plus an exit code
so CI can hold a build. The user is the operator or the reviewer of an agent fleet: the person
who has to sign off that yesterday's autonomous run was acceptable, and who currently reads
nothing. And because an audit that scans 60% of a log and prints "clean" is worse than no audit,
the tool reports its own coverage and refuses to call an unmeasured run clear.
