# PowerFlow — Implementation Plan

**Goal:** One skill that makes a coding agent work the way its user means, and get better as the project grows. See [PRD.md](PRD.md).


---

## Current Status

The current iteration is the last heading below that is not marked COMPLETE
(`powerplan get_current_iteration` / `show_miniplan`). This header never names
a version, so it cannot go stale. Verify: `python scripts/check.py` (plan,
versions, skill and links).

---

## v0.8 — Started again
> Owner, 2026-12-22: restart from the core, a way of working instead of an engine.

### v0.8.0 — One skill (2026-12-22) (COMPLETE)
**Goal:** The engine is replaced by one skill, its templates and three briefs, and its answers are at least as good as a plain agent's.
- [x] Skill, templates and briefs written; engine, hooks and commands removed [agent: claude-opus-5.6]
- [x] README, PRD, DESIGN, AGENTS, D23, knowledge library, checks and CI [agent: claude-opus-5.6]
- [x] Rubber duck review [agent: claude-opus-5.6]
- [x] Blind comparison on past prompts, judged by three fresh agents at the owner's request; skill revised and compared again [agent: claude-opus-5.6]
- [x] Website and the family's description of PowerFlow [agent: claude-opus-5.6]
- [x] Smoke test: python scripts/check.py [agent: claude-opus-5.6]

## v0.9 — A folder, not a plugin
> Owner, 2026-12-22: no plugins, and clean up what the engine left behind.

### v0.9.0 — Plain folder (2026-12-22) (COMPLETE)
**Goal:** PowerFlow is set up, updated and removed as one folder in a project, and nothing of the old engine is left in the repository.
- [x] Plugin packaging removed; the skill names its version and where it is updated from [agent: claude-opus-5.6]
- [x] Set-up and update steps in the README and on the website [agent: claude-opus-5.6]
- [x] Old plan, decisions, changelog and pointer skills cleared [agent: claude-opus-5.6]
- [x] Set-up and update tried by a fresh agent [agent: claude-opus-5.6]
- [x] Smoke test: python scripts/check.py [agent: claude-opus-5.6]

### v0.9.1 — Limits for work done alone (2026-12-31) (COMPLETE)
**Goal:** An agent that carries on alone knows what to leave alone and when to stop, and a new session can continue its work.
- [x] One sentence on limits, stopping and picking up again in the skill [agent: claude-opus-5.6]
- [x] Smoke test: python scripts/check.py [agent: claude-opus-5.6]

### v0.9.2 — Install with npx (2026-12-31) (COMPLETE)
**Goal:** Someone who finds PowerFlow can install, update and remove it with one command.
- [x] `npx skills` install, update, remove and replacing a copied folder tried on Linux and Windows [agent: claude-opus-5.6]
- [x] The command in the README, on the website and in the skill's update note [agent: claude-opus-5.6]
- [x] Smoke test: python scripts/check.py [agent: claude-opus-5.6]

## Backlog
- Measure whether the skill gives better results than a plain agent on finished work, not only on first answers
- Revisit hooks if agents forget the skill or the plan (D23)
