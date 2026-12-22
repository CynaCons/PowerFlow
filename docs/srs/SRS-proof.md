# Proof and requirements tables

How the engine decides that something is done.

| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| SRS-PROOF-001 | The engine shall run the configured checks itself and store exit code, test results and duration. | functional | INT-5f9d | must | A failing check gives a stored proof that is not ok | Test | agreed | passed: test_srs_proof_001_checks_are_run_by_the_engine |
| SRS-PROOF-002 | A proof shall count only for the exact project content it was made on. | functional | INT-5f9d | must | Changing a source file after the proof blocks closing, changing the plan does not | Test | agreed | passed: test_srs_proof_002_proof_expires_with_the_code (+6) |
| SRS-PROOF-003 | Closing a feature shall need, for each requirement, a test that fails on the code from before the request. | functional | INT-5f9d | must | A test that also passes on the old code blocks closing and is named | Test | agreed | passed: test_srs_proof_003_the_test_must_fail_without_the_change (+7) |
| SRS-PROOF-004 | Closing shall be refused when fewer tests pass than before the request, unless a reason is given. | functional | INT-5f9d | must | Deleting a test blocks closing, and `--fewer-tests` with a reason lets it through | Test | agreed | passed: test_srs_proof_004_lost_tests_are_noticed (+2) |
| SRS-PROOF-005 | A test shall be linked to a requirement by the ID in its name. | interface | INT-5f9d | must | `test_srs_io_003_saves` and `SRS-IO-003 saves` both count for SRS-IO-003 | Test | agreed | passed: test_srs_proof_005_ids_in_names |
| SRS-PROOF-006 | The engine shall report requirement rows that are not atomic, vague, unsourced or without a measurable criterion. | functional | INT-5f9d | must | Each of the four defects in a sample table gives its own finding | Test | agreed | passed: test_srs_proof_006_rows_are_analysed |
| SRS-PROOF-007 | The engine shall write only the Evidence column of a requirements table. | constraint | INT-5f9d | must | After a proof the file differs only inside Evidence cells | Test | agreed | passed: test_srs_proof_007_only_evidence_is_written |
| SRS-PROOF-008 | A requirement that a test can't verify shall accept a recorded observation instead. | functional | INT-5f9d | should | An Analysis row counts as verified after `flow proof --req` with a note | Test | agreed | passed: test_srs_proof_008_observations_count_for_other_methods |
| SRS-PROOF-009 | The engine shall report tests that name a requirement which does not exist. | functional | INT-5f9d | should | A test for SRS-IO-999 is listed as a problem | Test | agreed | passed: test_srs_proof_009_stray_ids_are_reported |
| SRS-PROOF-010 | A partial proof shall not count for closing. | functional | INT-5f9d | must | After `flow proof lint` with two checks configured, closing is refused | Test | agreed | passed: test_srs_proof_010_partial_proofs_do_not_close |
| SRS-PROOF-013 | A run on the old code that was cut off by the time limit shall not count as failed tests. | functional | INT-0d27cc | must | With a test that waits forever on the old code closing is refused and says why | Test | agreed | passed: test_srs_proof_013_an_old_run_that_was_cut_off_shows_nothing |
| SRS-PROOF-012 | Tests broken by a request that was set aside or dropped shall not count as old failures. | functional | INT-0d27cc | must | After breaking a test, parking and opening a new request, closing is refused | Test | agreed | passed: test_srs_proof_012_setting_work_aside_hides_nothing[drop-True] (+5) |
| SRS-PROOF-011 | Tests that already failed before a request shall not block closing it. | functional | INT-0d27cc | must | With one test that is red on the last commit closing works and the card names it, with a new red test it is refused | Test | agreed | passed: test_srs_proof_011_old_failures_do_not_block |

## Analysis

Columns follow Automotive SPICE 4.0 SWE.1: characteristics (type, criterion, method), structure and priority, source for bidirectional traceability, status for agreement. This is ASPICE-like, not a claim of conformity.
