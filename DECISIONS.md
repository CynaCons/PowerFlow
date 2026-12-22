# Decisions

Append-only log, one entry per settled choice. A reversed decision gets a new
number that says what it supersedes; numbers are never reused. Each entry ends
with what would reopen it. (Until D15 these were one file each under
`docs/decisions/`; the fold kept the content, dropped the ceremony.)

## D1 — Requirement IDs are `SRS-<FEAT>-NNN` · 2026-09-18
Five schemes were in use across the author's repos. The tag names the feature
area and is owned by one `docs/srs/SRS-<feature>.md`; numbers are never reused
or renumbered — superseded rows are marked, not deleted. The next number is
`max + 1` in that file (D15 dropped the allocator table). Existing repos are
not renumbered; a migration is that repo's own decision. Reopen if a project
routinely needs several tags per file.

## D2 — PLAN.md header is stale-proof · 2026-09-18
Title, Goal, Philosophy, a rule, then `## Current Status`: "the current
iteration is the last heading not marked COMPLETE". No version number, no
maintained achievements list (powertimelines' grew to 110 lines and drifted).
Metrics are computed by tools, never maintained. Reopen if a project needs a
dashboard — then it is generated under `docs/`, not kept in the plan.

## D3 — Coordinator guidance is on demand, CLAUDE.md is a shim · 2026-09-18
powertimelines loaded a 9 KB coordinator manual into every worker turn. The
worker/coordinator procedure lives in the skill (D15: the workers section of
the one skill); CLAUDE.md says "read AGENTS.md"; AGENTS.md carries only what
every agent needs every turn. Reopen if a harness appears that loads neither.

## D4 — powerplan is registered per project, portably · 2026-09-18
`uvx powerplan-mcp` in the template, `python -m powerplan` where uv is absent,
the PowerSpawn submodule path only when developing those tools. Absolute paths
break on every other machine and are an audit finding. Reopen when uv is
standard on the author's machines.

## D5 — Skills are named `powerflow-*` · 2026-09-18 (owner)
Origin visible in any menu; no collision with the `powerplan` server name.
D15 reduced the set to a single skill named `powerflow`.

## D6 — Skills ship as a personal Claude Code plugin · 2026-09-18
One user-level install serves every project; templates are copied into each
project by the stamp because other harnesses and CI must see them. Public
marketplace publication waits for two reference projects.

## D7 — Migrated skills leave a pointer · 2026-09-18
powerplanner's `powerplan` and `visual-plan` skills became pointer files once
the plugin was installed (commit f13df1d there). PowerGit's release skill stays
— it is project-specific; the generic ritual reads it.

## D8 — Showcase artifact is a PRD switch · 2026-09-18
`showcase: required | optional` in the PRD quality bar. When required, an
iteration closes only with screenshots captured from the running app (never
mocked up). PowerNote's rule, made opt-in.

## D9 — Hardware close-the-loop profile · 2026-09-18 · CLOSED 2026-12-22
The generic form is in the smoke recipes: a hardware project names the way an
agent can observe the running system. Nothing project-specific belongs here.

## D10 — PRD once per project · 2026-09-18 (owner)
Written at start, iterated until it guides the rest, rewritten only on an
owner-declared change of direction — recorded as a decision first. Routine
change goes to decisions, SRS rows, PLAN tasks.

## D11 — Session bookends · 2026-09-18 (owner)
Every session opens with `show_miniplan` and closes with the status update
through powerplan (`check_plan` green). `show_miniplan` was added to powerplan
0.8.0 for this.

## D12 — Every major turn ends with the miniplan · 2026-09-19 (owner)
"I do a lot of context switching — I need to see what's going on quickly when
I come and check the console." A turn that changed files, ticked tasks, ran a
gate or closed an iteration ends with the raw `show_miniplan` block. Also one
line in the owner's global CLAUDE.md. Reopen if it reads as noise.
*Amended by D16: the turn-end block is now the status view.*

## D13 — Guards are Node scripts mirroring powerplan · 2026-09-19
`check-plan.mjs` lints what `check_plan` lints (powerplan stays the authority
and only writer); `check-req-ids` and `check-version` need only Node. D15 made
them opt-in under `extras/guards/`. Reopen if the mirror and `check_plan` ever
disagree on a real plan — then the mirror becomes a wrapper around powerplan.

## D14 — The plugin bundles the powerplan MCP registration · 2026-09-19
The plugin loader scans the root `.mcp.json` and there is no manifest opt-out;
kept as a feature: every Claude Code session on the machine has the single
writer and `show_miniplan`. Stamped projects keep their own `.mcp.json` for
clones without the plugin; the stamp writes `settings.local.json` with the
project copy disabled when the plugin is installed, so it is not loaded twice.
Reopen if the loader gains an opt-out or a public release needs `uvx` bundled.

## D15 — Lean pack: one skill, one page, essentials only · 2026-09-19 (owner)
Owner: "way too complicated… too many constraints… strip the fat, keep the
essential." The 0.2.0 pack had turned every observed habit into a mandatory
mechanism: 13 skills (~3.2k tokens always-on in every session), 14 decision
files, a 290-line handbook, 19 templates, 4 scripts, CI guards by default.
The method is the deck's Part F plus D10–D12: PRD once · PLAN.md via powerplan
with the miniplan first, last and per turn · SRS rows before code · close the
loop before "done" · bugs failing-test-first, owner closes · short AGENTS.md +
memories · workers via PowerSpawn · a release checklist.

Decision: **one skill, `powerflow`**, describing the whole method section by
section, with the powerplan and PowerSpawn sections as the load-bearing ones
(PowerSpawn is about to grow — persistent agents, ask-coordinator, advisor
panel). Two scripts (stamp, audit), three short references (workers, release,
smoke). Seven templates. Guards and their tests move to `extras/guards/`,
opt-in. Decisions become this log; SRS keeps the rule and loses the allocator
machinery. PowerFlow's own PRD is trimmed to a page and this is its direction
change (D10). Reopen if the one skill passes ~300 lines — then split by
*procedure* (something with a script), never by rule.

## D16 — The turn-end block is the status view · 2026-10-08 (owner)
Owner, on the block printed at the end of each turn: "This type of plan... it's great.
I want all my agents doing that." The block they meant is `show_current_iteration`'s
status view (status, progress count, goal, tasks), not the raw `show_miniplan`
text. Every major turn (D12's trigger) ends with `show_current_iteration` pasted
verbatim in a code block. `show_miniplan` stays the session opener (D11).
powerplan 0.9.0 sends this rule in its MCP instructions, so every client that
connects to powerplan (Claude Code, Codex, Cursor) receives it without this
skill. Reopen if the owner wants the raw text back.

## D17 — PowerFlow is an engine: hooks, skills, commands and .md files · 2026-12-22 (owner)
The owner talks to one coordinator and does not check what happens behind it,
but can. The method becomes active: hooks enforce what must always hold, a
small Python engine runs the checks and keeps the records, skills carry the
know-how, and the project's own files change as it learns. This supersedes the
"one skill" part of D15 and its limit on enforcement. What stays of D15: light
by default. The engine is silent in a project without `.powerflow/`, small
work needs a plan task and a proof and nothing else, and a person needs no
command to use it. Reopen if small work feels heavier than before.

## D18 — The engine can't edit its own judge · 2026-12-22
Hooks, limits and thresholds change only with a release. A project's check commands are its own; changing them during a request is shown on the card. Lessons,
reflexes and project skills change by themselves, in small steps, each with an
undo. Reported self-improving agents weakened the check they were measured
by. Reopen with evidence that a wider scope is safe.

## D19 — The user's words stay on their machine · 2026-12-22
Requests, messages and the ledger live in `.powerflow/local/`, ignored by git
and shared by worktrees. The committed history holds numbers only. A commit
that contains eight consecutive words of a saved message is refused. The cost:
a throwaway machine loses the requests. Reopen when there is a private place
to sync them to.

## D20 — Requirements tables are ASPICE-like · 2026-12-22 (owner)
Nine columns, listed in `docs/srs/README.md`, after Automotive SPICE 4.0 SWE.1.
Rationale is no longer a column, it goes below the table when it isn't
obvious. Evidence replaces Trace and is written by the engine. Extends D1; IDs
stay. Reopen if an existing project needs its own columns.

## D21 — Corrections per kind of assumption, not one temperature · 2026-12-22
The temperature (average surprise) turned everything the engine knew into one
number and changed one sentence with it. What it should learn is what to ask.
Each assumption now carries a kind, and only corrections by the user count as
errors. Requests the user never reacted to don't count, because silence is not
agreement. Reopen if after twenty requests the advice has not changed what is
asked.

## D22 — A skill change is tried on past requests · 2026-12-22
Self-written skills often make agents worse, and nobody notices. Past requests
hold their own exam: the prompt, the code from before, and tests that failed on
it. A change to a project skill is installed only after it passes three more
tries than the current version and breaks nothing. The bar is coarse, so small
gains are missed. That is the cheaper mistake. Trying costs agent runs and needs
the user's yes. Reopen when there are enough requests for a finer measure.

## D23 — A way of working, not an engine · 2026-12-22 (owner)
The owner rejected the engine of 0.4 to 0.7 and asked to start again from the
core: read the intent, uplift every prompt, plan and check as the context asks,
work alone or with workers, talk to a rubber duck, build up knowledge per
domain. It is one skill with high-level guidance and no examples, plus
templates and three briefs. No hooks: nothing forces an agent to follow it.
Knowledge entries are context and never rules. Supersedes D11, D12, D13 and
D16 to D22. D1 and D20 remain options for projects that want requirements
tables. Reopen the question of hooks if agents keep forgetting the skill or the
plan.
