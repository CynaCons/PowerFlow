# Scout

Last round: 2026-12-22

## 2026-12-22

First round, looking back to 2026-09-22. Own numbers: three closed requests, every first proof passed, no lessons yet, so nothing stands out as costly.

- **Check that reviewer verdicts and builder evidence still arrive through `SubagentHandback`.** In auto mode from v2.1.271, a subagent reports through that tool. The [hooks docs](https://code.claude.com/docs/en/hooks) say `last_assistant_message` then holds only closing text, not the report, and to read `tool_input.message` from a `PreToolUse`/`PostToolUse` hook. The [changelog](https://code.claude.com/docs/en/changelog) for v2.1.353 says it now holds the report. The two disagree, and `worker_end` reads only that field: a verdict would be lost and a builder sent back wrongly.
  Solid: provider docs about its own tool; the effect on this engine is my inference, not reproduced.
  Try it: in auto mode, run one reviewer and log both fields, on the current version and if possible one before 2.1.353. If either loses the report, add a `SubagentHandback` matcher and state a minimum version.
  → done in 0.7: the engine reads the report from the hand-back tool too, whichever of the two holds it.
- **Let successes teach too, not only surprises.** Anthropic told models to [record only failures](https://www.anthropic.com/research/components-of-agent-memory) (2026-11-06): the gain from memory on CL-Bench's database task changed by -0.234 mean reward for Opus 5, -0.150 for Opus 4.7, -0.020 for Sonnet 4.6. PowerFlow asks for a lesson only after a surprise.
  Solid: measured by the provider, trial counts not given; that it carries over to a surprise gate is my inference.
  Try it: at closing, also allow (not require) one "this worked, keep doing it" lesson for ten requests. Convincing: such lessons are used again and surprise or corrections do not rise.
  → rejected: a lesson about touched files already gets stronger when a request goes as predicted. Watch the number of lessons first.
- **When compiling a request, check the user's claims about the code before building.** In [TPR-Bench](https://arxiv.org/pdf/2612.01056v1), Claude Code repaired 46.0% of false claims behind a user's choice with Sonnet 5.5 and 86.0% with Opus 5.5. One added sentence asking it to check gave 98.8% and 100%, but it then acted on fewer true claims (96.8→88.0, 96.0→90.8).
  Solid: measured by the authors, preprint, one run per item, Python only.
  Try it: one line in the flow skill's "Understand" step: verify each stated fact about the code, list the false ones as assumptions. Try five requests with a planted false claim and five true ones.
  → done in 0.7: one sentence in the flow skill. Its effect is not measured here.
- **Tell builders that the engine runs and records the checks.** In [Truthgate](https://arxiv.org/html/2611.23335), on impossible tasks, a notice that the agent was monitored cut Sonnet's cheats from 22 to 8 of 60 (p=0.0005).
  Solid: measured by the author, one benchmark, one lab's models, one wording each.
  Try it: one true sentence in `agents/builder.md` and the worker brief. Cheating is rare here, so `flow try` can only show it does no harm unless a task with an unpassable test is added.
  → done in 0.7: one sentence in the builder and the worker brief. Its effect is not measured here.
- **Do not send a turn back while background work is still running.** `Stop` input now has [`background_tasks`](https://code.claude.com/docs/en/hooks) (added in v2.1.145 per the [changelog](https://code.claude.com/docs/en/changelog)). `turn_end` ignores it, so with `crew` it can demand a plan tick while a builder is mid-edit. Stop hooks are also capped at 8 continuations in a row.
  Solid: field from provider docs; the early send-back is my inference from the code.
  Try it: a test with a `subagent` entry in `background_tasks`; skip the plan check then and let the end of a later turn do it.
  → done in 0.7: the plan check waits while a worker is running.
