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
| SRS-FLOW-012 | New words shall update an open request without losing the earlier ones. | functional | INT-5f9d | must | After amend both the old and the new message are in the request file | Test | agreed | passed: test_srs_flow_012_new_words_are_added (+1) |
| SRS-FLOW-013 | Closing a feature shall be refused while a done-when line has neither an observation nor a reason to stay open. | functional | INT-22878b | must | With two lines and one observation, closing names the other line; with a reason for it, closing works | Test | agreed | passed: test_srs_flow_013_done_when_is_looked_at |
| SRS-FLOW-014 | An observation of a done-when line shall count only for the code it was made on. | functional | INT-22878b | must | After a source file changes, closing asks to look at that line again | Test | agreed | passed: test_srs_flow_014_a_look_expires_with_the_code |
| SRS-FLOW-015 | Closing shall print a card with the state of each done-when line, the assumptions, the proof, the exceptions and the side findings. | usability | INT-22878b | must | The output of closing contains all five, and `flow card` prints the same text later | Test | agreed | passed: test_srs_flow_015_the_card_says_it_all |
| SRS-FLOW-016 | Closing shall be refused while a side finding has no destination. | functional | INT-22878b | must | A finding without a destination blocks closing by its text, one with a destination is on the card | Test | agreed | passed: test_srs_flow_016_findings_need_a_destination |
| SRS-FLOW-017 | The engine shall write the brief for a worker from the working prompt, the requirement rows, the lessons for its paths and the allowed paths. | functional | INT-22878b | must | The brief contains all four and leaves out a lesson about other paths | Test | agreed | passed: test_srs_flow_017_the_engine_briefs_workers |
| SRS-FLOW-018 | A request shall include what the user said to the same session in another project. | functional | INT-22878b | must | Words said in project A are in the request that the session opens in project B | Test | agreed | passed: test_srs_flow_018_words_follow_the_session |

## Analysis

The coordinator can do all of this alone (`solo`) or hand the working prompt to workers (`crew`). Records with the user's words stay in `.powerflow/local/`, so a throwaway machine loses them; the history file keeps what learning needs.
