# Project profile

Read at the start of every session. Keep it under a page.

## Direction

Small enough that using it feels like talking to one capable person. Hooks and
scripts for what must hold, skills for know-how, .md files for memory. Public
repository: examples stay generic.

## Commands

- `python scripts/check.py`: everything CI runs, except the stamp test
- `claude plugin validate .`: manifests, skills, hooks

## Conventions

- `engine/` is standard-library Python 3.10, no model calls, works on Windows.
- A refusal says what is wrong and what to do next.
- Merging a new version to main is the release.
