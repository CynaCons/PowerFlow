# Evolution

How a skill changes without getting worse.

| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| SRS-EVO-001 | A new version of a skill shall be installed only when it passes at least 3 more tries than the current one on past requests. | functional | INT-0d27cc | must | With a scripted agent that succeeds only with the new version it is installed, with one that always succeeds it is not | Test | agreed | passed: test_srs_evo_001_srs_evo_005_srs_evo_006_srs_evo_007_a_whole_try |
| SRS-EVO-002 | A new version shall be refused when a past request that worked in at least 2 of 3 tries now works in at most 1. | safety | INT-0d27cc | must | With gains on four requests and a loss on the fifth the result names the fifth | Test | agreed | passed: test_srs_evo_002_nothing_may_break |
| SRS-EVO-003 | A try shall state the number of agent runs and wait for a second command. | constraint | INT-0d27cc | must | Without `--go` the number is printed and the agent is not started | Test | agreed | passed: test_srs_evo_003_it_says_what_it_costs |
| SRS-EVO-004 | A new version with more than 4 separate edits or more than 8,000 characters shall be refused. | constraint | INT-0d27cc | must | Five edits are refused with their number, a long file with the limit | Test | agreed | passed: test_srs_evo_004_small_steps |
| SRS-EVO-005 | A version that failed shall not be tried again unchanged. | functional | INT-0d27cc | must | The second try of the same folder is refused before an agent starts | Test | agreed | passed: test_srs_evo_001_srs_evo_005_srs_evo_006_srs_evo_007_a_whole_try |
| SRS-EVO-006 | The agent in a try shall not see the solution in the git history. | security | INT-0d27cc | must | The scripted agent finds one commit in its copy and no powerflow references | Test | agreed | passed: test_srs_evo_001_srs_evo_005_srs_evo_006_srs_evo_007_a_whole_try |
| SRS-EVO-007 | A try shall stop after two rounds when the new version is not ahead. | performance | INT-0d27cc | should | With an agent that always succeeds only two of three rounds are run | Test | agreed | passed: test_srs_evo_001_srs_evo_005_srs_evo_006_srs_evo_007_a_whole_try |
| SRS-EVO-008 | Adding a reflex shall state in how many past requests it would have spoken up. | functional | INT-0d27cc | must | After two requests that added the pattern and one that did not, the output says 2 | Test | agreed | passed: test_srs_evo_008_a_reflex_knows_the_past |
| SRS-EVO-009 | A try that was cut off shall continue where it stopped and leave no worktree behind. | functional | INT-0d27cc | must | After a termination signal one worktree is left, the project's own, and the second start runs fewer agents | Test | agreed | passed: test_srs_evo_009_a_cut_off_try_goes_on |
| SRS-EVO-011 | An agent that fails to run shall not count for or against a skill. | functional | INT-0d27cc | must | With a missing program the try stops with its message, and after a repair the same version is tried and judged | Test | agreed | passed: test_srs_evo_011_an_agent_that_does_not_run_judges_nothing |
| SRS-EVO-012 | A try that is stopped or runs out of time shall leave no agent running. | functional | INT-0d27cc | must | With an agent that starts a child process neither is alive 2 s after the time limit or a termination signal | Test | agreed | passed: test_srs_evo_012_nothing_keeps_running[late] (+2) |
| SRS-EVO-013 | Results kept from a try that was cut off shall be used only with the same skills, agent command and checks. | functional | INT-0d27cc | must | After a change of the current skill the second start runs all agents again | Test | agreed | passed: test_srs_evo_013_kept_results_fit_only_the_same_try |
| SRS-EVO-010 | Only requests with their own test files shall be used to judge a skill. | functional | INT-0d27cc | must | Five closed requests verified by review give no exam | Test | agreed | passed: test_srs_evo_010_requests_without_tests_are_no_exam |

## Analysis

Feasible because each closed request keeps its working prompt, the code from
before and the tests that failed there. It costs real agent runs, up to 48, so
003 makes it a decision. A gain of 3 is a coarse bar, not statistics: with
five requests and three tries each, small improvements will be missed.
Affects `.claude/skills/` of the project, never the skills of the plugin (D18).
