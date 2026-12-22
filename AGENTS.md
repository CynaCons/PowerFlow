# PowerFlow

One skill for coding agents, a plain folder that is copied into a project. The
product is `skills/powerflow/`; [README.md](README.md#quick-start) says how to
set it up elsewhere, [PRD.md](PRD.md) says what it is for and
[docs/DESIGN.md](docs/DESIGN.md) why it looks like this.

Work the PowerFlow way: read [the skill](skills/powerflow/SKILL.md) when you
start a piece of work. What the project has learned is in
[knowledge/INDEX.md](knowledge/INDEX.md).

## Commands

```bash
pip install powerplan-mcp      # once, for the plan
python scripts/check.py        # plan, versions, skill and links
```

## Good to know

- A merge to `main` with a new version at the top of `CHANGELOG.md` is a
  release. The skill's `metadata.version` must name the same version.
- `PLAN.md` is written through PowerPlan. Settled choices go to `DECISIONS.md`,
  which is only added to.
- `site/family/` is the same in every Power tools repository. Don't change it
  only here.
