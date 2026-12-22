# Packaging

How the plugin is built, checked and released.

- **The plugin always brings PowerPlan.** The loader reads `.mcp.json` in the
  plugin root, and an empty `mcpServers` in `plugin.json` doesn't switch it off.
  Source: tested in September 2026; DECISIONS.md, D14.
