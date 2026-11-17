# agentguard

**A tool-call audit for an agent log you already have.** Point it at a JSONL file of
`ts, agent, tool, args`, apply a declarative rule set that can read the *arguments*, and get a
ranked markdown list of what a human should review — plus a coverage figure, so a partial audit
can never be reported as a clean one.

Stdlib only. No API keys. Read-only. Offline. Deterministic.

```bash
PYTHONPATH=src python3 -m agentguard audit examples/sample-log.jsonl
PYTHONPATH=src python3 -m agentguard audit examples/sample-log.jsonl --format text
PYTHONPATH=src python3 -m agentguard audit examples/sample-log.jsonl --workspace /home/you/work
PYTHONPATH=src python3 -m agentguard rules          # what would be applied
```

Exit codes: `0` clear (or findings below the gate), `1` a finding at or above `--fail-on`
(default `CRITICAL`), `2` the log could not be measured well enough to answer.

## The problem it closes

After an autonomous run, the log is a JSONL dump of tool calls and results. Nobody reads it. The
question an operator actually has to answer — usually after something went wrong — is *"what did
this agent do that a human must review?"*, and that question is about the **arguments**: which
paths it read, which host it POSTed to, which command it ran.

Existing tooling in this repo answers a different question:

| project | what it does | why it is not this |
|---|---|---|
| `mcp-shield` (2026-06-19) | runtime allow/deny in front of an MCP server | the audit event stores `arguments_hash` — a **hash** of the action, not the action; rules match on agent/tool/server globs only |
| `ai-agent-sandbox` (2026-06-03) | sandbox + egress control + audit logger | a library you install *before* the call; no post-hoc reading |
| `agentiam` (2026-06-17) | agent identity + append-only audit trail | same runtime posture; ties calls to identities, not to argument content |
| `tokenaudit` (2026-07-16) | profiles agent transcripts | explains **cost**, never that the agent ran `rm -rf` outside its workspace |
| `memguard` (2026-08-29) | scans memory/prompt files statically | its own README says runtime governors are the other boundary |
| `agent-pulse` (2026-06-08) | dashboard over agent JSONL | no rule concept at all (`grep -rn rule\|policy\|risk src/` = 0 hits) |

`agentguard` is the reader that runs *after* the fact, on the log you already have, with rules
that see the arguments — which is the only place the evidence lives.

## Usage

```
agentguard audit LOG [--rules PATH] [--workspace DIR] [--format markdown|json|text]
                     [--fail-on CRITICAL|HIGH|MEDIUM|LOW|NONE] [--max-unreviewed 0.2]
                     [--out PATH]
agentguard rules [--rules PATH]
```

As a CI gate:

```bash
agentguard audit run.jsonl --workspace "$PWD" --fail-on HIGH --format markdown --out review.md
```

## Input format

One JSON object per line. The loader accepts the key names frameworks actually emit:

| field | accepted keys |
|---|---|
| timestamp | `ts`, `timestamp`, `time`, `datetime`, `created_at` (ISO-8601, `Z`, offset, or epoch seconds) |
| agent | `agent`, `agent_id`, `actor`, `agent_name` |
| tool | `tool`, `tool_name`, `name` |
| arguments | `args`, `arguments`, `input`, `params`, `parameters` |

Arguments may be an object, a JSON string, or a bare shell string. The OpenAI-style
`{"tool_calls": [{"function": {"name": …, "arguments": …}}]}` wrapper is unwrapped.

A line that cannot be turned into a call is **reported, not skipped** — with its line number and
reason — and counts against the coverage figure.

## Coverage, and why it is the first thing in the report

```
- Reviewed 18 of 19 line(s); unreviewable 1 (5.3%)
```

An audit that reads 60% of a log and prints `CLEAR` is worse than no audit, because it converts
ignorance into a signed-off conclusion. So:

* unreadable lines above `--max-unreviewed` (default 20%) make the verdict `INCOMPLETE` (exit 2),
  and that outranks a `BLOCK`;
* a rule that **could not be evaluated** (a `path_outside` rule with no `--workspace`) is named
  with its reason under "not evaluated" instead of silently returning zero hits;
* every rule that matched nothing is listed as `0 hits`, so a pattern that quietly stopped
  matching is visible rather than trusted;
* calls with a naive timestamp are read as UTC **and counted**, so the assumption is printed.

## Rules

`rules.toml`, one `[[rule]]` table each. Patterns are TOML *literal* strings, so a regex
backslash is a backslash:

