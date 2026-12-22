---
name: trace
description: Show what PowerFlow did behind the scenes in this project - requests, assumptions, proofs, reviews, surprise, lessons. Use when the user asks what happened, why something was done, or to see the trace.
argument-hint: "[request ID, or nothing]"
allowed-tools: Bash
---

Run `python3 "${CLAUDE_PLUGIN_ROOT}/engine/flow.py" trace $ARGUMENTS` (`python`
on Windows) and answer the user's question from it in plain sentences. With no
question, show the output as it is.

For the full picture, `... flow.py page` writes one HTML file and prints its
path. Open it for them or give them the path. It contains their own words, so
don't publish it.
