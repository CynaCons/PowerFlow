# Hooks

What happens by itself in every session of a project that uses PowerFlow.

| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| SRS-HOOK-001 | The engine shall stay silent in a project without `.powerflow/config.json`. | constraint | INT-5f9d | must | Every hook event in such a project prints nothing and creates no file | Test | agreed | passed: test_srs_hook_001_silent_until_set_up |
| SRS-HOOK-002 | The engine shall put the profile, active lessons, open request and current plan iteration in front of the agent when a session starts, resumes or is compacted. | functional | INT-5f9d | must | The session-start output contains the text of all four | Test | agreed | passed: test_srs_hook_002_session_start_shows_what_matters |
| SRS-HOOK-003 | The session-start text shall be at most 6,000 characters. | performance | INT-5f9d | must | With an oversized profile and plan the output is 6,000 characters or less | Test | agreed | passed: test_srs_hook_003_session_start_is_bounded |
| SRS-HOOK-004 | The engine shall save each user message word for word before the agent works on it. | functional | INT-5f9d | must | The ledger row equals the message, including line breaks and non-ASCII letters | Test | agreed | passed: test_srs_hook_004_words_are_kept_exactly |
| SRS-HOOK-005 | The engine shall not save messages from other agents or from the system as the user's words. | data | INT-5f9d | must | A message that begins with an agent or system tag leaves no 'said' row | Test | agreed | passed: test_srs_hook_005_other_agents_are_not_the_user[<coordinator-relay>\nhi] (+2) |
| SRS-HOOK-006 | Each turn shall start with the open request, its proof state and the next plan tasks, in at most 900 characters. | functional | INT-5f9d | must | The turn-start output names the request ID, the state and the iteration, within the limit | Test | agreed | passed: test_srs_hook_006_turn_start_is_short_and_current |
| SRS-HOOK-007 | The engine shall send the agent back once when files changed during the turn and the tracked plan or board did not. | functional | INT-5f9d | must | The first stop is blocked with a reason, the second is let through | Test | agreed | passed: test_srs_hook_007_board_can_count_too[either-True-False] (+7) |
| SRS-HOOK-008 | The engine shall let a turn end when no project file changed. | functional | INT-5f9d | must | Stop prints nothing after a turn that only read files | Test | agreed | passed: test_srs_hook_008_questions_end_freely |
| SRS-HOOK-009 | The engine shall refuse edits of the plan and of its own records with the file tools. | security | INT-5f9d | must | An edit of PLAN.md or `.powerflow/lessons/` is denied, an edit of a source file is not | Test | agreed | passed: test_srs_hook_009_records_are_protected |
| SRS-HOOK-010 | The engine shall refuse a commit that contains eight consecutive words of a saved user message. | security | INT-5f9d | must | A commit with such a sentence in the diff or the message is denied, and passes with the documented override | Test | agreed | passed: test_srs_hook_010_their_words_stay_home (+4) |
| SRS-HOOK-011 | A failing hook shall let the work continue and show the user that its checks did not run. | functional | INT-5f9d | must | With a corrupt session file the hook exits 0 and prints a systemMessage | Test | agreed | passed: test_srs_hook_011_a_broken_hook_is_loud_and_harmless |
| SRS-HOOK-012 | The engine shall tell the agent at the next turn when the previous turn was interrupted. | functional | INT-5f9d | should | A turn start without a turn end before it produces the notice | Test | agreed | passed: test_srs_hook_012_interrupted_turn_is_noticed |
| SRS-HOOK-013 | Hooks shall leave the user's git index and object store unchanged. | constraint | INT-5f9d | must | The list of files under `.git` is the same before and after a turn | Test | agreed | passed: test_srs_hook_013_git_is_left_alone |
| SRS-HOOK-014 | The end-of-turn check shall cover every project in which the session has an open request. | functional | INT-22878b | must | A turn in project A that changes only files of project B is sent back because the plan of B did not change | Test | agreed | passed: test_srs_hook_014_other_projects_are_checked_too |
| SRS-HOOK-015 | The findings listed by a worker shall be added to the open request. | functional | INT-22878b | must | A worker message with a Found section of two lines adds two side findings | Test | agreed | passed: test_srs_hook_015_what_workers_find |

## Analysis

Consistent with D11 and D16 (plan first, status last). Feasible in Claude Code; Codex reads the same hook file format, not yet run there. Affects every session of an opted-in project: the limits in 003 and 006 bound the cost.
