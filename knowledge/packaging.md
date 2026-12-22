# Packaging

How the skill is installed, checked and released.

- **No plugin.** The owner doesn't like plugins. The skill is a folder that is
  copied into a project, so nothing may depend on an installer. Source:
  DECISIONS.md, D24.
- **An update replaces the whole folder.** Anything a project wrote into it is
  lost, so the skill sends project-specific changes to `AGENTS.md`. Source:
  SKILL.md, "This folder".
