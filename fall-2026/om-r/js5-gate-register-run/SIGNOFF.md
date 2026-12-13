## Checked

- Tests: pytest and unittest both initially failed the directory inventory
  test, expecting .pytest_cache/ in REGISTER.md. Fixed by adding
  .pytest_cache to the excluded directory set in tests/test_register.py
  (commit b966f16). Verified clean (97/97) in the working repo and
  independently in a fresh clone of that commit.
- Eval numbers: 34/42 skipped (81%), 38/42 agreement. On real rows JS5 got
  30/32, skip-all got 32/32. Both shortlist picks were marked not relevant
  for Priya.
- Trigger / controlled failure: in the original rehearsal, the real gate
  refused the edited copy on a digest mismatch; all three wrong gates
  delivered in rehearsal. In my fresh-clone rerun, the proposal had expired,
  so all gates refused on expiry. The real gate still flagged the changed
  digest and named gitlab:8738179002. Nothing was delivered in the rerun.
- Fingerprint comparison: diff exit 1; the only difference was the extra
  start-of-build comment line; the fingerprint entries matched.
- Prediction ancestry and content: 72ec9d0 came before cf8d9db, ancestry
  confirmed; the diff of the text before Outcome returned 0.
- Cold-review fixes: the suite's only failure was the directory inventory
  test, so the clock-override, approval-order, and constructed-pointer-flag
  fixes are accounted for among the passes; the constructed-pointer-flag
  test name appeared directly in my output.

## Not checked

- The gate's source selection, line by line.
- The full approval ledger.
- Every direct library caller bypassing the CLI.
- A fresh-clone trigger run reproducing the original wrong-gate
  EXECUTE/delivery outcome (blocked by proposal expiry) or a run without
  the sibling repos present.

## Not claiming

- That the 81% skip rate shows JS5 finds good jobs.
- That the fresh-clone rerun reproduced the original deliveries or proved
  standalone operation.
- That the two fingerprint files are byte-identical (the entries match;
  one comment line differs).

## Decisions

- Real proposal: reject. Both picks were already marked not relevant for
  Priya; I wouldn't approve them even if the proposal hadn't expired.
- Live re-check: not run. Fresh data would tell me if the jobs are still
  open, not whether they're a better fit. I'd only run it to build and
  review a new shortlist.
- Ranking bug: documented, not fixed, for this submission. The ranking
  rewards keyword stuffing; I'm flagging it rather than fixing it blind.
- Build choices: offline build, local-only Git, and claude-code as
  rehearsal-only approver are all confirmed.

## Signed

Om Raut
