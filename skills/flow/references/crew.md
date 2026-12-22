# Briefing a worker

A worker knows only what the brief says. Start from the working prompt of the
request and cut it down to the worker's part.

```
Goal: <the result, one or two sentences>
Requirements: <the rows it must satisfy, pasted>
Context: <path:line and what is there now, lessons that apply>
You may change: <paths>. Nothing else. No plan, no requirements, no commits.
Done when: <command> prints <this>.
Report: what changed, then "Evidence:" with each command, its exit code and the
test counts, then what is open.
```

- Parallel only when the paths don't overlap. At most `max_workers`.
- Start with the model in `worker`. Step up only after it failed with a good
  brief. `flow page` shows who built well here before.
- PowerSpawn reaches other providers and other subscriptions. Native agents
  (`powerflow:builder`) need no setup.
- Check it yourself: `git status` shows only allowed paths, then `flow proof`.
  A worker's report is a claim until the engine has run the checks.
- Failed twice with the same brief: the brief is the problem.

The reviewer never sees the worker's report. Give it the output of `flow brief`
and nothing else. Outside Claude Code, save its answer and run `flow review FILE`.
