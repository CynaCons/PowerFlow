# Looking behind the scenes

Observability for the person who only talks to the coordinator.

| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| SRS-VIEW-001 | `flow trace ID` shall show assumptions, predictions, proofs, reviews and surprise of one request. | functional | INT-5f9d | must | The output of a closed request contains all five | Test | agreed | passed: test_srs_view_001_trace_of_a_request |
| SRS-VIEW-002 | `flow page` shall write one HTML file that works without a server or network. | functional | INT-5f9d | must | The file has no external URL and lists requests, requirements and lessons | Test | agreed | passed: test_srs_view_002_page_stands_alone |
| SRS-VIEW-003 | The page shall show user text as text. | security | INT-5f9d | must | A message with a script tag appears escaped | Test | agreed | passed: test_srs_view_003_page_escapes_text |

## Analysis

The page contains the user's words, so it is written to the uncommitted folder unless a path is given.
