# Requests

One request from rough words to a closed result.

| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| SRS-FLOW-001 | A request shall be opened only with the sections Said, Implied, Assumed, Done when and Working prompt filled in. | functional | INT-5f9d | must | Opening with an empty section is refused and the message names it | Test | agreed | passed: test_srs_flow_001_sections_are_needed |
| SRS-FLOW-002 | Opening a request shall record the size, the files expected to change and the chance that the first proof passes. | data | INT-5f9d | must | The stored request holds all three, and opening without files is refused | Test | agreed | passed: test_srs_flow_002_prediction_is_recorded |
| SRS-FLOW-003 | Opening a request shall add the user's messages since the last request, word for word. | functional | INT-5f9d | must | The request file contains both messages of a two-message request | Test | agreed | passed: test_srs_flow_003_their_words_go_in |
| SRS-FLOW-004 | The engine shall keep a snapshot of the project at opening without touching the branch or the index. | functional | INT-5f9d | must | The snapshot holds an uncommitted file while `git status` stays the same | Test | agreed | passed: test_srs_flow_004_snapshot_without_side_effects |
| SRS-FLOW-005 | Each session shall have its own open request. | functional | INT-5f9d | must | Two sessions in one project each see only the request they opened | Test | agreed | passed: test_srs_flow_005_one_request_per_session |
| SRS-FLOW-006 | An open request shall be continued from another session. | functional | INT-5f9d | must | After resume in a second session the working prompt is shown there | Test | agreed | passed: test_srs_flow_006_resume_elsewhere |
| SRS-FLOW-007 | Closing shall be refused with the complete list of what is missing. | functional | INT-5f9d | must | A request with no proof and no requirement row is refused with both reasons in one message | Test | agreed | passed: test_srs_flow_007_everything_missing_is_listed |
| SRS-FLOW-008 | Closing a small request that changed more than 3 source files or 150 lines shall be refused until its size is raised. | constraint | INT-5f9d | must | A fourth changed source file blocks closing at size S | Test | agreed | passed: test_srs_flow_008_small_has_a_limit |
| SRS-FLOW-009 | Closing a large request shall need a passing independent review of the current code. | functional | INT-5f9d | must | Closing is refused before the verdict, and again when the code changes after it | Test | agreed | passed: test_srs_flow_009_large_needs_a_fresh_review |
| SRS-FLOW-010 | The verdict shall be read from the reviewer's own final message. | security | INT-5f9d | must | A verdict with a wrong code is rejected, the right one is stored as witnessed | Test | agreed | passed: test_srs_flow_010_verdict_comes_from_the_reviewer |
| SRS-FLOW-011 | Closing shall write a record without words or title to the committed history. | security | INT-5f9d | must | The history file contains neither the title nor any user message | Test | agreed | passed: test_srs_flow_011_history_has_no_words |
| SRS-FLOW-012 | New words shall update an open request without losing the earlier ones. | functional | INT-5f9d | must | After amend both the old and the new message are in the request file | Test | agreed | passed: test_srs_flow_012_short_messages_are_kept (+1) |

## Analysis

The coordinator can do all of this alone (`solo`) or hand the working prompt to workers (`crew`). Records with the user's words stay in `.powerflow/local/`, so a throwaway machine loses them; the history file keeps what learning needs.
