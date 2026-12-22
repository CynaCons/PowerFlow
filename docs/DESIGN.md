# How the living engine works

You talk to one coordinator. Behind it, a small engine keeps the work honest
and remembers what it learned about this project and about you. This page
explains each part and why it is there. What it must do: [requirements](srs/README.md).
Why it was decided: [DECISIONS.md](../DECISIONS.md).

```
 every request   words → intent → prompt → plan → requirements → build → proof → review → closed
                   ↑                                                                        │
 in between      profile, lessons, reflexes, skills  ←  sleep  ←  lesson  ←  surprise  ←────┘
 ───────────────────────────────────────────────────────────────────────────────────────────────
 fixed core      hooks, checks, limits, records. Both loops run on it. Neither edits it.
```

## The request

**You hear it early.** Before a feature is built, you get up to five lines: what
was understood and what is assumed. The work goes on meanwhile. A wrong reading
takes you seconds to spot and is cheap at that point.

**Your words are the source, the prompt is the build.** A hook saves each
message word for word. The coordinator compiles them into a request: what you
said, what you imply, what it assumes, what done looks like, and the prompt it
would have liked to receive. The hook brings that prompt back when a session
resumes or its context is compacted. A newer message always wins over it.

**The coordinator can be the worker.** `solo` is the default: one agent
understands, writes the prompt, then follows it. `crew` hands parts to workers.

**Size decides the ceremony.** Small: two short sections, a plan task and a proof. Feature: also a
requirements table and tests. Large: also research, a design, rubber duck
rounds and an independent review, and the engine insists on the review. A small request that grows is stopped at
closing until its size is raised.

**The requirements table is alive.** Nine columns after Automotive SPICE SWE.1.
You read it as a document. The engine reads it too: it sends back vague or
double rows, traces each row to its tests, and writes the Evidence column.

## The proof

- **Run, not claimed.** The engine runs the checks. The agent can't report them.
- **Tied to the code.** The result belongs to the exact content it saw. Change
  one line and it no longer counts.
- **Turned around.** For features, the new tests also run on the code from
  before the request. A test that passes there proves nothing, and closing says so.
- **Reviewed from your words.** The engine writes the reviewer's brief, and a
  hook reads the verdict from the reviewer's own message. The done-when lines and
  requirements in it are the coordinator's, so your own words come first. A
  verdict that was typed in instead of witnessed is marked on the card.

**Verified is not validated.** Tests show that the code does what the
requirements say, often against fakes. Before a feature closes, each done-when
line is also looked at for real. A line nobody could try stays open, and the
closing card says so. The card is all you need to read: what you have, what is
open, what was assumed, the proof, what turned up on the way.

## The learning

**It learns from surprise.** Before the work, the agent predicts which files
will change and whether the first proof will pass. Closing compares. As
expected: nothing to learn. A surprise asks for one lesson: "When X, do Y".

`surprise = 0.6 × (0.7 × unpredicted files + 0.3 × untouched predictions) + 0.4 × |chance − result|`,
at least 0.6 when the reviewer wanted changes and 0.7 when you corrected it.

**Only you can make a rule at once.** A lesson marked as yours needs a quote
that the engine finds in your saved messages. A guess waits until a second
request confirms it.

**A correction can harden into a reflex.** When a pattern can catch the
mistake, the lesson becomes a check at the end of every turn. It is accepted
only if it catches the example of the mistake. Nothing to remember, so
nothing to forget.

**It sleeps.** After every ten requests guesses get weaker until they fall
silent, old ones go, and look-alikes are offered for merging, four at most. Your own rules are
never touched. No file is ever rewritten as a whole.

**It learns what to ask you.** Each assumption has a kind, such as naming or
scope. When you correct one, that kind is counted. Often wrong about naming:
it asks about names before building. Never wrong about scope: it assumes and
says so. A request you never reacted to counts for nothing, because silence is
not agreement.

**It measures its own checks.** For each check that stopped a request, the
history records what followed: the code changed, only a note was added, or it
was excused. `flow gates` shows which checks earn their place. The engine
reports it and never removes one by itself.

**Your style goes everywhere.** A rule you state can be kept for all your
projects.

**A skill change has to prove itself.** Closed requests are kept with the code
from before them and the tests that failed there. That makes each one an exam
question. `flow try` lets an agent sit it with the current skill and with the
changed one, up to three times each, on at least five requests. The change is
installed if it passes three more tries and breaks nothing that worked. The
agent works in a copy without history, so the solution isn't lying there. An
agent that fails to start judges nothing. It costs
up to 48 agent runs, so it asks first.

**It looks outside.** `/powerflow:scout` reads what providers and papers found
since last time and writes at most five proposals with sources into
`.powerflow/scout.md`. It proposes, you or a test decide.

## What is borrowed from where

| From | What it became | How solid |
|---|---|---|
| Hippo, agent memory with surprise filter ([2610.24453](https://arxiv.org/pdf/2610.24453)) | learn from surprise, never rewrite the whole memory | measured by the authors: 72.9 against 54.6 for rewriting |
| ACE, context collapse ([2510.04618](https://arxiv.org/html/2510.04618)) | small edits only | measured by the authors |
| Anthropic, [harness design](https://www.anthropic.com/research/harness-design-long-running-apps) | separate reviewer, done agreed before code | their practice |
| OpenAI, [harness engineering](https://openai.com/index/harness-engineering/) | short profile, refusals that teach | their practice |
| Predictive coding | prediction before the work, comparison after | an analogy, my bet |
| SkillOpt ([2605.23904](https://arxiv.org/abs/2605.23904)) | bounded edits, a trial before a skill change, remembered rejections | measured by the authors, not here |
| Synaptic homeostasis in sleep ([review](https://pmc.ncbi.nlm.nih.gov/articles/PMC3921176/)) | weaken everything a little, keep what is used | a hypothesis in biology, my bet here |
| Habits and reflexes | lesson to reflex | my bet |
| Efference copy: the brain predicts what it will sense after its own action | assumptions are predictions of your reaction, corrections are the error | an analogy, my bet |

The numbers in this page are chosen, not measured. `.powerflow/history/`
collects what is needed to tune them.

## Files

```
.powerflow/PROFILE.md     direction, commands, conventions. Yours to edit
.powerflow/config.json    checks and limits. Yours to edit
.powerflow/lessons/       one file per lesson          written by the engine
.powerflow/reflexes/      one file per reflex          written by the engine
.powerflow/history/       numbers per closed request   written by the engine
.powerflow/scout.md       proposals with sources and what became of them
.powerflow/local/         your words, requests, proofs. Never committed
docs/srs/SRS-*.md         requirements tables
~/.powerflow/STYLE.md     your style, for every project. Yours to edit, `--everywhere` adds to it
```

## Limits

- The hooks and thresholds change only with a release. The project's check
  commands in `config.json` belong to the project, so an agent can change them.
  The closing card says when that happened during a request.
- Tests that also fail on the last commit don't block a request, and are named on
  the card.
- The hooks run in Claude Code. Codex reads the same hook format, but this has
  not been run there. Any agent can use `flow` from a terminal.
- A person or agent with a shell can get around the engine. It is built against
  carelessness, not against an attacker.
- `.powerflow/local/` stays on one machine. A throwaway container keeps the
  lessons and history if they are committed, and loses the requests.
- A turn is sent back at most once. A broken hook says so and lets the work go on.
