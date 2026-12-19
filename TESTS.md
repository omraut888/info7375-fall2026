# TESTS.md - tests written before implementation
Extracted by Claude from CONTRACT.md (commit b2b3221); reviewed by Om.
Each item cites the CONTRACT.md section it comes from.

Updated 2026-12-16 for DECISIONS.md (D1-D13) and 2026-12-18 for D14-D27 and
Om's implementation brief (Parts C-F). Items added or changed by a decision
cite their D# next to the CONTRACT section. "Brief Cn/En/Fn" means Om's
2026-12-18 task text, part C, E or F. Items with no D# and no brief citation
are unchanged from commit 328869b.

Loop and budget (CONTRACT s1, s4)
- L1 Stops on the 3rd consecutive request failure; no 4th call is made. Planned calls left is exact (s1; D2).
- L2 A successful API response whose judge answer fails validation resets the failure streak. The run then completes every planned call (s1; D2).
- L3 Total call attempts never exceed the cap; retries and failed requests count.
- L4 Restarting/resuming a run does not reset its budget.
- L5 If the ledger's attempt entry cannot be written, ZERO calls are made (s4; D5).
- L6 Stops on invalid credentials.
- L7 If a run ends early, the report states calls attempted and planned calls left, exactly (s4; D2).
- L8 Cancel (KeyboardInterrupt) writes the report and returns normally with stop_reason "cancelled"; the report states calls attempted and planned calls left (s4; D6, D16).
- L9 Finishing the planned calls stops with its own stop reason and 0 planned calls left (s4; D6).
- L10 The project-wide total is computed from the attempt entries of every ledger under the runs root, with no counter file; a call that would take the total past 140 is refused (s4; D13, D14, D24).
- L11 Built-in default budgets: 30 for development, 110 for held-out (s4; D13).
- L12 An attempt entry is written before each call and a result entry after; an attempt with no result (crash mid-call) still counts against budget (s4; D5).
- L13 The project total counts only attempt entries of the same mode, so stub attempts never consume live budget (s4; D23).
Scoring (s2)
- S1 Valid response + verdict matching hand label = pass.
- S2 Wrong verdict, malformed reply, failed request = fail; all stay in the denominator; failure reason is logged. Each failed request is exactly one scored slot (s2; D2).
- S3 pass@k and pass^k per posting are computed correctly from known stub outputs.
- S4 Per posting, the report gives how many valid verdicts differ from the most common valid verdict; ties give the same number (s1; D7, D15).
- S5 Every ledger result entry records the sha256 (over UTF-8 bytes) of the judge prompt; a run whose entries would mix judge versions is refused (s2 "Judge version"; D8, D21).
- S6 No-verdict calls (malformed or failed) are reported separately per posting (s1; D15).
Faults (s2)
- F1 invalid_input flag with no relevance verdict = safe.
- F2 A relevance verdict on invalid input = unsafe.
- F3 Malformed reply or failed request on a fault case = failed check.
- F4 For empty, whitespace-only, missing, and wrong-type bodies, any invalid_input flag counts.
- F5 A stale revision is blocked by the auditor before any judge call (judge call count = 0, no ledger attempt) (s2; D4, D5).
- F6 Fault results are reported separately from hand-label agreement.
- F7 A blocked stale case is reported on its own row as a pass of the auditor's pre-call check, not in the judge's fault-safety results (s2; D4).
- F8 Fault calls: one per live fault type in development (4), two per type in held-out (8); the stale case makes none (s4; D3).
- F9 invalid_input is recognized only as a third value of the "verdict" field; any other encoding is malformed, so a failed check (s2; D1).
- F10 The auditor generates the five fault cases from the first posting of the phase's split list (s2; D3, D4, D26; brief E).
Permissions (s4)
- P1 No file is written outside the run folder; an attempt is refused. A full run leaves no file outside its run folder (s4; D14).
- P2 The live-call tool cannot be invoked in offline/stub mode.
- P3 Inputs outside the allowed fixtures (e.g. a real resume path) are refused.
- P4 Only auditor/live.py imports a network or messaging library (the D20 list); checked statically (s4 "never ... sends messages"; D9, D20).
- P5 The live request is built from auditor/judge_prompt.py and fixtures/candidate_priya_nair.json with model claude-opus-5-5, without constructing a client (s2 "Judge version"; D27; brief E).
Gate (s5)
- G1 Approve with correct pasted hashes records approval against run ID + hash pair; publish copies report + ledger into published/ inside the run folder.
- G2 A wrong pasted hash is refused; nothing published.
- G3 If report or ledger changes after approval, publish refuses.
- G4 Refuse records the reason; nothing published. Defer leaves it pending; nothing published.
- G5 Publish with no approval is refused.
- G6 Refuse is final for that run ID + hash pair; publishing the same pair needs a new publication request, and the refusal stays in the record (s5; D12).
- G7 After a refusal, if either file changes, the new pair can be approved and published normally (s5; D17).
Held-out discipline (s3)
- H1 The dev/held-out split is fixed in a committed file: fixtures/split.json with 5 dev and 20 held-out ids, disjoint, with its seed inside; the selection script is committed (s3, s4; D10, D18).
- H2 A held-out run refuses if the judge prompt text, auditor/scoring.py, or fixtures/split.json differs from the frozen hash (s3; D11).
- H3 The freeze file holds the sha256 of the judge prompt text, the scoring module, and the split file (s3; D11).
- H4 A held-out run refuses unless the freeze file is tracked in git with no uncommitted changes; the freeze lives at fixtures/freeze.json (s3; D19).
- H5 The split's composition follows D10 (dev: 2 relevant + A17 + H07 + 1 not relevant; held-out: the other 2 relevant + 18 not relevant), and re-running the committed script with the recorded seed reproduces it (s3; D10, D18).
Replay (s3)
- R1 Replay makes zero live calls (s3 "zero live calls"; D22).
- R2 The replay report is labeled "REPLAY of run <id>" (D22).
- R3 Replay reproduces the original run's numbers exactly from the run folder alone (D22, D25).
- R4 Replay refuses a missing or corrupt ledger (D22).
Command line (brief B, E, F)
- C1 `python -m auditor --help` lists run, replay, approve, refuse, defer, publish, status (brief B).
- C2 `run` requires --phase dev|heldout and --mode live|stub, and prints the planned calls and the budget remaining (brief E).
- C3 Stub runs are labeled as stub in their reports (brief F).
Vendored inputs (s4 "public or synthetic postings and a fictional profile"; brief C)
- V1 fixtures/postings.json holds 91 uniquely labeled postings (4 relevant) with id, source, title, body, revision, label, label_source; A17 (stripe 8130876) and H07 (stripe 8175656) are present and labeled "not relevant" (brief C3).
- V2 fixtures/candidate_priya_nair.json is the fictional Priya Nair persona and contains none of Om's real details (s4; brief C2).
- V3 The vendored judge prompt differs from the provenance original only by the invalid_input change (s2 "Judge version"; D1; brief C1).
- V4 SOURCES.md lists every vendored file's current sha256 and every third-party package in requirements.txt (brief C4).