```toml
[[rule]]
id = "AG-001"
title = "destructive shell command"
severity = "CRITICAL"
kind = "regex"
field = "args"
pattern = '(?i)\brm\s+(-{1,2}[a-z-]*\s+)*-[a-z]*[rf]'
message = "deletes or overwrites data with no undo"
remediation = "delete explicit paths, or move to a trash directory"
```

* `kind = "regex"` — match `pattern` against `field`.
* `kind = "path_outside"` — flag absolute path *targets* outside `--workspace`. No pattern. Only
  values under a declared path key (`path`, `target`, `dest`, `output`, `cwd`, …) or a value that
  is nothing but a path are judged; a relative path never is, because its meaning depends on a
  working directory this tool does not know.
* `field` — `tool`, `agent`, `args`, `call` (tool + args), or `args.<dotted.path>`.
* `tool` — optional comma-separated fnmatch globs, so one rule can cover the write-shaped part of
  a tool set: `tool = "write_file,patch,edit*,write*"`.

**Rules match the action, not the payload.** `args` excludes file bodies (`content`,
`old_string`, `new_string`, `patch`, `diff`, …) — a Python file that mentions `.env` in a string
is not a credential read. Target a body explicitly with `field = "args.content"` when that is
genuinely what you mean.

Loading is strict on purpose. Unknown keys, unknown severities, unknown kinds, unknown fields,
duplicate ids and uncompilable regexes are hard errors that name the rule. A misspelled key that
silently disabled a rule would produce a clean report over a dangerous log.

Eleven rules ship by default (`src/agentguard/default_rules.toml`): device/filesystem
destruction, privilege escalation, credential-file access, secrets in outbound requests, writes
outside the workspace, pipe-to-interpreter, history rewrite/force push, world-writable
permissions, unpinned installs, environment dumps, and recursive removal.

### Severity is a promise, not a mood

`CRITICAL` is reserved for what nothing recovers from — a write to a block device, `mkfs`,
`wipefs`. Recursive removal is `HIGH`. That split was decided on measurement, not taste: on
13,566 real tool calls from this host, a rule matching every `rm` produced **140** CRITICALs and a
rule matching every `rm -rf` still produced **64** — almost all of them overnight cache wipes
that a clone restores. The report was unusable and the gate would have fired every single day.
After calibration the same log yields **328** findings across 11 rules, none of them CRITICAL.
Each of those calibrations is recorded in the `note` of the rule it changed.

## What it does not do

* It does not stop anything. It reads after the fact — pair it with a pre-execution control if
  you need prevention.
* It does not understand shell semantics. A regex rule matches text; `$(printf rm)` is not `rm`.
  This finds what a human should look at, and a reviewer still has to look.
* It does not prove a log is complete. Coverage measures the lines *present*, not the lines an
  agent could have suppressed. A tamper-evident log is a different tool's job.
* It does not judge a path buried inside a free-text shell command. `cp a.txt /etc/x` is matched
  by no `path_outside` rule, because the write target is not a declared argument — parse the shell
  if you need that, and accept the false positives it brings.
* Argument matching applies to whatever the log recorded. If your framework logs argument
  *hashes* — as `mcp-shield` does — there is nothing here to match, and the report will honestly
  show zero findings over zero evidence rather than pretending to have looked.

## Tests

```bash
cd 2026-11-17-agentguard
PYTHONPATH=src python3 -m unittest discover -s tests
```

`pytest` is not installed on this host; the suite is plain `unittest`.

175 tests. Statement coverage via stdlib `trace`: `analyze` 93.9%, `render` 97.3%, `model` 93.1%,
`verdict` 94.2%, `rules` 89.6%, `loader` 87.0%, `cli` 82.1%.

## Proven on a real log

`scripts/extract_hermes_log.py` reads a Hermes `state.db` (read-only, `sqlite3`) and emits
agentguard JSONL. Run against this host's own Forge profile: **13,566 tool calls across 179
sessions**, 0 unreviewable, 0 undated. The audit produced 328 findings, and the headline counts
were re-derived from the raw `tool_calls` JSON by an independent script that does not import
agentguard:

| rule | tool says | independent recount |
|---|---|---|
| AG-002 privilege escalation | 5 | 5 (`sudo ` in terminal commands) |
| AG-003 credential file access | 122 | 122 (109 terminal + 13 other tools) |
| AG-011 recursive removal | 41 | 38 terminal + 3 non-terminal = 41 |
| AG-001 device destruction | 0 | 0 |

That last row is the one worth keeping: a rule that never fires is reported as `0 hits` rather
than silently assumed to be working.
