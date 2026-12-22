# Design

PowerFlow is a way of working, written down as one skill. It replaced an engine
with hooks, scores and commands (0.4 to 0.7) that was too heavy to help. This
page explains the choices. The method itself is
[SKILL.md](../skills/powerflow/SKILL.md), and only that file is loaded by agents.

## Why so little text

The skill says what to aim for and leaves the how to the agent. It holds no
examples and no triggers on purpose: an example is easily copied where it
doesn't fit, and strong models do better when told what something is for than
when given recording rules
([Anthropic, on memory](https://www.anthropic.com/research/components-of-agent-memory)).
Heavier methods can also cost a lot for nothing: in
[one small test](https://blog.herlein.com/post/superpowers-claude-code-ab-test/),
a popular skill pack scored the same as plain Claude Code on a clear task, at
almost three times the cost.

## The parts

| Part | The idea |
|---|---|
| Uplift | The one constant. Every message is read against the vision expressed so far, and becomes a better brief |
| The moment | Discover, ask, act or carry on alone. Judged from context, never by rule |
| Proportion | From no plan at all to requirements tables and stepwise tests, as the work deserves |
| Who works | The agent alone, workers, or both at once |
| Self-assessment | Against the user's words and the real result. A fresh agent for large or unclear work, because agents judge themselves too kindly |
| Learning | A library organised by domain. Corrections and surprises feed it, moments don't |

## The knowledge library

Agents use what the project already has: plans, code, history. The library
holds only what those don't say. An index describes the domains, so an agent
opens only what its task touches.

Entries say where they come from and are checked before use. GitHub built
Copilot's memory this way and [reports](https://blog.github.com/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot/)
90% of pull requests merged with it, against 83% without. That measures the
whole system, not the checking alone.

Tidying is a separate, occasional pass that leaves good entries alone. In
[one study](https://www.alphaxiv.org/abs/2605.12978), mostly on puzzles, memories
that were rewritten all the time ended up worse than no memory.

## What isn't known

Whether this gives better results than a plain agent is open. Before the
release, the same model answered past requests of the owner with and without the
skill, and three fresh agents picked the better first answer without knowing
which was which.

| Round | Requests | Skill preferred | Plain preferred | No difference |
|---|---|---|---|---|
| First version | 10 | 3 | 5 | 2 |
| Revised, requests it had not seen | 5 | 3 | 2 | 0 |
| Revised, four that it had lost | 4 | 4 | 0 | 0 |

The first version asked for approvals nobody wanted, talked its way past
options the user had named, and described what it should have shown. The last
row only says that those faults are gone, because the skill was changed with
them in view. Five fresh requests are too few to claim an advantage, most
differences were slight, and only first answers were compared: not finished
work, and not what the library adds over time.

There are no hooks, so nothing forces an agent to load the skill or keep a plan
current. A line in `AGENTS.md` asks for it.
