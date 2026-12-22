# Briefing a worker

A worker knows only what the brief says, so the engine writes it:

```bash
flow brief --worker --paths "src/export/**" --part "The CSV writer" --rows "SRS-EXP-001, SRS-EXP-002"
```

It holds the working prompt, those requirements with their criteria, the
lessons about those paths, what may be changed, the checks and the shape of the
report. Facts you looked up belong into the working prompt before you brief
anybody (`flow amend`). Then every worker and every later session has them.

- Parallel only when the paths don't overlap. At most `max_workers`.
- Start with the model in `worker`. Step up only after it failed with a good
  brief. PowerSpawn also takes `effort`: low for mechanical work, high for
  tricky debugging and reviews. `flow page` shows who built well here before.
- PowerSpawn reaches other providers and other subscriptions. Native agents
  (`powerflow:builder`) need no setup.
- Check it yourself: `git status` shows only allowed paths, then `flow proof`.
  A worker's report is a claim until the engine has run the checks.
- File what is under `Found:` with `flow found`. A hook does it for native agents.
- Failed twice with the same brief: the brief is the problem.

The reviewer never sees the worker's report. Give it the output of `flow brief`
and nothing else. Outside Claude Code, save its answer and run `flow review FILE`.
