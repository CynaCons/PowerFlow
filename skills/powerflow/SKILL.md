---
name: powerflow
description: Set up and run a project the PowerFlow way - start a project (PRD, PLAN.md through powerplan, AGENTS.md), operate the plan, keep memories and decisions, cut a release, audit a repo for drift. Use when the user starts a new project, asks "what's next", "where are we", "release" or "audit". For building, fixing or changing something, use the flow skill.
---

# PowerFlow

The ground rules around the engine. **powerplan** writes PLAN.md — nobody else
does. **PowerSpawn** spawns workers and logs them — the coordinator verifies.
Everything else here is how to use those two well. Scripts: `scripts/stamp.py`
(start a project), `scripts/audit.py` (measure drift). References, read when
the section says so: `references/workers.md`, `references/release.md`,
`references/smoke.md`.

## 1. Start a project

Look before asking: `package.json` scripts, `src-tauri/`, `pyproject.toml`
tell you the stack, the commands and the version source. Then one round of
questions for what is left — name, one-liner, platform, the canonical
`dev / smoke / test / typecheck / e2e` commands (an honest `echo "no e2e yet"`
beats an invented script), `showcase: required|optional`. Save the answers to
`.powerflow/init.json` and stamp:

```bash
python <skill>/scripts/stamp.py --target <repo> --answers <repo>/.powerflow/init.json
```

That writes PRD skeleton, AGENTS.md, CLAUDE.md shim, `docs/srs/README.md`,
`.mcp.json` (powerplan; `uvx` or `python -m`), `.claude/settings.local.json`
(project powerplan disabled when the plugin already provides it), `.gitignore`,
`docs/agents/memories/`. It never writes PLAN.md and never overwrites a file
that carries project state. A repo that already has a PLAN.md is a retrofit:
§6, not a stamp.

Then create the plan **through powerplan** (§2): `create_plan` (no seed
major), `append_prose` with the Current Status header, `create_major v0.1`,
`create_iteration v0.1.0`, `add_tasks` (PRD · decisions · scaffold · first SRS
· `Smoke test: <smoke_command> launches with zero console errors`),
`start_iteration`, `check_plan`. Then the **PRD conversation** — the one time
PRD.md is written (D10): problem, users, principles, shape (in / out of v1),
stack, quality bar, non-goals, decisions to record, success criteria; the
owner's words, no padding. Commit `chore: PowerFlow scaffold`. Ask before
pushing.

## 2. The plan — powerplan

PLAN.md is the operational backbone and the session's memory. It is written
**only through powerplan tools**; a hand edit is a process violation because
every project where agents edited the plan freeform ended with stale headers
and "COMPLETE" stamped without proof. Format, produced by the tools:
`## vX.Y — Major` · `### vX.Y.Z — Iteration` · `**Goal:**` one sentence ·
`- [ ]` checkboxes only · last task `Smoke test: …` · `## Backlog` last ·
header `## Current Status` = "the last heading not marked COMPLETE" (never a
version number).

| Need | Tool |
|---|---|
| What are we doing, where does it sit | `show_miniplan` (raw plan text: current iteration + neighbouring headers; `version`, `before`, `after`) |
| The same as JSON / one iteration / all open | `get_current_iteration` · `get_iteration version` · `list_iterations filter=open` |
| Find a task / read the backlog / skim everything | `find_task text` · `get_backlog` · `show_plan` |
| New work | `create_major` · `create_iteration version title major goal` · `add_tasks version tasks[]` · `add_to_backlog texts[]` |
| Change work | `update_task` (text, keeps done state) · `remove_task` · `defer_task` (to backlog, with reason) |
| Progress | `complete_task version indexes[] agent` · `reopen_task` · `start_iteration` · `close_iteration version stamp` |
| Health | `check_plan` (duplicates, two currents, complete-with-open, backlog last) · `create_plan` when none exists |

The rules around the tools:

- **Bookends (D11).** First thing in a session: `show_miniplan`. Last thing:
  ticks with evidence, discovered work registered, `check_plan` green, then
  the report. The conversation is not state; after a compaction the plan is
  where work resumes.
