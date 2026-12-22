<p align="center">
  <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/flow.svg" width="72" height="72" alt="">
</p>

<h1 align="center">PowerFlow</h1>

<p align="center">
  <b>Say it roughly. Get it proven.</b><br>
  A Claude Code plugin that turns your words into a working prompt, a requirements table and a checked result, and learns from your corrections.
</p>

<p align="center">
  <a href="https://github.com/CynaCons/PowerFlow/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/CynaCons/PowerFlow?label=release&color=93329e"></a>
  <a href="https://github.com/CynaCons/PowerFlow/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/CynaCons/PowerFlow/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-14181A">
  <a href="https://github.com/CynaCons/PowerFlow/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-14181A"></a>
</p>

<p align="center">
  <a href="https://cynacons.github.io/PowerFlow/">Website</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/DESIGN.md">How the engine works</a> ·
  <a href="docs/srs/README.md">Its own requirements</a> ·
  <a href="AGENTS.md">For agents: AGENTS.md</a> ·
  <a href="https://github.com/CynaCons/PowerFlow/releases">Releases</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/docs/assets/requirements-dark.png">
  <img alt="A requirements table with four rows for a CSV export: ID, requirement, type, source, priority, verification criterion, method, status and evidence naming the passed test" src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/docs/assets/requirements-light.png" width="100%">
</picture>

<sub>From a made-up invoice project run through the real engine. The Evidence column is written by the engine from test results.</sub>

You talk to one coordinator, in whatever words come out. It works out what you mean, says in at
most five lines what it understood and assumed, and carries on. You get back a short card: what
now works, what is still open, what it assumed.

- **Your words become a prompt.** The coordinator writes the instruction it would have liked to
  get, and follows it itself or hands parts to workers.
- **Requirements like in Automotive SPICE.** One table, nine columns, one testable "shall" per
  row. Vague or unsourced rows are sent back. ASPICE-like, not evidence of conformity.
- **Proof it runs itself.** Checks are tied to the exact code. New tests must also fail on the
  code from before, and each promised result is tried for real.
- **It learns what to ask.** Assumptions you overturn are counted per kind. Often wrong about
  names? Next time it asks. Silence never counts as agreement.
- **Everything learned can be undone**, and the rules it runs on change only with a release.

## Quick start

```bash
claude plugin marketplace add CynaCons/PowerFlow
claude plugin install powerflow@powerflow
pip install powerplan-mcp
```

Then, in a project, tell Claude: *"set up PowerFlow here"*. Until you do that, the plugin does
nothing there. It needs Python 3.10 or newer and git. After that, just talk.

| Command | What it shows |
|---|---|
| `/powerflow:trace` | What happened behind the scenes, as text or one HTML page |
| `/powerflow:improve` | What it learned, tidied up, or taken back |
| `/powerflow:scout` | A round through provider news and papers, at most five proposals |

## How it works

Two loops around a fixed core. [docs/DESIGN.md](docs/DESIGN.md) is the full description, with
the source of each borrowed idea and which ones are bets.

| | |
|---|---|
| **Request** | words → prompt → plan → requirements → build → proof → look at it → answer |
| **Learning** | correction or surprise → lesson → sleep → reflex or tested skill → next request |
| **Core** | hooks, checks, limits, and a record of every change it makes to itself |

A small fix goes through two short sections and one proof. A feature adds the table and tests that
fail without the change. Risky work adds research, a design talked through with a second agent, and
an independent review that starts from your words.

## In the repository

| Path | What |
|---|---|
| `engine/` | The `flow` command. Standard library only, calls no model |
| `hooks/` | What runs at the start and end of a turn, and before a commit |
| `skills/`, `agents/` | `flow`, `improve`, `trace`, `scout`, the method, and the worker roles |
| `docs/srs/` | PowerFlow's own requirements, in the format it asks of you |
| `.powerflow/` | PowerFlow run on itself: settings and history, without anyone's words |

## Limits

- Tested on Linux and Windows. The hooks ran in Claude Code with scripted model replies. Codex
  reads the same hook format, but that has not been tried.
- It guards against carelessness. An agent with a shell can get around it.
- That it gives better results is not shown by numbers yet. So far it built itself from 0.4 on, and one
  feature of PowerSpawn. The history it keeps is there to answer this later.
- Your words stay in `.powerflow/local/`, which git ignores.

## Part of the Power tools

PowerFlow is one of nine local-first tools for working with coding agents. Each works on its
own; together they cover the request, plan, work, talk, review and agreement.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/power-tools-dark.svg">
  <img alt="How the Power tools fit: PowerFlow turns your words into a prompt, a plan, requirements and proof, and drives the others. PowerPlan holds the plan, the Agent Board shows the work, PowerSpawn starts the agents. PowerScroll, PowerChannel, PowerRoadmap, PowerConsensus and PowerGit stand beside them." src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/power-tools-light.svg" width="100%">
</picture>

| Tool | What it is | With PowerFlow |
|---|---|---|
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/flow.svg" width="22" height="22" alt=""><br>**PowerFlow** | Turns a rough request into proven work, and learns how you want it done. [Website](https://cynacons.github.io/PowerFlow/) | *This repository.* |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/plan.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/powerplan">PowerPlan</a> | Your `PLAN.md` as an editor for you and an MCP API for your agents. [Website](https://cynacons.github.io/powerplan/) | Keeps the plan. PowerFlow asks for a task before a change counts as done. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/board.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerBoard">PowerBoard</a> | A task board for people and agents, in one editable HTML file. [Website](https://cynacons.github.io/PowerBoard/) | Shows the plan of a request as cards, sent there by PowerPlan. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/spawn.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerSpawn">PowerSpawn</a> | Starts Claude, Codex, Gemini and other coding agents, and keeps a paper trail. [Website](https://powerspawn.com/) | Starts workers from other providers, each with a complete brief. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/channel.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerChannel">PowerChannel</a> | Named channels where the agents you have open talk to each other. [Website](https://cynacons.github.io/PowerChannel/) | — |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/scroll.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerScroll">PowerScroll</a> | A visual notebook in one HTML file, with an Agent Board and plan pages. [Website](https://cynacons.github.io/PowerScroll/) | Shows the plan and the Agent Board while a request runs. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/roadmap.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/powerroadmap">PowerRoadmap</a> | Calendar-true Gantt charts you can present, in one HTML file. [Website](https://cynacons.github.io/powerroadmap/) | — |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/consensus.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerConsensus">PowerConsensus</a> | Agents from different vendors agree on one document, measured and recorded. [Website](https://cynacons.github.io/PowerConsensus/) | For a document several vendors should agree on. |
| <img src="https://raw.githubusercontent.com/CynaCons/PowerFlow/main/site/family/marks/git.svg" width="22" height="22" alt=""><br><a href="https://github.com/CynaCons/PowerGit">PowerGit</a> | A desktop git client where your coding agents bring their work for your review. [Website](https://cynacons.github.io/PowerGit/) | — |

## Licence

MIT. Built by [CynaCons](https://github.com/CynaCons) with coding agents.