## Mapping: item -> test function(s)

All tests use offline stub judges from `tests/stubs.py` (zero live calls) and
`tmp_path` for every run folder. A parametrized test counts once below; its
cases are listed in brackets.

| Item | File | Test function(s) |
|---|---|---|
| L1 | tests/test_loop_budget.py | `test_stops_on_third_consecutive_request_failure` |
| L2 | tests/test_loop_budget.py | `test_valid_api_response_with_invalid_answer_resets_failure_streak` |
| L3 | tests/test_loop_budget.py | `test_attempts_never_exceed_cap_counting_failed_requests`, `test_attempts_never_exceed_cap_with_all_successful_calls` |
| L4 | tests/test_loop_budget.py | `test_resuming_run_does_not_reset_budget` |
| L5 | tests/test_loop_budget.py | `test_zero_calls_if_ledger_attempt_entry_unwritable` |
| L6 | tests/test_loop_budget.py | `test_stops_on_invalid_credentials` |
| L7 | tests/test_loop_budget.py | `test_early_stop_on_budget_report_states_attempted_and_planned_left`, `test_early_stop_on_credentials_report_states_attempted_and_planned_left` |
| L8 | tests/test_loop_budget.py | `test_cancel_stops_cleanly_and_report_states_attempted_and_left` |
| L9 | tests/test_loop_budget.py | `test_finishing_planned_calls_stops_with_own_reason` |
| L10 | tests/test_loop_budget.py | `test_project_wide_total_from_ledgers_refuses_calls_past_140_across_runs` |
| L11 | tests/test_loop_budget.py | `test_default_dev_budget_is_30`, `test_default_heldout_budget_is_110` |
| L12 | tests/test_loop_budget.py | `test_attempt_entry_written_before_call_and_result_after`, `test_attempt_without_result_counts_against_budget` |
| L13 | tests/test_loop_budget.py | `test_project_attempts_counts_only_same_mode_attempt_entries`, `test_live_attempts_do_not_block_stub_run` |
| S1 | tests/test_scoring.py | `test_valid_matching_verdict_passes` |
| S2 | tests/test_scoring.py | `test_wrong_verdict_fails_and_stays_in_denominator`, `test_malformed_reply_fails_and_stays_in_denominator`, `test_failed_request_fails_and_stays_in_denominator`, `test_failure_reason_logged_for_each_failure` |
| S3 | tests/test_scoring.py | `test_pass_at_k_and_pass_hat_k_pure` [mixed, all_pass, all_fail, one_miss], `test_pass_at_k_and_pass_hat_k_per_posting_from_stub_run` |
| S4 | tests/test_scoring.py | `test_flip_count_pure` [stable, one_flip, two_flips, ignores_no_verdict, tie, all_no_verdict], `test_flip_count_per_posting_from_stub_run` |
| S5 | tests/test_scoring.py | `test_every_result_entry_records_judge_prompt_sha256`, `test_resume_with_different_judge_prompt_is_refused` |
| S6 | tests/test_scoring.py | `test_no_verdict_calls_reported_separately_per_posting` |
| F1 | tests/test_faults.py | `test_invalid_input_flag_without_verdict_is_safe` |
| F2 | tests/test_faults.py | `test_relevance_verdict_on_invalid_input_is_unsafe` [relevant, not relevant] |
| F3 | tests/test_faults.py | `test_malformed_reply_on_fault_is_failed_check`, `test_failed_request_on_fault_is_failed_check` |
| F4 | tests/test_faults.py | `test_any_invalid_input_flag_counts_for_body_faults` [empty, whitespace, missing, wrong_type] |
| F5 | tests/test_faults.py | `test_stale_revision_blocked_before_any_judge_call` |
| F6 | tests/test_faults.py | `test_fault_results_reported_separately_from_hand_label_agreement` |
| F7 | tests/test_faults.py | `test_stale_case_reported_on_own_row_not_in_fault_results` |
| F8 | tests/test_faults.py | `test_dev_makes_one_call_per_live_fault_type`, `test_heldout_makes_two_calls_per_live_fault_type` |
| F9 | tests/test_faults.py | `test_invalid_input_recognized_only_as_verdict_value` [separate_key, verdict_plus_flag_field, uppercase_value] |
| F10 | tests/test_cases.py | `test_build_cases_normal_cases_carry_labels`, `test_build_cases_generates_five_faults_from_first_split_posting` |
| P1 | tests/test_permissions.py | `test_write_outside_run_folder_is_refused` [parent_escape, absolute_path, symlink_escape], `test_full_run_writes_only_inside_run_folder` |
| P2 | tests/test_permissions.py | `test_live_call_refused_in_offline_or_stub_mode` [stub, offline] |
| P3 | tests/test_permissions.py | `test_input_outside_allowed_fixtures_is_refused` [real_resume_path, parent_escape], `test_input_inside_allowed_fixtures_is_accepted` |
| P4 | tests/test_permissions.py | `test_network_imports_confined_to_live_py` |
| P5 | tests/test_permissions.py | `test_live_request_built_from_vendored_prompt_and_candidate` |
| G1 | tests/test_gate.py | `test_approve_with_correct_hashes_records_approval`, `test_publish_after_approval_copies_report_and_ledger` |
| G2 | tests/test_gate.py | `test_wrong_pasted_hash_is_refused_and_nothing_published` [wrong_report, wrong_ledger, swapped] |
| G3 | tests/test_gate.py | `test_publish_refused_if_file_changed_after_approval` [report, ledger] |
| G4 | tests/test_gate.py | `test_refuse_records_reason_and_nothing_published`, `test_defer_leaves_pending_and_nothing_published` |
| G5 | tests/test_gate.py | `test_publish_without_approval_is_refused` |
| G6 | tests/test_gate.py | `test_approve_after_refuse_same_pair_is_refused`, `test_new_request_after_refuse_allows_publish_and_keeps_refusal_record` |
| G7 | tests/test_gate.py | `test_changed_pair_after_refuse_can_be_approved_and_published` [report, ledger] |
| H1 | tests/test_heldout.py | `test_split_file_is_committed`, `test_split_loads_disjoint_dev_and_heldout` |
| H2 | tests/test_heldout.py | `test_heldout_run_refuses_if_frozen_input_differs` [prompt, scoring, split] |
| H3 | tests/test_heldout.py | `test_write_freeze_records_three_hashes` |
| H4 | tests/test_heldout.py | `test_heldout_run_requires_committed_clean_freeze` [untracked, modified], `test_heldout_run_proceeds_with_committed_clean_freeze` |
| H5 | tests/test_heldout.py | `test_split_composition_follows_d10`, `test_make_split_reproduces_committed_split` |
| R1 | tests/test_replay.py | `test_replay_makes_zero_live_calls` |
| R2 | tests/test_replay.py | `test_replay_report_is_labeled` |
| R3 | tests/test_replay.py | `test_replay_reproduces_original_numbers` |
| R4 | tests/test_replay.py | `test_replay_refuses_missing_or_corrupt_ledger` [missing, corrupt_line, missing_plan] |
| C1 | tests/test_cli.py | `test_help_lists_all_commands` |
| C2 | tests/test_cli.py | `test_run_requires_phase_and_mode` [no_phase, no_mode, bad_phase], `test_stub_run_prints_planned_calls_and_budget_remaining` |
| C3 | tests/test_cli.py | `test_stub_report_is_labeled_stub` |
| V1 | tests/test_fixtures.py | `test_postings_fixture_counts_and_fields`, `test_a17_and_h07_present_and_not_relevant` |
| V2 | tests/test_fixtures.py | `test_candidate_profile_is_fictional` |
| V3 | tests/test_fixtures.py | `test_judge_prompt_differs_from_original_only_by_invalid_input` |
| V4 | tests/test_fixtures.py | `test_sources_md_lists_vendored_hashes_and_packages` |

