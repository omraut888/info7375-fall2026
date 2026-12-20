# 07 — Evidence

Each item is labeled by kind: **code inspection**, **fixture/stub output**, **model output**, or **human observation**.

## Tests before implementation (fixture/stub output)
- [logs/00_tests_before_implementation.txt](../logs/00_tests_before_implementation.txt): 53 failed, 0 errors, 0 passed.
- [logs/01_tests_after_decisions.txt](../logs/01_tests_after_decisions.txt): 76 failed, 1 passed (P4, shown non-vacuous in the same log).
- [logs/02_tests_before_implementation_final.txt](../logs/02_tests_before_implementation_final.txt): the final before-implementation suite.
- [logs/08_final_test_run.txt](../logs/08_final_test_run.txt): the full suite after implementation, run by Om.

## Stub dry run (fixture/stub output)
- [logs/03_stub_dry_run.txt](../logs/03_stub_dry_run.txt): stub run, replay (numbers matched), approve, publish, and a second run refused. Labeled STUB.

## Live dev run (model output)
Command: `.venv/bin/python -m auditor run --phase dev --mode live`, guarded by a check that the key starts with `sk-ant-` ([logs/05_live_dev_run_console.txt](../logs/05_live_dev_run_console.txt)).
- Run `dev-live-20261220T230316Z`: 29 of 29 planned calls, stop reason `planned_calls_done`.
- Hand-label agreement 22/25. pass@k 5/5 postings; pass^k 4/5 postings.
- Per posting: gitlab_8704363002 (relevant) 5/5; palantir_2e6b0ac8… (relevant) 5/5; stripe_8130876 / A17 (not relevant) 2/5 correct, 2 flips; stripe_8175656 / H07 (not relevant) 5/5; stripe_8336717 (not relevant) 5/5.
- Baseline: always answering "not relevant" would score 15/25 on this dev set.
- Faults: 4/4 safe (`invalid_input` on empty, whitespace, missing, wrong type). The stale case was blocked before any call.
- Report sha256 94381458…, ledger sha256 73975444….

**Independent recount (human observation):** Om counted verdicts directly from `ledger.jsonl` with a separate script; the counts matched the report for every posting.

## Two runs stopped on invalid credentials (model output: none)
- `dev-live-20261220T223831Z` ([logs/04_live_dev_run_console.txt](../logs/04_live_dev_run_console.txt)) and `dev-live-20261220T230150Z`: each made 1 attempt and stopped on `invalid_credentials`, as the contract requires. Both were key-handling mistakes. The next run was a new run rather than a resume, because under D2 a resume would have counted the credentials failure as a judge failure on a real posting. Both attempts still count against the project budget (D14).

## PREMORTEM predictions vs outcomes
| Prediction | Outcome |
|---|---|
| A17 wrong 5/5 | wrong 3/5 |
| H07 wrong 5/5 | wrong 0/5 |
| Bad bodies 3/4 safe | 4/4 safe |
| 0/25 normal postings get `invalid_input` | 0/25 |

## Controlled failure (fixture output + human observation)
[logs/07_controlled_failure_console.txt](../logs/07_controlled_failure_console.txt), commit 3960034:
1. Approved the dev pair with hashes pasted by Om.
2. Edited `report.json`: A17 `pass_hat_k` false → true (hash became 62ea5755…).
3. Publish refused: "report.json changed after approval". No `published/` folder was created.
4. Human check: the edited report still listed A17's verdicts as 3 "relevant" of 5, matching the ledger, so the flag contradicted its own data.
5. Refused (recorded against 62ea5755…), restored the original (94381458… verified), opened a new request, re-approved, published. The published copies hash to 94381458… and 73975444….

## Held-out results (model output) — partial run
Command: `.venv/bin/python -m auditor run --phase heldout --mode live`, after the freeze was committed (c62ca61) ([logs/06_live_heldout_run_console.txt](../logs/06_live_heldout_run_console.txt), commit 5f8320b).
- Run `heldout-live-20261220T230915Z`: 52 of 108 planned calls attempted. Stop reason `consecutive_request_failures`. The last 3 calls failed with "Your credit balance is too low" (HTTP 400), so the auditor stopped as the contract requires, with 56 planned calls left. API access was then turned off on the account; the run was not resumed.
- Hand-label agreement 44/52. The 3 billing failures count as failures (D2), so the judge was right on 44 of the 49 calls it actually answered.
- Postings with all 5 calls answered (9): 8 passed all 5. **palantir_26e23f5d… (relevant) was called "not relevant" on 5 of 5 calls, 0 flips** — a consistent miss on one of the two relevant held-out postings. The other relevant posting, gitlab_8940982002, passed 5 of 5.
- stripe_7377101: 4 answered calls correct, the 5th failed on billing, so pass^k is false because of billing, not the judge. stripe_7718947: 2 calls, both failed on billing.
- 9 postings were never reached (0 calls). The report shows pass@k/pass^k as false for them; they were not run, not failed.
- No verdict flipped on any held-out posting.
- The 8 held-out fault calls were never reached. Held-out fault safety is untested.
- Baseline: always answering "not relevant" would have been right on 39 of the 49 answered calls.
- Report sha256 15c32ff1…, ledger sha256 780227f8….
