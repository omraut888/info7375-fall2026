# 07 — Evidence

## The claim-to-evidence graph

[CLAIMS.md](../CLAIMS.md "quote: Every claim below links to the record that supports it; the checker re-reads each record.")
is generated from `claims.json` by `tools/check_claims.py`, which re-reads
every record each claim cites and marks it SUPPORTED, UNSUPPORTED or ORPHAN.

**An orphan, removed.** The first draft claimed "Every shortlisted job is
live." The checker marked it ORPHAN
([logs/14a](../logs/14a_claims_check_draft_with_orphan.txt "quote: ORPHAN      C3   Every shortlisted job is live.")),
and it was removed in its own commit (`5eab32a`) and replaced by what the
records support
([CLAIMS.md C3b](../CLAIMS.md "quote: no record says whether they are live now, and a rehearsal dry-run of the gate (claude-code's approval, not Om's) deferred for that reason.")).
Three further claims passed while resting on pointers that did not prove
them; they were tightened
([FRICTIONAL.md entry 11](../FRICTIONAL.md "quote: \"the pointer resolves\" is not \"the record says it\".")).

## Key results and their records

| Claim | Record |
|---|---|
| Skip rate 34/42 = 81.0% (target ≥ 50%) — **not evidence of judgment: skip-everything scores 32/32 on real items vs the screen's 30/32** ([logs/07b](../logs/07b_eval_run_with_baseline.txt "quote: BASELINE skip-everything (audit note R3): real 32/32 vs screen 30/32")) | [logs/07](../logs/07_eval_run.txt "quote: EVAL: 42 items; screen skipped 34 = 81.0% (target >= 50%)") |
| Real items only: 30/32 skipped | [CLAIMS.md C2](../CLAIMS.md "quote: On the 32 real evaluation postings alone, the screen skipped 30.") |
| Hard subset agreement 25/27 | [logs/07](../logs/07_eval_run.txt "quote: HARD subset (deciding label from an independent reader): n=27, outcome agrees 25/27") |
| Wrong gates caught 7/6/5, 0 errors | [logs/05b](../logs/05b_gate_tests_vs_wrong_gates_rerun.txt "quote: js5.wrong_gate_w3_proposal_file        ran 32, failures  5, errors 0  -> CAUGHT by 5 of 32 tests") |
| The edited posting refused by digest | [CLAIMS.md C5](../CLAIMS.md "quote: the real gate refused with a digest mismatch naming exactly that posting, and delivered nothing.") |
| Authorization rule vs JS4's Claude labels 10/14 | [APPROVAL.md section 9](../APPROVAL.md "quote: 10 of 14 agree on category.") |
| Wrong gates still caught on the fixed gate (33 tests) | [logs/05c](../logs/05c_gate_tests_vs_wrong_gates_after_review.txt "quote: js5.wrong_gate_w3_proposal_file        ran 33, failures  5, errors 0  -> CAUGHT by 5 of 33 tests") |
| Full suite at the end: 97 tests OK | [logs/15](../logs/15_full_suite_final.txt "quote: Ran 97 tests") |
| Siblings JS1–JS4 unchanged: end lines identical to `logs/00`'s start lines (each sibling's git HEAD, file count and content hash) | [logs/16](../logs/16_sibling_fingerprint_end.txt "quote: js4-plan-evidence-memory c603950e96d0fa79bfc7db3171aae1f1a89c0fa7 278 c8fffbabcd894376dd02547ce2870d8326327de9c02e2437e80a180a21b8600e") |

## What the evidence does not show

- that the screen can keep a **real** good posting: the real pool had none
  ([APPROVAL.md section 9](../APPROVAL.md "quote: no real posting in the pool was a good fit")).
- anything about **today's** boards.
- that the approver was Om: no live approval exists.