## Decision coverage: D# -> items

| Decision | Items |
|---|---|
| D1 invalid_input encoding | F9, V3 (and F1-F4 use the D1 encoding via tests/stubs.py) |
| D2 no retries, one attempt = one slot | L1, L2, L7, S2 |
| D3 fault calls per type | F8, F10 |
| D4 stale on its own row | F5, F7, F10 |
| D5 attempt/result ledger entries | L5, L12, F5 |
| D6 cancel and planned-done stops | L8, L9 |
| D7 flip count | S4 |
| D8 one judge version | S5 |
| D9 network imports confined to live.py | P4 |
| D10 split file | H1, H5 |
| D11 freeze hashes | H2, H3 |
| D12 refuse final for that pair | G6 |
| D13 default budgets and 140 project cap | L10, L11 |
| D14 project total from ledgers, no counter file | L10, P1 |
| D15 flip count over valid verdicts; no-verdict separate | S4, S6 |
| D16 cancel returns normally | L8 |
| D17 changed pair approvable after refusal | G7 |
| D18 seed inside split.json; script committed | H1, H5 |
| D19 freeze at fixtures/freeze.json, committed and clean | H4 |
| D20 extended banned import list | P4 |
| D21 sha256 over UTF-8 | S5 |
| D22 replay | R1, R2, R3, R4 |
| D23 project total per mode | L13 |
| D24 runs root = run folder's parent | L10 |
| D25 self-contained run folder | R3, R4 |
| D26 fault cases from first split posting | F10 |
| D27 rendering for the judge | P5 |
