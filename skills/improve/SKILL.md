---
name: improve
description: Let PowerFlow get better at this project and this user - review what it learned, merge and drop lessons, turn repeated corrections into checks, undo a change. Use when the user says "improve yourself", "what have you learned", "you keep making this mistake", "forget that", or when the engine reports that it slept.
argument-hint: "[what bothers you, or nothing]"
---

# Improve

`flow` means `python3 "${CLAUDE_PLUGIN_ROOT}/engine/flow.py"` (`python` on
Windows). Small steps, each one undoable. Never rewrite a file of knowledge as
a whole: that is how memories get lost.

$ARGUMENTS

## Something bothers the user

They corrected the same thing twice, or say so now:

1. `flow correct "their exact words"`. If it was one of your assumptions, add
   `--assumption N`: the engine counts which kinds you get wrong, and tells the
   next session to ask.
2. Find the cheapest place that would have prevented it, from the top:

| Place | When | How |
|---|---|---|
| Reflex | a pattern can catch it | `flow harden "message" --forbid 'regex' --in '*.md' --bad 'example'` |
| Style | true in all their projects | `flow learn "…" --told "their words" --everywhere` |
| Lesson | true here, in one situation | `flow learn "When X, do Y" --told "their words" --paths "src/ui/**"` |
| Profile | every session must know it | edit `.powerflow/PROFILE.md`, one line |
| Project skill | a procedure of several steps | `.claude/skills/<name>/SKILL.md`, one page |

3. Remove what it replaces: `flow forget ID "why"`.

## Regular check

Run `flow lessons`, `flow gates` and `flow sleep`. Then at most four changes:

- **Merge** the pairs sleep calls alike, if they really say one thing.
- **Harden** a lesson that a pattern could check. A reflex takes no memory.
- **Forget** what the code or the profile already says.
- **Profile**: does it still match the project? Correct a line, don't add a page.
- **Checks that never change code**: tell the user, don't switch them off. The
  engine can't edit its own judge (D18).

## Undo

`flow undo` takes back the last change, `flow undo OP-…` a certain one.
`flow page` lists them.

Tell the user in one to three sentences what is different from now on.
