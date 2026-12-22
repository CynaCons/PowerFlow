# Requirements: PowerFlow

One `SRS-<feature>.md` per feature. The table is ASPICE-like: it carries what
Automotive SPICE 4.0 asks of software requirements (SWE.1) in nine columns.

| Column | Meaning |
|---|---|
| ID | `SRS-<FEAT>-NNN`. The tag belongs to one file. Numbers are never reused |
| Requirement | One testable *shall*, with a number where there is a limit |
| Type | functional, interface, performance, safety, security, usability, constraint, data |
| Source | Where it comes from: a request `INT-…`, a parent requirement, a decision `D…` |
| Priority | must, should, could |
| Verification criterion | What is observed and what the expected result is |
| Method | Test, Analysis, Review, Demo |
| Status | draft, agreed, rejected, `superseded by SRS-…` |
| Evidence | Written by the engine from the last proof. Never by hand |

Below the table, `## Analysis` says whether the set is consistent and
feasible, and what it affects around it. Rows come before the code. A changed
requirement is a new row, and the old one is marked superseded.

`flow req` checks all of this and shows what is verified.

## Tags

| Tag | File | Feature |
|---|---|---|
| HOOK | SRS-hooks.md | What happens by itself |
| FLOW | SRS-requests.md | One request from words to closed |
| PROOF | SRS-proof.md | Proof and requirements tables |
| LEARN | SRS-learning.md | Lessons, reflexes, sleep |
| EVO | SRS-evolution.md | Skill changes that prove themselves |
| VIEW | SRS-trace.md | Looking behind the scenes |