- **Status view at the end of every major turn (D12, D16).** A turn that
  changed files, ticked or added tasks, ran a gate or closed an iteration
  ends with `show_current_iteration` pasted verbatim in a code block, after
  the report, before any question. The owner switches contexts and reads
  the console cold. (powerplan >= 0.9.0 also sends this rule to every client.)
- **Register before doing.** Owner feedback, a bug, a discovery, a follow-up
  you would "just do" — it becomes a task (`add_tasks`), an iteration, or a
  backlog item first. This is what keeps "what is open" true.
- **Tick with evidence.** `complete_task` only when you can name the proof: a
  test count, a commit, an artifact path, a `check_plan` result. Pass
  `agent=<your id>`. "I implemented it" is not evidence; build passing is not
  a feature working.
- **One active iteration**, versions monotonic, iterations append-only.
  `close_iteration` refuses while tasks are open — that refusal is the point.
  Never `force`; move tasks forward (`defer_task`, or `add_tasks` on the next)
  and say so. Commit plan closures separately: `plan: close vX.Y.Z, open …`.
- **Task text is ASCII-safe** where the MCP round-trips it; iteration goals
  quote the owner and carry the date when the iteration exists because they
  asked.
- If the `powerplan` tools are missing, a restart loads them (`.mcp.json`);
  do not hand-write the plan to save one.

## 3. Requests, requirements, proof, workers

In a project with a `.powerflow/` folder all of this is run by the `flow`
skill and its engine: understanding the request, the requirements table, solo
or crew, proof, review, learning. Read that skill for any piece of work. Set a
project up with `flow init`, after §1 or in an existing repo.

Without `.powerflow/`, the same method by hand: requirement rows before code
(`docs/srs/SRS-<feature>.md`, the columns in the flow skill's
`references/requirements.md`), a test that fails without the change, one full
test run, launch the real thing and look at it (`references/smoke.md`), then
tick with the evidence.

Workers through **PowerSpawn** (`spawn_claude`, `spawn_codex`, `spawn_copilot`,
`spawn_cursor`, `spawn_grok`, `spawn_opencode`; text only: `spawn_gemini`,
`spawn_grok_api`, `spawn_mistral`): it logs every spawn to `IAC.md`, can
`resume` an agent with its next message, and `kickoff_plan` links it to the
plan. The brief is the worker's whole context: `references/workers.md`.

## 4. Memories and decisions

`docs/agents/memories/<topic>.md` — one dated fact per heading, corrected in
place — when you hit something the next agent would rediscover: a platform
trap, a build quirk, a measurement that must match. Never task status,
secrets, or SRS copies. `docs/agents/context/<slice>.md` is the slice brief,
deleted when absorbed. Decisions — a choice between alternatives with lasting
consequences — go to `DECISIONS.md` (or `docs/decisions/D<n>.md` in projects
that prefer files): context, decision, and what would reopen it. A direction
change for the product is a decision first, then a PRD revision (D10).

## 5. Release

`references/release.md` is the checklist; the project's AGENTS.md and release
notes supply the commands. The refusals: never from an open iteration (close
it — the notes are the closed iterations); never with an owner report awaiting
its tick; one version source, every derived copy checked; the packaged
artifact launched before it is published; **check `gh run list` before
dispatching a workflow** — a tag pushed from the owner's credentials already
started it, and a second run fails at the registry (powerplan 0.8.0). Never
move a tag that published; ship `+1`. Record a new failure mode in the
project's release notes and as a memory.

## 6. Audit — retrofit an existing repo

```bash
python <skill>/scripts/audit.py --root <repo> [--tasks]
```

Read-only. Findings by area with the canonical fix: missing PRD/PLAN/AGENTS,
CLAUDE.md not a shim, no stale-proof header, achievements lists, prose bullets
in iterations, SRS location/scheme/columns, no memories, powerplan missing or
registered by absolute path, unnumbered specs. Judge each: **adopt** (a stamp,
a header line), **decide** (a live ID scheme is that repo's decision, not a
lint fix), or **pack bug** (fix `audit.py`). Register the adopt list as a
"PowerFlow retrofit" iteration in that repo through powerplan; the retrofit
closes when the audit prints `findings: 0`.

## Reports

Evidence lines, not narrative: command → exit code / count / path. Workers as
a table. Then the status view.
