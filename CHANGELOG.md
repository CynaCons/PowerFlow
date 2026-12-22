# Changelog

Release notes are the closed iterations of [PLAN.md](PLAN.md). The version is
`.claude-plugin/plugin.json`, and this file's top section matches it.

## 0.8.0 — 2026-12-22

**Started again, much smaller.** The engine, its hooks, its commands and the
`.powerflow/` folder are gone. PowerFlow is now one skill.

- Your agent turns each message into a better brief, using what you said before,
  and judges whether to look around, ask, act or carry on alone.
- Plans and checks grow with the work. Small things stay small.
- It works alone, with workers, or both, and can talk hard decisions through
  with a rubber duck.
- It assesses its own work against what you asked for.
- What it learns goes into `knowledge/`, one file per domain.
- It was compared blind with a plain agent before the release, lost, and was
  revised. The numbers are in [docs/DESIGN.md](docs/DESIGN.md#what-isnt-known).

**Coming from 0.7:** you can delete `.powerflow/` from your projects. The
commands `/powerflow:trace`, `/powerflow:improve` and `/powerflow:scout`, and
the CI guards in `extras/`, no longer exist.

## 0.7.1 — 2026-12-22

- The hooks no longer refresh git's index, which could block a git command you
  ran at the same moment.

## 0.7.0 — 2026-12-22

**Skill changes prove themselves.**

- `flow try` runs a changed project skill and the current one on past requests
  and installs the change only if it does clearly better and breaks nothing.
- A new reflex says in how many past requests it would have spoken up.
- `/powerflow:scout` turns news from providers and papers into a few sourced
  proposals. Its first round led to three changes in this release:
  - a worker's report is also read from the hand-back tool,
  - the plan check waits while a worker is running,
  - what you say about the code is checked before a request is built on it.
- **Small fixes need less**: two sections instead of five.
- Before a feature is built, you hear in five lines what was understood.
- Tests that already failed on the last commit no longer block a request.
- Setting broken work aside does not excuse the tests it broke.
- Checks for Jest and `npm test` are found by themselves.
- New website and README. PowerFlow is now one of the Power tools.

## 0.6.0 — 2026-12-22

**It learns what to ask you.**

- Assumptions have a kind. Correcting one is counted per kind, and the next
  session is told what to ask and what to assume. This replaces the temperature.
- `flow gates` shows for each check how often it stopped a request and whether
  the code changed after it. A check that never helps is visible.
- Guesses fall silent when nothing confirms them.
- A rule you state can go into every project (`--everywhere`).
- New skill `improve`: review, merge, harden, forget, undo, four changes at most.

## 0.5.0 — 2026-12-22

**Closed means looked at.** What the first real use taught: building effort
levels for PowerSpawn with a Sonnet worker, 9 requirements, 44 new tests.

- **Done-when lines are tried for real** before a feature closes (`flow seen`).
  What nobody could try stays visibly open instead of hiding behind green tests.
- **A closing card** with results, open points, assumptions, proof, exceptions
  and side findings. The agent answers from it. `flow card` shows it again.
- **Worker briefs** are written by the engine (`flow brief --worker`).
- **Side findings** get a destination before closing (`flow found`).
- **Several repositories**: your words, the end-of-turn check and the commit
  guard follow the session into every project it works in.
- The run on the old code no longer imports the new code through an editable
  Python install.

## 0.4.0 — 2026-12-22

**The living engine, part one.** Hand over a rough request and get back a
proven result.

- **Hooks** start every turn on the open request and the plan, send the agent
  back once when files changed and the plan did not, protect the records, and
  keep your words out of commits.
- **Requests**: your words are compiled into a prompt that survives context
  compaction. The coordinator can do all the work alone, or brief workers.
- **Requirements tables**, ASPICE-like, checked by the engine, with evidence
  written from test results.
- **Proof** is run by the engine and tied to the exact code. New tests must
  fail on the old code.
- **Lessons** come from surprise and from your corrections.
- **Trace**: everything behind a request, in the terminal or on one HTML page.
- Off by default: nothing happens in a project until `flow init`.

## 0.3.2 — 2026-12-22

**Clean base for the engine.** `stamp.py` works without the plugin installed
(its settings template was swallowed by `.gitignore`); references to the removed
handbook are gone; the old proposal page is removed. Merging a new version to
`main` now creates the tag and the GitHub release.

## 0.3.1 — 2026-10-08

**Status view at the end of every turn** (D16). Owner: "I want all my agents
doing that." The block that closes each major turn is now `show_current_iteration`
(status, progress count, goal, tasks) pasted verbatim in a code block;
`show_miniplan` stays the session opener. powerplan 0.9.0 sends the same rule in
its MCP instructions, so Codex and Cursor agents get it too.

## 0.3.0 — 2026-09-19

**Lean** (D15). Owner: "way too complicated… strip the fat, keep the
essential." One skill, `powerflow`, describing the whole method section by
section, with the powerplan and PowerSpawn sections as the load-bearing ones.

- 13 skills → 1 (`skills/powerflow/SKILL.md`, ~250 lines); always-on cost
  ~3.2k → ~300 tokens per session.
- 14 decision files + README + PRD table → one `DECISIONS.md` log (D1–D15).
- 290-line METHODOLOGY.md removed; the skill is the canonical text.
- 19 templates → 9 files (PRD, AGENTS ~40 lines, CLAUDE shim, SRS index as a
  tag table without allocator, `.mcp.json` ± python variant, settings ± plugin
  variant, `.gitignore`). `srs.py` and `decide.py` removed.
- Guards, CI example and 18 tests moved to `extras/guards/` (opt-in);
  `check-req-ids` accepts the lean tag table.
- `stamp.py`: 7 required answers, `--force` never overwrites stateful files.
- PowerFlow itself: PRD to one page, `check.py` to four checks, PowerFlow's own
  SRS removed; a GitHub Pages site.

## 0.2.0 — 2026-09-19

First installable pack: handbook, templates and thirteen `powerflow-*` skills
installed at user scope as a Claude Code plugin (v0.1.0–v0.2.1 iterations).
powerplan 0.8.0 shipped `show_miniplan` for it.
