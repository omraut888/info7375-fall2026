# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

**Om Raut** · INFO 7375, Fall 2026 · Job-Search Agent 5 · due 2026-12-13 ·
folder `js5-gate-register-run/`

Built in one overnight session by Claude Code (the commits span about 30
minutes of clock time, 2026-12-07 23:19–23:49 UTC, plus the review fixes
after; commit order shows staging order, not writing order — audit note
R6). Built under Om's constraints
(plan and self-review before code, test-first, no API calls, no push,
siblings read-only, stop after a repeated failure). **Om has not reviewed it
yet. The decision and the sign-off are his** (`SIGNOFF-DRAFT.md`).

The candidate is Priya Nair, the fictional persona in JS1's `resume.json`.
JS5 adds the step between "the agent has a shortlist" and "the agent acts":

- **APPROVAL.md** (written before any gate code): the proposal, the approval
  predicate, a sha256 fingerprint of the exact canonicalized content, four
  exit states (REFUSE / ESCALATE / DEFER / EXECUTE), an attention budget of
  5, and an evaluation set built to embarrass the screen. Results in its
  sections 8–9.
- **REGISTER.md** + `register.json`: data inventory, owners (Om), never-list
  (enforced in code), people (none beyond the fictional Priya), and the real
  deferral case.
- **PREDICTION.md**: the controlled failure, predicted and committed before
  the trigger existed; outcome appended below it.
- **CLAIMS.md** (from `claims.json`): the claim-to-evidence graph, with an
  orphan claim drafted and removed in history.
