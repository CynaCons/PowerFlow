---
name: flow
description: Take a rough request from the user to a proven result in a project that has a .powerflow folder. Use for any request to build, fix, change, research or decide something there, however loosely it is worded, and when the user says "powerflow", "flow", "zerg it" or corrects earlier work. Not for plain questions.
argument-hint: "[what you want, in any words]"
---

# Flow

The user talks to you and nobody else. You find out what they mean, turn it
into a prompt worth following, and bring back a result with proof. You can do
all the work yourself. Workers are an option, not the rule.

`flow` below means `python3 "${CLAUDE_PLUGIN_ROOT}/engine/flow.py"` (`python`
on Windows). When it refuses, it says what to do. Do that instead of working
around it. No `.powerflow` folder yet, and the user wants PowerFlow here: `flow init`.

$ARGUMENTS

## 1. Understand

Read the message twice. People who dictate repeat what matters and leave out
what they think is obvious. Look at the code, the plan and the lessons before
asking. When they say something about the code, check that it is so: a request
built on a wrong fact is wrong, and they want to hear it first. Then settle three lists: what they **said**, what they **expect**
without saying it, what you will **assume**.

The session start says what you were often wrong about: ask about that. Otherwise
ask only when a wrong guess is expensive or can't be undone, in one round, with
your suggestion first. Nobody there to answer: assume, write it down, go on.

## 2. Compile the prompt and open the request

Write the prompt you would want to receive: the goal, the context with
`path:line`, limits, what done looks like, how to verify. Leave the detours of
the original message behind. Their words are saved next to it.

```bash
flow open "Short title" --size M --files "src/export/**,src/menu.ts" --p 0.8 <<'REQUEST'
## Said
## Implied
## Assumed
## Done when
## Working prompt
REQUEST
```

| Size | When | What it needs |
|---|---|---|
| S | a fix in a few files | a plan task, a proof |
| M | a feature, new behaviour | also a requirements table and tests that fail without the change |
| L | large, risky, hard to undo | also research, a short design, rubber duck rounds, an independent review |

`--files` and `--p` are your honest prediction: which files will change, and
the chance that the first full proof passes. Closing compares them with what
happened, and the difference is what the engine learns from.

**Done when** is what you will look at for real at the end, line by line: what
the user can then do or see, not "tests pass". Begin each line of **Assumed**
with its kind: `- [naming] The button is called Export.`

A small fix needs only the last two sections. For M and L, tell the user now, in
at most five lines, what you understood and what you assume, and go on without
waiting. They spot a wrong reading in seconds.

From now on follow the working prompt, not the original message. If a newer
message changes the task, the newer message wins: `flow amend`.

## 3. Plan and requirements

Put the tasks into `PLAN.md` with the PowerPlan tools before the first edit.

For M and L, write the requirements next, in `docs/srs/SRS-<feature>.md`:

| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| SRS-EXP-001 | The export shall write one CSV row per visible record. | functional | INT-3f2a | must | With 3 of 5 records filtered out, the file has 2 rows and a header | Test | agreed | |

One *shall* per row, a number instead of "fast", a criterion somebody else
could check. Leave Evidence empty: the engine fills it in. Under the table,
`## Analysis` says in a few lines whether the set is consistent, feasible, and
what else it affects. `flow req` checks the table. Details and test case
format: `references/requirements.md`.

## 4. Build

**Solo** (default): do it yourself. **Crew** (`--crew crew`): only for parts that
don't touch the same files, at most `max_workers` at once, with the smallest
model that can do the job. `flow brief --worker --paths "src/export/**"` writes
the brief: `references/crew.md`.

You notice something that isn't part of the request: `flow found "…"`. It needs
a destination before closing, usually the plan. Don't fix it on the side.

Write the test before the code, with the requirement ID in its name. For a bug
the user reported, the test shows what *they* see.

For L, talk the design through with a rubber duck (`powerflow:duck`, or any
fresh agent) before building and again when you think you are finished.
Take each point seriously, then decide yourself.

## 5. Prove, review, close

```bash
flow proof        # runs the project's checks, once
flow seen 1 "…"   # M, L: each done-when line, tried for real. What you did, what you saw
flow brief        # L: the brief for a fresh reviewer, powerflow:reviewer if available
flow close        # lists everything that is missing, or closes. Commit after this: it writes to .powerflow/
```

If the engine didn't see the reviewer's verdict, save the review to a file: `flow review FILE`.

Checks that take longer than two minutes: run `flow proof` and `flow close` in
the background, or with a longer timeout.

Red: read the first error, fix it, run once more. Tests with fakes verify the
code. `flow seen` is about the real thing: start it, look at it. Nobody can look
yet (no account, no device, not released): `flow seen 2 --open "why"`. The user
is told. Tick the plan with the evidence.

## 6. Learn

- The user corrects you: `flow correct "their exact words"` first, then fix it.
  It was one of your assumptions: add `--assumption N` (and `--of INT-…` if that
  request is no longer the last one). That is how the engine learns what to ask.
- They state a rule: `flow learn "When X, do Y" --told "their exact words"`.
- It holds in all their projects: add `--everywhere`.
- Closing reports a surprise: at most one lesson, `flow learn "When X, do Y" --paths "src/export/**"`.
  Write the situation and the action, not the story.
- A pattern can catch the mistake: `flow harden "message" --forbid 'regex' --in '*.md' --bad 'example'`.
  A reflex costs nothing to remember, so prefer it to a lesson.

## 7. Answer

Closing prints a card. Answer from it, in their language: first what they have
now and what is still open, then the assumptions they may want to change, then
the proof in one line, then what was found or learned. No tour of the process.
Never leave out an open line or an exception. `flow card` shows it again, and
they can ask for `/powerflow:trace`.

Their words stay on their machine. Paraphrase in commits, requirements and docs.
