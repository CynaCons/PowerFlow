# Packaging

How the skill is installed, checked and released.

- **No plugin.** The owner doesn't like plugins. The skill is a folder that is
  copied into a project, so nothing may depend on an installer. Source:
  DECISIONS.md, D24.
- **`npx skills add` is a convenience, not a dependency.** It finds the skill
  because it is at `skills/powerflow/SKILL.md`, so keep that path. It copies
  files only; the line in `AGENTS.md` is still the agent's job. It keeps the
  folder in `.agents/skills`, links `.claude/skills` to it and records it in
  `skills-lock.json`. Source: tried with `skills` 1.13.1, 2026-12-31.
- **skills.sh has no submission form.** A skill appears there after somebody
  installs it with that command and telemetry on. Source: skills.sh/docs/faq.
- **An update replaces the whole folder.** Anything a project wrote into it is
  lost, so the skill sends project-specific changes to `AGENTS.md`. Source:
  SKILL.md, "This folder".
