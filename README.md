<p align="center">
  <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/flow.svg" width="72" height="72" alt="">
</p>

<h1 align="center">PowerFlow: help your AI agent work out what you mean</h1>

<p align="center">
  <b>Say it roughly. Get what you meant.</b><br>
  One skill that helps your coding agent read your intent, plan in proportion and remember what it learns.
</p>

<p align="center">
  <a href="https://github.com/CynaCons/PowerFlow/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/CynaCons/PowerFlow?label=release&color=93329e"></a>
  <a href="https://github.com/CynaCons/PowerFlow/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/CynaCons/PowerFlow/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/CynaCons/PowerFlow/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-14181A"></a>
</p>

<p align="center">
  <a href="https://cynacons.github.io/PowerFlow/">Website</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/DESIGN.md">Why it works this way</a> ·
  <a href="AGENTS.md">For agents: AGENTS.md</a> ·
  <a href="https://github.com/CynaCons/PowerFlow/releases">Releases</a>
</p>

You talk to one agent, in whatever words come out. PowerFlow is the guidance it works by.

- **It works out what you mean.** Each message becomes a better brief, using what you said before,
  what you rejected and what the project knows.
- **It reads the moment.** Time to look around, to ask, to act, or to carry on alone overnight. It
  judges from the context, not from a rule.
- **It plans and checks in proportion.** Nothing for a quick fix, a few lines in the chat, or a full
  plan with requirements for something big.
- **It works alone, with workers, or both.** Hard decisions it talks through with a rubber duck.
- **It assesses itself.** Before it says "done", it goes back to your words and looks at the real
  result.
- **It learns.** What matters later goes into a library in your project, one file per domain. What
  only mattered today doesn't.

## Quick start

In your project, run this (it needs [Node.js](https://nodejs.org)):

```bash
npx skills add CynaCons/PowerFlow
```

Then tell your agent:

> Set up PowerFlow in this project

The command adds one folder of text files, for Claude Code, Codex and other agents. Your agent adds a
line to your `AGENTS.md`, so that every later session uses it. Commit both, and it works wherever the
project is opened. After that, just talk.

**Without Node.js**, tell your agent *"Set up PowerFlow from https://github.com/CynaCons/PowerFlow"*,
and it does both steps.

**To update**, run `npx skills update powerflow`, or say *"update PowerFlow"*. **To remove it**, run
`npx skills remove powerflow` and delete the line.

<details>
<summary>What the agent does, or how to do it by hand</summary>

1. Copy [`skills/powerflow`](skills/powerflow) from this repository to `.claude/skills/powerflow` in
   the project for Claude Code, or to `.agents/skills/powerflow` for Codex and other agents that read
   that folder. Clone outside the project, so that nothing else stays behind. To update, replace the
   whole folder. To remove it, delete the folder.
2. Say in the project's `AGENTS.md` that agents load the `powerflow` skill when they start a piece of
   work, and make sure `CLAUDE.md` leads there if Claude Code is used.
   [The template](skills/powerflow/templates/AGENTS.md) has the wording. If there is no `AGENTS.md`
   yet, that paragraph is enough to start one. Add `knowledge/INDEX.md` from the templates too.

For all your projects on one computer, use `~/.claude/skills/powerflow` instead, or add `-g` to the
`npx` command. The [`skills` command](https://github.com/vercel-labs/skills) is made by Vercel, not by
PowerFlow. It reports installs anonymously to [skills.sh](https://skills.sh), unless you set
`DISABLE_TELEMETRY=1`.

</details>

<details>
<summary>Coming from the plugin (0.8 and earlier)</summary>

PowerFlow is no longer a plugin. Remove it, then set it up as above:

```bash
claude plugin uninstall powerflow@powerflow
claude plugin marketplace remove powerflow
```

</details>

## What's inside

| Path | What |
|---|---|
| [`skills/powerflow/SKILL.md`](skills/powerflow/SKILL.md) | The whole method, on about three pages |
| [`briefs/`](skills/powerflow/briefs) | For a worker, for the rubber duck, and for tidying the library |
| [`templates/`](skills/powerflow/templates) | `AGENTS.md`, `PRD.md`, `PLAN.md`, a plan per feature, and the library's index |

PowerFlow works on its own. If you want your agents to write plans through
[PowerPlan](https://github.com/CynaCons/powerplan), [add it](https://github.com/CynaCons/powerplan#readme)
separately: `claude mcp add --scope user powerplan -- uvx powerplan-mcp`.

## Limits

- It is guidance. Nothing forces an agent to follow it.
- It has not been shown to beat a plain agent. In a small blind test on first answers it won three of
  five new requests, mostly by a little. [The numbers](docs/DESIGN.md#what-isnt-known)

## Part of Power Tools for AI agents

PowerFlow is one of nine local-first tools for working with coding agents. Each works on its
own; together they cover the request, plan, work, talk, review and agreement.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/power-tools-dark.svg">
  <img alt="How Power Tools for AI agents fit together: PowerFlow works out what you mean and guides the work from your words to the answer. PowerPlan holds the plan, the Agent Board shows the work, PowerSpawn starts the agents. PowerScroll, PowerChannel, PowerRoadmap, PowerConsensus and PowerGit stand beside them." src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/power-tools-light.svg" width="100%">
</picture>

| Tool | What it is | With PowerFlow |
|---|---|---|
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/flow.svg" width="22" height="22" alt=""><br>**PowerFlow** | Helps your agent work out what you mean, and remember what it learns. [Website](https://cynacons.github.io/PowerFlow/) | *This repository.* |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/plan.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/powerplan">PowerPlan</a> | Your `PLAN.md` as an editor for you and an MCP API for your agents. [Website](https://cynacons.github.io/powerplan/) | Keeps the plan, when the work deserves one. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/board.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerBoard">PowerBoard</a> | A task board for people and agents, in one editable HTML file. [Website](https://cynacons.github.io/PowerBoard/) | Shows the plan as cards, sent there by PowerPlan. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/spawn.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerSpawn">PowerSpawn</a> | Starts Claude, Codex, Gemini and other coding agents, and keeps a paper trail. [Website](https://powerspawn.com/) | Starts the workers, with the model and effort that fit. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/channel.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerChannel">PowerChannel</a> | Named channels where the agents you have open talk to each other. [Website](https://cynacons.github.io/PowerChannel/) | — |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/scroll.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerScroll">PowerScroll</a> | A visual notebook in one HTML file, with an Agent Board and plan pages. [Website](https://cynacons.github.io/PowerScroll/) | Shows the plan and the Agent Board while agents work. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/roadmap.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/powerroadmap">PowerRoadmap</a> | Calendar-true Gantt charts you can present, in one HTML file. [Website](https://cynacons.github.io/powerroadmap/) | — |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/consensus.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerConsensus">PowerConsensus</a> | Agents from different vendors agree on one document, measured and recorded. [Website](https://cynacons.github.io/PowerConsensus/) | For a document several vendors should agree on. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/git.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerGit">PowerGit</a> | A desktop git client where your coding agents bring their work for your review. [Website](https://cynacons.github.io/PowerGit/) | — |

## Licence

MIT. Built by [CynaCons](https://github.com/CynaCons) with coding agents.
