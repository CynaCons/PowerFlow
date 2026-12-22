# Decisions

One entry per settled choice, newest last. A reversed decision gets a new
number that says what it supersedes; numbers are never reused. Each entry ends
with what would reopen it. D1 to D22 were about the earlier skill pack and
engine and no longer apply. They are in the
[history](https://github.com/CynaCons/PowerFlow/blob/v0.8.0/DECISIONS.md).

## D23 — A way of working, not an engine · 2026-12-22 (owner)
The owner rejected the engine of 0.4 to 0.7 and asked to start again from the
core: read the intent, uplift every prompt, plan and check as the context asks,
work alone or with workers, talk to a rubber duck, build up knowledge per
domain. It is one skill with high-level guidance and no examples, plus
templates and three briefs. No hooks: nothing forces an agent to follow it.
Knowledge entries are context and never rules. Reopen the question of hooks if
agents keep forgetting the skill or the plan.

## D24 — A folder, not a plugin · 2026-12-22 (owner)
The owner doesn't like plugins. PowerFlow is a skill folder that an agent
copies into a project on request, and replaces on request to update. It is
committed with the project, so it also works in cloud sessions and for other
agents. The cost: each project updates on its own, and PowerPlan is no longer
registered along with it. Reopen if keeping many projects up to date becomes a
chore.
