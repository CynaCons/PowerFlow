# Changelog

Release notes are the closed iterations of [PLAN.md](PLAN.md). This
file's top section is the version, and the skill names the same one.

## 0.9.2 — 2026-12-31

**Install it with one command.** In your project, run
`npx skills add CynaCons/PowerFlow`, then tell your agent: *"Set up PowerFlow in
this project"*. Asking your agent to set it up from the link still works.

If you copied the folder before, the same command replaces it. After that,
`npx skills update powerflow` keeps it current.

## 0.9.1 — 2026-12-31

**Limits for work you aren't there for.** Before it carries on alone, your agent
settles what it won't touch and how much the work is worth. It stops when it no
longer makes progress, and leaves things so that a new session can pick them up.

To get it, tell your agent: *"update PowerFlow"*.

## 0.9.0 — 2026-12-22

**No plugin any more.** PowerFlow is a plain folder in your project.

- To set it up, tell your agent: *"Set up PowerFlow from
  https://github.com/CynaCons/PowerFlow"*. To update it: *"update PowerFlow"*.
- PowerPlan is no longer registered for you. The README says how to add it.

**Coming from the plugin:** run `claude plugin uninstall powerflow@powerflow`
and `claude plugin marketplace remove powerflow`, then set it up as above.

## 0.8.0 — 2026-12-22

**Started again, much smaller.** The engine, its hooks, its commands and the
`.powerflow/` folder are gone. PowerFlow is now one skill.

- Your agent turns each message into a better brief, using what you said before,
  and judges whether to look around, ask, act or carry on alone.
- Plans and checks grow with the work. Small things stay small.
- It works alone, with workers, or both, and can talk hard decisions through
  with a rubber duck.
- It assesses its own work against what you asked for.
- What it learns goes into `knowledge/`, one file per domain.
- It was compared blind with a plain agent before the release, lost, and was
  revised. The numbers are in [docs/DESIGN.md](docs/DESIGN.md#what-isnt-known).

**Coming from 0.7:** you can delete `.powerflow/` from your projects. The
commands `/powerflow:trace`, `/powerflow:improve` and `/powerflow:scout`, and
the CI guards in `extras/`, no longer exist.

Earlier versions were a different, heavier design. Their notes are with the
[releases](https://github.com/CynaCons/PowerFlow/releases).