- **packet/**: the ten-document packet (01 brief … 10 transfer reflection);
  every link carries the text it relies on and is machine-checked.
- **FRICTIONAL.md**: every decision, wrong-stub choice and open item.

## Results at a glance

| | |
|---|---|
| Evaluation skip rate | **34 / 42 = 81.0%** (target ≥ 50%), **but a skip-everything screen does better on real data**: 32 / 32 vs 30 / 32; precision on real keeps 0 / 2 (APPROVAL.md 9a) |
| Agreement with pre-registered expectations | outcome 38 / 42; hard subset 25 / 27 |
| Real shortlist | **2 postings, both already judged not relevant by Om** |
| Real gate tonight (rehearsal dry-run) | **DEFER** (evidence 179 h old; "ask a person to authorize a live re-check"); live mode **REFUSE** (no Om approval) |
| Controlled failure | posting edited after approval → **REFUSE**, digest `5ddf5aa2…` ≠ `dd844db1…`, changed item named; 3 wrong gates **EXECUTED** and delivered a stale sponsorship flag |
| Wrong gates caught by tests | W1 7, W2 6, W3 5 failures of 33; 0 errors (`logs/05c`) |
| Cold review | 12 findings, 9 not predicted; 2 gate bugs fixed test-first (`packet/09-audit-note.md`) |
| Claims | 11 / 11 supported; 1 orphan removed |
| Siblings | byte-identical start and end (`logs/00` vs `logs/16`, written at the end of the build) |

## Starting point (all read-only, read in place)

- **JS1** `$JS1_ROOT` (default `~/Desktop/js1-contract-and-watch`): `resume.json` only.
- **JS2** `$JS2_ROOT`: its loop and fakes, reached only through JS4, only by
  `tools/live_recheck.py` (not run) and its offline test.
- **JS3** `$JS3_ROOT`: `js3.filter_v110`, `js3.filter.field_text`,
  `js3.rule4`; run `20261121T132140Z` (dead pool); Om's reject-audit labels.
- **JS4** `$JS4_ROOT`: `js4.postings`, `js4.checks`, `js4.collect`;
  run `20261130T121146Z` (the newest real evidence), `state/memory.json`,
  the 14 authz labels, Om's H01–H07 verdicts.

## Toolchain

Python 3.11, standard library only (plus the siblings' own packages). No
third-party package. `js5/` imports no network or mail module, and importing
it loads none transitively (`tests/test_register.py`). POSIX paths.

## Commands, in the order they were first run

All **[offline]** except the one **[live]** command at the end, which was
**not run**. Run in a clone, not in this folder: several steps append to
`state/` (approvals, gate log), and the trigger rebuilds `evidence/`.

```
python3 -B tools/build_eval_set.py                       # logs/01  pre-registered eval set
git checkout -q 7f96e98 && python3 -B -m unittest discover -s tests -t .; git checkout -q main
                                                           # logs/02  tests only, no implementation: errors
python3 -B -m unittest discover -s tests -t .              # full suite (logs/04 at that point; logs/15 final)
python3 -B tools/gate_vs_wrong_stubs.py                    # logs/05, 05b, 05c  real gate vs W1-W3
python3 -B tools/run_eval.py                               # logs/07 (07b adds the skip-all baseline), logs/eval_result.json
python3 -B tools/pii_scan.py                               # logs/09
python3 -B -m js5.cli propose                              # logs/10  (real clock: a new proposal id)
python3 -B -m js5.cli gate <proposal_id> --mode rehearsal  # logs/11  DEFER
python3 -B -m js5.cli gate <proposal_id> --mode live       # logs/11  REFUSE
python3 -B tools/trigger.py                                # logs/12, logs/trigger/  (proposal id is pinned to p-20261207T233506Z-5ddf5aa2)
python3 -B -m js5.cli execute <proposal_id> --mode rehearsal --source evidence/unchanged/pointer.json   # logs/13 (then had --now; execute no longer takes it)
python3 -B tools/check_claims.py                           # logs/14a-c, 14e, CLAIMS.md
python3 -B tools/check_links.py                            # packet links (sibling links need JS1-JS4 beside this folder on the Desktop)
python3 -B tools/sibling_fingerprint.py                    # logs/16 vs logs/00
```

**[live], not run, for Om:** `python3 -B tools/live_recheck.py --authorized-by om`
(6 requests to JS2's allow-listed hosts), then `python3 -B -m js5.cli propose`
and review. Expect the old approval to be refused if any listed posting
changed (PLAN.md R2).

## Ran vs constructed

- **Real:** the 1,316 postings of JS4 run `20261130T121146Z`; the 3 dead
  postings from JS3's run; JS4's authz labels; Om's hand verdicts; the real
  proposal and every gate decision on it.
- **CONSTRUCTED, labeled:** 10 evaluation postings (`eval/constructed_postings.json`);
  the trigger's snapshots in git-ignored `evidence/` (copies of JS4 run 2,
  dated at trigger time, one with an appended sentence); the rehearsal
  approval (`claude-code`, not Om); the rehearsal delivery.

## Files

| Path | What |
|---|---|
| `PLAN.md` | plan + self-review (R1–R12, W1–W3), before code |
| `APPROVAL.md` | rules (sections 1–7), real proposal (8), eval result (9) |
| `REGISTER.md`, `register.json` | AI-use register and its machine copy |
| `PREDICTION.md` | controlled-failure prediction + outcome |
| `CLAIMS.md`, `claims.json` | claim-to-evidence graph |
| `packet/` | ten-document packet |
| `SIGNOFF-DRAFT.md` | scaffold for Om's decision and sign-off (untracked, as in JS1/JS4) |
| `FRICTIONAL.md` | decisions and events |
| `js5/` | `policy`, `canon`, `screen`, `proposal`, `approvals`, `source`, `gate`, `deliver`, `cli`, 3 `wrong_gate_*` |
| `tests/` | unittest suite |
| `tools/` | eval builder/runner, wrong-gate harness, trigger, claim and link checkers, PII scan, fingerprint, live re-check |
| `eval/` | constructed postings and the pre-registered eval set |
| `state/` | current-source pointer, proposal, approvals, gate log, queue |
| `outbox/rehearsal/` | the one rehearsal delivery |
| `logs/` | numbered run logs |
