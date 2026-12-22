# PowerFlow: product requirements

**One-liner:** Hand a rough request to one coordinator and get back proven
work, from an engine that learns how you and your project like it.

**Status:** direction change 2026-12-22, D17 (supersedes the one-skill pack of
D15). Plan: [PLAN.md](PLAN.md). Design: [docs/DESIGN.md](docs/DESIGN.md).

## 1. Problem
Agents are quick to start and quick to say "done". The user repeats the same
corrections, checks what was claimed, and loses the thread after each context
compaction. Methods written down as text help only when the agent remembers
them.

## 2. Users
A person who talks, often roughly, and wants results without watching. A
coordinator agent that understands, plans and often builds. Workers and
reviewers that get a brief.

## 3. Principles
1. **One conversation.** No command is needed. Everything can be looked up.
2. **What must hold is a script**, not a sentence.
3. **Evidence comes from the engine**, never from the agent that did the work.
4. **Learning is small, slow and reversible**, and can't touch its own judge.
5. **Light by default.** Small work stays small. Silent where it isn't wanted.
6. **The user's words are private.**

## 4. Shape
`hooks/` and `engine/` (fixed core, standard-library Python) · `skills/` ·
`agents/` · `templates/` · `extras/` (test case helpers, CI guards).
Works with powerplan for the plan, PowerSpawn for workers on other providers,
PowerBoard or PowerScroll for the board.

## 5. Quality bar
`scripts/check.py` green on Linux and Windows. Every row in `docs/srs` has a
passing test. Skill and agent descriptions under 2,600 characters in total.
`showcase: required`.

## 6. Non-goals
Conformity to a standard. Protection against a hostile agent. A server.

## 7. Success
A new session continues where the last one stopped. A correction is needed
once. Surprise falls as a project ages.
