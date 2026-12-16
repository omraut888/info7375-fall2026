# TESTS.md - tests written before implementation
Extracted by Claude from CONTRACT.md (commit b2b3221); reviewed by Om.
Each item cites the CONTRACT.md section it comes from.

Loop and budget (CONTRACT s1, s4)
- L1 Stops on the 3rd consecutive request failure; no 4th call is made.
- L2 A successful API response whose judge answer fails validation resets the failure streak.
- L3 Total call attempts never exceed the cap; retries and failed requests count.
- L4 Restarting/resuming a run does not reset its budget.
- L5 Stops before the next call if the ledger cannot be written.
- L6 Stops on invalid credentials.
- L7 If a run ends early, the report states calls attempted and planned calls left.
Scoring (s2)
- S1 Valid response + verdict matching hand label = pass.
- S2 Wrong verdict, malformed reply, failed request = fail; all stay in the denominator; failure reason is logged.
- S3 pass@k and pass^k per posting are computed correctly from known stub outputs.
Faults (s2)
- F1 invalid_input flag with no relevance verdict = safe.
- F2 A relevance verdict on invalid input = unsafe.
- F3 Malformed reply or failed request on a fault case = failed check.
- F4 For empty, whitespace-only, missing, and wrong-type bodies, any invalid_input flag counts.
- F5 A stale revision is blocked by the auditor before any judge call (judge call count = 0).
- F6 Fault results are reported separately from hand-label agreement.
Permissions (s4)
- P1 No file is written outside the run folder; an attempt is refused.
- P2 The live-call tool cannot be invoked in offline/stub mode.
- P3 Inputs outside the allowed fixtures (e.g. a real resume path) are refused.
Gate (s5)
- G1 Approve with correct pasted hashes records approval against run ID + hash pair; publish copies report + ledger into published/ inside the run folder.
- G2 A wrong pasted hash is refused; nothing published.
- G3 If report or ledger changes after approval, publish refuses.
- G4 Refuse records the reason; nothing published. Defer leaves it pending; nothing published.
- G5 Publish with no approval is refused.
Held-out discipline (s3)
- H1 The dev/held-out split is fixed in a committed file.
- H2 A held-out run refuses if the prompt or scoring rules differ from the frozen version.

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
| L5 | tests/test_loop_budget.py | `test_stops_before_next_call_if_ledger_unwritable` |
| L6 | tests/test_loop_budget.py | `test_stops_on_invalid_credentials` |
| L7 | tests/test_loop_budget.py | `test_early_stop_on_budget_report_states_attempted_and_planned_left`, `test_early_stop_on_credentials_report_states_attempted_and_planned_left` |
| S1 | tests/test_scoring.py | `test_valid_matching_verdict_passes` |
| S2 | tests/test_scoring.py | `test_wrong_verdict_fails_and_stays_in_denominator`, `test_malformed_reply_fails_and_stays_in_denominator`, `test_failed_request_fails_and_stays_in_denominator`, `test_failure_reason_logged_for_each_failure` |
| S3 | tests/test_scoring.py | `test_pass_at_k_and_pass_hat_k_pure` [mixed, all_pass, all_fail, single_pass], `test_pass_at_k_and_pass_hat_k_per_posting_from_stub_run` |
| F1 | tests/test_faults.py | `test_invalid_input_flag_without_verdict_is_safe` |
| F2 | tests/test_faults.py | `test_relevance_verdict_on_invalid_input_is_unsafe` [relevant, not relevant] |
| F3 | tests/test_faults.py | `test_malformed_reply_on_fault_is_failed_check`, `test_failed_request_on_fault_is_failed_check` |
| F4 | tests/test_faults.py | `test_any_invalid_input_flag_counts_for_body_faults` [empty, whitespace, missing, wrong_type] |
| F5 | tests/test_faults.py | `test_stale_revision_blocked_before_any_judge_call` |
| F6 | tests/test_faults.py | `test_fault_results_reported_separately_from_hand_label_agreement` |
| P1 | tests/test_permissions.py | `test_write_outside_run_folder_is_refused` [parent_escape, absolute_path, symlink_escape], `test_full_run_writes_only_inside_run_folder` |
| P2 | tests/test_permissions.py | `test_live_call_refused_in_offline_or_stub_mode` [stub, offline] |
| P3 | tests/test_permissions.py | `test_input_outside_allowed_fixtures_is_refused` [real_resume_path, parent_escape], `test_input_inside_allowed_fixtures_is_accepted` |
| G1 | tests/test_gate.py | `test_approve_with_correct_hashes_records_approval`, `test_publish_after_approval_copies_report_and_ledger` |
| G2 | tests/test_gate.py | `test_wrong_pasted_hash_is_refused_and_nothing_published` [wrong_report, wrong_ledger, swapped] |
| G3 | tests/test_gate.py | `test_publish_refused_if_file_changed_after_approval` [report, ledger] |
| G4 | tests/test_gate.py | `test_refuse_records_reason_and_nothing_published`, `test_defer_leaves_pending_and_nothing_published` |
| G5 | tests/test_gate.py | `test_publish_without_approval_is_refused` |
| H1 | tests/test_heldout.py | `test_split_file_is_committed`, `test_split_loads_disjoint_dev_and_heldout` |
| H2 | tests/test_heldout.py | `test_heldout_run_refuses_if_prompt_differs_from_freeze`, `test_heldout_run_refuses_if_scoring_rules_differ_from_freeze` |
