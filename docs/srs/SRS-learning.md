# Learning

How the engine gets better without drifting.

| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| SRS-LEARN-001 | Closing shall compare the predicted files and first proof with what happened and give a surprise from 0 to 1. | functional | INT-5f9d | must | A request that went as predicted scores below 0.2, one with only unpredicted files above 0.4 | Test | agreed | passed: test_srs_learn_001_surprise (+1) |
| SRS-LEARN-002 | A rule shall be active at once only with a quote found in the user's saved messages. | security | INT-5f9d | must | A made-up quote is refused, a real one gives an active lesson | Test | agreed | passed: test_srs_learn_002_only_real_quotes_make_rules |
| SRS-LEARN-003 | A guessed lesson shall become active when a second request confirms it. | functional | INT-5f9d | must | It is silent after the first sighting and active after one from another request | Test | agreed | passed: test_srs_learn_003_a_guess_needs_a_second_sighting |
| SRS-LEARN-004 | Lessons that look like an existing one shall be shown before a new one is added. | functional | INT-5f9d | should | A near duplicate is refused and the existing ID is named | Test | agreed | passed: test_srs_learn_004_near_duplicates_are_shown |
| SRS-LEARN-005 | A correction shall be turned into a reflex only when its pattern catches the bad example and the project is clean. | functional | INT-5f9d | must | A pattern that misses the example is refused, one that the project breaks lists the files | Test | agreed | passed: test_srs_learn_005_reflex_must_catch_its_mistake |
| SRS-LEARN-006 | A broken reflex shall be reported at the end of the turn and make the proof fail. | functional | INT-5f9d | must | Both outputs name the file, the line and the message | Test | agreed | passed: test_srs_learn_006_reflex_speaks_up |
| SRS-LEARN-007 | Sleep shall weaken guesses, drop expired ones and never drop or weaken what the user stated. | functional | INT-5f9d | must | After sleep an inferred lesson is weaker and a told one is unchanged | Test | agreed | passed: test_srs_learn_007_sleep_spares_what_was_said |
| SRS-LEARN-008 | Active lessons shall take at most 2,400 characters of a session start. | performance | INT-5f9d | must | With 30 long lessons the injected text stays inside the limit and keeps the strongest | Test | agreed | passed: test_srs_learn_008_lessons_fit_their_space |
| SRS-LEARN-009 | Each change the engine makes to what it knows shall be undone with one command. | functional | INT-5f9d | must | Learn, harden and sleep are each reverted exactly by undo | Test | agreed | passed: test_srs_learn_009_everything_can_be_undone |
| SRS-LEARN-010 | The temperature shall start at 0.5, fall with expected results and rise with surprising ones. | functional | INT-5f9d | must | Four requests at surprise 0 give at most 0.25, four at 1 give at least 0.75 | Test | superseded by SRS-LEARN-011 | |
| SRS-LEARN-011 | The engine shall tell the agent to ask about a kind of assumption when at least 3 were judged and 30 % of them overturned. | functional | INT-07c5a2 | must | After 3 requests with a naming assumption of which 2 were overturned, the session start says to ask about naming | Test | agreed | passed: test_srs_learn_011_it_learns_what_to_ask (+1) |
| SRS-LEARN-012 | An assumption shall count as judged only when the user has said something after the request was closed. | functional | INT-07c5a2 | must | A closed request nobody answered leaves the counts at zero; after the next message it counts | Test | agreed | passed: test_srs_learn_012_silence_is_not_agreement |
| SRS-LEARN-013 | Closing shall record for each check that stopped the request whether the code changed after it, a note was added or it was excused. | functional | INT-07c5a2 | must | The history of a request stopped by a missing look and by an unproven test holds noted and changed | Test | agreed | passed: test_srs_learn_013_what_the_checks_did |
| SRS-LEARN-014 | A guess that is not confirmed shall fall silent. | functional | INT-07c5a2 | must | An active guess is no longer in the session start after 5 sleeps without use | Test | agreed | passed: test_srs_learn_014_a_guess_falls_silent |
| SRS-LEARN-015 | A rule the user stated shall be kept for all projects on request. | functional | INT-07c5a2 | must | A rule learned with `--everywhere` in one project is in the session start of another and is reverted by undo | Test | agreed | passed: test_srs_learn_015_style_goes_everywhere |

## Analysis

Surprise replaces the agent's own opinion of its work. The numbers are chosen, not measured; `history/` holds what is needed to tune them.

The temperature (010) was one number for everything and only changed a sentence. Counting corrections per kind of assumption (011) says what to ask. It is consistent with 002: a correction still needs the user's own words.
