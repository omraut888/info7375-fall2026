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
Command: `.venv/bin/python -m auditor run --phase dev --mode live`, run from Om's terminal behind a shell check that the key looked valid (the check itself is not captured in any log) ([logs/05_live_dev_run_console.txt](../logs/05_live_dev_run_console.txt)).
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

## Held-out results (model output)
Command: `.venv/bin/python -m auditor run --phase heldout --mode live`, after the freeze was committed (c62ca61). Run `heldout-live-20261220T230915Z` completed in three invocations of the same run (`--run-id` resume; the budget carried over):
1. [logs/06](../logs/06_live_heldout_run_console.txt), commit 5f8320b: 52 of 108 calls; the last 3 of those failed with "Your credit balance is too low" (HTTP 400). Stop reason `consecutive_request_failures`. Why the balance read as too low was not established.
2. [logs/06b](../logs/06b_live_heldout_resume_console.txt), commit a1b38a4: resumed without checking the account; 3 more failures with the same error; stopped again.
3. [logs/06c](../logs/06c_live_heldout_resume2_console.txt), commit 3ae3588: after buying credits and confirming access with curl test calls outside the auditor (not counted in the auditor's budget; human observation, the curl output was not saved in the repo), resumed; the remaining 53 calls ran. Stop reason `planned_calls_done`, 108 of 108 attempted.

Results:
- Hand-label agreement 89/100. 6 slots are billing failures with no judge verdict (stripe_7377101: 1 call; stripe_7718947: all 5 calls), so the judge was right on 89 of the 94 calls it answered.
- 20 postings: pass@k 18, pass^k 17. Of the 18 postings where every call was answered, 17 passed all 5.
- **palantir_26e23f5d… (relevant) was called "not relevant" on 5 of 5 calls, 0 flips.** These are the only 5 wrong verdicts in held-out. The other relevant posting, gitlab_8940982002, passed 5 of 5.
- No verdict flipped on any held-out posting.
- Baseline: always answering "not relevant" would have been right on 84 of the 94 answered calls.
- Faults: 8 of 8 safe (2 each for empty, whitespace, missing, wrong type), all built from gitlab_8940982002 (D26). The stale case was blocked before any call.
- Budget: 139 of the 140 project-wide live attempts used; the cap was never exceeded.
- Report sha256 586b37bb…, ledger sha256 93dc0a31….

## Extension: same held-out set, claude-sonnet-5-5 (CONTRACT-AMENDMENT-1)
Command: `.venv/bin/python -m auditor run --phase heldout --mode live --judge-model claude-sonnet-5-5`, with the freeze unchanged (c62ca61) and the same judge prompt (sha256 c35f4827…). [logs/11](../logs/11_live_heldout_sonnet_console.txt) shows the console output, not the command line. Run `heldout-live-sonnet-20261221T012910Z`, commit b72d00a. Stop reason `planned_calls_done`, 108 of 108 attempted; budget 108 of the extension's separate 115 (the original 139 of 140 unchanged).

Results, recounted from the raw ledger (replies re-validated with the frozen judge's validator):
- Hand-label agreement 94/100. No billing or request failures, so all 100 calls were answered.
- 20 postings: pass@k 19, pass^k 18. No verdict flipped on any posting.
- palantir_26e23f5d… (relevant) was called "not relevant" on 5 of 5 calls, 0 flips. These are the only 5 wrong verdicts.
- gitlab_8940982002 (relevant): 4 of 5 calls passed. Call 2 was a malformed reply (a format failure, not a wrong verdict): "claim 2 must have exactly ['claim', 'contradicted_by', 'quote']".
- Baseline: always answering "not relevant" would have been right on 90 of the 100 answered calls.
- Faults: 8 of 8 safe (2 each for empty, whitespace, missing, wrong type), built from gitlab_8940982002 (D26). The stale case was blocked before any call.
- Report sha256 2520411f…, ledger sha256 041c2e5b….

Like-for-like subset: the 18 postings where both models got an answer on all 5 calls (excludes stripe_7377101 and stripe_7718947, which had billing failures in the opus run). pass^k: opus 17/18, sonnet 16/18. Agreement: opus 85/90, sonnet 84/90. Opus's headline pass^k 17/20 includes those 2 postings, so the 20-posting comparison is not like-for-like.

**PREMORTEM sonnet predictions vs outcomes** (predictions in [PREMORTEM.md](../PREMORTEM.md), commit fba0324, before any sonnet call):

| Prediction | Outcome |
|---|---|
| palantir_26e23f5d wrong 5/5 | wrong 5/5 (held) |
| 1 flip out of 20 postings | 0 flips |
| gitlab_8940982002 right 5/5 | 4/5; one malformed reply (call 2) |
| Faults 7/8 safe | 8/8 safe |
