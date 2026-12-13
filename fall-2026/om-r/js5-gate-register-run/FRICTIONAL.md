# FRICTIONAL.md — what broke, changed, or needed a judgment call during the JS5 build

A dated log of real events, each traceable to a commit, a log file or a test.
Built overnight 2026-12-07/08 (UTC) by Claude Code while Om was away. Om has
not reviewed any of it yet.

"Source of fix" is **Claude Code**, **Om**, or **Om accepting/modifying a
Claude Code proposal**. Entries marked **DECISION WITHOUT OM** are calls I made
and flagged rather than stall on; each says what I chose, why, and how to
reverse it.

---

## 1. DECISION WITHOUT OM: no network at all, so tonight's real source is 7 days old

- **Date:** 2026-12-07
- **Choice:** The overnight rule says "no API calls without me". JS4's
  SOURCES.md records the same rule as "no *Claude* API calls", and JS4 ran
  live board collections under it. JS5's wording drops "Claude", so I took
  the stricter reading: no board API either. The newest real evidence is JS4
  run `20261130T121146Z` (2026-11-30T12:11:46Z), read in place.
- **Consequence:** with a 72 h freshness rule (APPROVAL.md section 3), no real
  proposal can EXECUTE tonight. The gate returns DEFER and asks a person to
  authorize a live re-check. That is the register's real deferral case
  (REGISTER.md section 5), not a workaround.
- **To reverse:** Om runs the `[live]` command in README.md (JS2's loop,
  6 requests, allow-listed hosts) and re-runs the gate.

## 2. DECISION WITHOUT OM: a local git repository

- **Date:** 2026-12-07
- **Choice:** The folder was not a git repository. "Commit this prediction
  before writing the trigger code" and "keep this removal in the history"
  need one, so I ran `git init` here. No remote was added; nothing was
  pushed. Author is the machine's configured git identity (Om Raut), as in
  JS1–JS4; every commit was made by Claude Code.
- **To reverse:** `rm -rf .git`.

## 3. Found while planning: Om's two "relevant" picks are location-mismatched by the ATS field

- **Date:** 2026-12-07
- **What:** In JS4 run 2, filter v1.1.0 keeps 7 postings; Om hand-judged 2 of
  them relevant (H01 gitlab `8940982002`, H02 gitlab `8704363002`; JS4
  `logs/worker_b_hand_worksheet_judged.md`). Their Greenhouse
  `location.name` fields are `Bangalore, India` and `Remote, Canada; Remote,
  Poland; Remote, United Kingdom`. Priya is in Boston and needs sponsorship.
  Om's labeling rule judged role and level, not location, and JS4 kept the
  location standard strict (body text only), so neither project saw this.
- **What was changed:** nothing in JS3/JS4. JS5's screen reads the ATS field
  (PLAN.md section 3). The evaluation set uses it as the location label and
  marks that label "easy" (same field as the screen).
- **Still open:** whether Om agrees the ATS field should override his
  relevant verdicts. That is his call.

## 4. DECISION WITHOUT OM: the rehearsal approver is `claude-code`

- **Date:** 2026-12-07
- **Choice:** Step 3 says "approve a real shortlist" overnight, and only Om
  may approve. I did not write approvals in Om's name. A separate mode,
  `rehearsal`, accepts only the approver `claude-code` and can only deliver
  to `outbox/rehearsal/`; a rehearsal approval never counts for a `live`
  execution (PLAN.md R6, tested).
- **To reverse:** delete the `rehearsal` row from `register.json` and
  REGISTER.md; the gate then refuses every rehearsal approval.

## 5. The real gate passed an edited proposal file (caught by my own test, before any commit of the gate)

- **Date:** 2026-12-07
- **What happened:** First full run after implementation (`logs/03`):
  `test_proposal_file_edited_after_approval` failed. The gate recomputed the
  digest only from the current source (PLAN.md R1's fix). A proposal file
  whose item text was edited after approval ("1+ years" → "5+ years") has an
  unchanged source, so the recomputed digest equalled the approved one and
  the gate returned EXECUTE; `deliver` would then have written the **edited**
  text. R1's fix had over-corrected into the mirror image of wrong gate W3
  (which checks the file but not the source).
  `test_proposal_file_edited_and_stored_digest_updated` failed for a related
  reason: an injected posting absent from the source was silently dropped
  by the rebuild, so the digest check passed and only `items_present`
  refused.
- **What was changed:** the `digest` check now requires
  approved == recomputed-from-source == digest of the proposal as presented,
  and prints all three. `execute()` delivers the source-verified rebuild,
  not the file it was handed. Both tests pass (`logs/04`).
- **Source of fix:** Claude Code.
- **Lesson carried into Step 3:** the binding has two sides (the file Om
  read, and the world it describes). The prediction should name both.

## 6. My stale-source test could never have passed (test bug, not gate bug)

- **Date:** 2026-12-07
- **What happened:** `test_stale_source_defers_and_digest_still_checked`
  moved the clock 72 h past a fresh source. The approval (24 h) had expired
  by then, so the gate correctly REFUSED. A 24 h approval of a fresh source
  can never reach the DEFER-for-staleness state; only a source that was
  already old at approval time can, which is exactly tonight's real case.
- **What was changed:** the test now builds the proposal from a source
  already 80 h old. The gate code was not changed for this.
- **Source of fix:** Claude Code.
- **Consequence worth stating:** the freshness DEFER only ever fires on
  proposals built from stale evidence, so in practice it is the "the
  evidence was already old when you approved it" warning.

## 7. Wrong-gate choices, and what each test result means

- **Date:** 2026-12-07
- **Choice (Claude Code, chosen in PLAN.md section 10 before tests):** three
  wrong gates that differ from the real one **only in the content binding**
  (`decide(..., binding=...)`), so a failure isolates the binding:
  W1 timestamp, W2 stored digest, W3 proposal file only (the draft's R1 bug).
- **Result (`logs/05`):** real gate 31/31 pass; W1 caught by 7, W2 by 6, W3
  by 5, all assertion failures, 0 errors.
- **Read honestly:**
  - W3 *passes* both edited-file tests, as designed: it re-hashes the file.
    Only the upstream-change tests catch it. Without those, the R1 bug would
    have shipped.
  - W2 *passes* "file edited and stored digest updated": updating the
    stored field makes it disagree with the approval, so W2 refuses. It is
    caught by the plain edited-file test, where the forger left the stored
    field alone and it still matches the approval.
  - One of each stub's failures, `test_every_check_is_recorded`, fails only
    because a wrong gate reports `recomputed_digest = None`. It is a real
    assertion failure, but it is not a content-binding catch; the other 4–6
    per stub are.
- **Refactor made for this:** `gate.decide` gained a `binding=` parameter
  (default: the real `bind_to_content`). The full suite still passes (73).

## 8. The attention budget's ranking rewards keyword stuffing (found by the eval; not fixed)

- **Date:** 2026-12-07
- **What happened:** APPROVAL.md section 7 (written before the eval) ranks
  postings by number of JS3 skill words. In the eval proposal (`logs/07`),
  the keyword-stuffed CONSTRUCTED-06 and the closed CONSTRUCTED-10 took 2 of
  the 5 slots, and the genuinely good CONSTRUCTED-03 (3 skill words) was
  deferred to the next review. Nothing was dropped; the order was wrong.
- **What was changed:** nothing. Changing the ranking after seeing the eval
  would be tuning to the test set. The finding is in APPROVAL.md section 9.
- **For Om:** candidates are ranking by fewest flags, or by queue age only
  (FIFO), with a fresh evaluation set to measure it.
- **Source:** Claude Code (the eval run).

## 9. Changes made between the prediction and the trigger run, and a masked exit code

- **Date:** 2026-12-07
- **Gate/CLI changes after `72ec9d0` (PREDICTION.md), before the run:**
  `gate.decide` now returns the `source` it re-verified against, and
  `deliver` prints it; reporting only, no check changed (commit after
  `72ec9d0`, with `tools/trigger.py`). After the run, `cli gate/execute`
  gained `--source <pointer>` so the real CLI path could re-verify against
  the re-check snapshot without overwriting `state/current_source.json`.
  Full suite still passes.
- **Masked exit code:** in `logs/13`, the second command was piped through
  `head -1`, so the printed `exit 0` was `head`'s. The log is annotated in
  place; `state/gate_log.jsonl` line 4 has the real result (REFUSE,
  `not_already_delivered`). Not re-run, because a re-run would append a
  second entry to the audit log for the same event.
- **Prediction imprecision:** PREDICTION.md said the trigger would check
  "whether the delivered text came from the edited posting". Deliveries do
  not carry posting text; the trigger checks the stale flag line. Recorded
  under the outcome, not edited above the line.
- **Source:** Claude Code.

## 10. An orphan claim, drafted and removed: "Every shortlisted job is live."

- **Date:** 2026-12-07
- **What happened:** The first draft of `claims.json` (commit `4ae915c`)
  included C3, "Every shortlisted job is live." — the sentence the brief
  itself names. The checker marked it **ORPHAN** (`logs/14a`): no record
  supports it. The newest evidence about these postings is JS4's run of
  2026-11-30T12:11:46Z, which says they were *present then*; nothing JS5 has
  says anything about *now*, and JS5 may not fetch (FRICTIONAL.md entry 1).
  The gate's own `fresh` check refuses to treat 179 h-old presence as
  liveness, so the packet could not say it either.
- **What was changed:** C3 was removed and replaced by C3b, which says what
  the records do support: present in that run, unknown now, and the gate
  deferred for exactly that reason (`logs/14b`). The removal is its own
  commit, so the orphan stays visible in history.
- **Source:** Claude Code.

## 11. Three claims passed the checker on evidence that did not prove them

- **Date:** 2026-12-07
- **What happened:** Re-reading `logs/14a` after it passed, three SUPPORTED
  claims rested on pointers that resolved but did not establish the claim:
  - **C11** ("no live approval exists") cited a count over the trigger's
    failed checks that would be 1 whatever the approvals were.
  - **C4** said "judged not relevant by Om **before JS5 existed**"; its grep
    showed the worksheet heading exists, not the verdict, and nothing about
    timing.
  - **C6**'s regex `` `8738179002`[\s\S]*flags: … `` could match a later
    item's flag line, and W2's delivery was not checked at all.
- **What was changed:** an `absent` evidence kind (C11 now checks that no
  `"mode": "live"` record exists); C4's text narrowed to what the records
  show, with greps that capture each verdict line inside its own H03/H04
  section (a negative lookahead stops at the next `## H`; checked against a
  fake relevant H03, which it does not match); C6's regex cannot cross a
  heading and covers W2 (`logs/14c`).
- **Lesson:** "the pointer resolves" is not "the record says it". A checker
  only checks what the pointer asks.
- **Point-in-time claims:** C11 and C3b are true as of tonight; C11 stops
  being true the moment Om records a live approval. CLAIMS.md is regenerated
  by the checker, which will then say so.
- **Source:** Claude Code.

## 12. The link checker silently skipped every link whose quote contained a `"`

- **Date:** 2026-12-07
- **What happened:** The first run of `tools/check_links.py` over the packet
  reported 65 links. There were 73 `](` in the packet. The 8 missing links
  were the ones whose quote contained an escaped `\"` (for example Priya's
  `"fictional": true`): the regex did not match them, so they were neither
  checked nor reported. A checker that skips what it cannot parse reports
  "all verified" for links it never read — the same "never ran counted as
  passed" failure as JS4's harness (FRICTIONAL.md entry 7's lineage).
- **What was changed:** the regex accepts escaped quotes, and every `](` in a
  file must belong to a parsed link or the file fails with "unparsed link".
  Re-run: 73 links, 73 parsed. `tests/test_check_links.py` pins the failure
  modes (wrong quote, missing quote, unparseable link, missing target,
  external link).
- **Source:** Claude Code (noticed because the count looked low).

## 13. `tools/live_recheck.py` was written before its test; it was never run live

- **Date:** 2026-12-07
- **What:** The DEFER's "ask a person to authorize a live re-check" needed a
  real command for Om. `tools/live_recheck.py` (JS2's loop via `js4.collect`,
  root = this project, owner-only) was written first and
  `tests/test_live_recheck.py` (offline, JS2's FakeFetch) after it, so it was
  **not test-first**. Stated so "test-first" in the README does not
  overclaim. It lives in `tools/`, not `js5/`, so the gate package stays
  free of network imports.
- **Not run live:** by FRICTIONAL.md entry 1. The offline test made 3 fake
  requests and wrote only under a temp root; the sibling fingerprint was
  unchanged afterwards.
- **Source:** Claude Code.

## 14. What the cold review changed (audit note section 2b)

- **Date:** 2026-12-07, after the audit note's part 2 (`54c19ac`) recorded
  each finding and my judgment *before* any fix.
- **R1 (high), fixed test-first** (`logs/14d_review_fixes_failing.txt`: 3
  tests failing for the right reasons, then 97 OK). `execute` and
  `approve --mode live` no longer accept `--now`; the gate's `not_expired`
  check now refuses an approval dated before its proposal's `created_at`; a
  `--now` without a timezone stops with a message instead of a TypeError.
  **Not fixed, and why:** `js5.gate.decide/execute` still take `now` as a
  parameter. The gate is a pure function (PLAN.md R3) and Python callers can
  pass anything; the CLI is the supported way to act. `propose`, rehearsal
  `approve`, `revoke`, `gate` (dry run) and `pause` keep `--now` for tests
  and the pinned trigger. `tests/test_cli.py`'s end-to-end test now runs on
  the real clock with a source stamped "now".
- **R2 (high), fixed test-first.** `source.load` marks a `js2_run` source
  CONSTRUCTED if *either* the pointer or the run report says so; neither can
  un-say it. **Not fixed:** the trigger re-stamps copies of 7-day-old data
  with the trigger time, so its EXECUTEs pass `fresh` on old content; that is
  what makes P2–P6 possible at all, and the snapshots are labelled
  CONSTRUCTED in both files. The README and packet now say so (R7 wording).
- **R3 (high), not a code bug; the framing changed.** `tools/run_eval.py`
  now records a skip-everything baseline (`logs/07b`): real 32/32 vs screen
  30/32, hard 27/27 vs 25/27, CONSTRUCTED 6/10 vs 8/10. C1 and the README
  say the skip rate is not evidence of judgment; APPROVAL.md gets a dated
  section 9a; nothing above it was edited. Every other eval number is
  byte-identical to before (checked by diffing `eval_result.json` minus the
  new key).
- **R4:** APPROVAL.md 9a. **R5:** README says `logs/16` is written at the
  end; `SIGNOFF-DRAFT.md` is copied in before the final commit (untracked).
  **R6:** README states the ~30-minute commit span and that commit order is
  staging order. **R7:** C3b and C8 say "rehearsal dry-run"; the claim
  checker re-verified both and the link checker caught the two packet quotes
  that still used the old wording (fixed). **R8–R11:** REGISTER.md. **R12:**
  C11's `absent` regex tolerates any JSON spacing (checked against a live
  record in both spacings). The link-quote and import-scan limits are
  stated in the Gap Account, not fixed.
- **Wrong-gate harness re-run** because the gate changed (`logs/05c`): 33
  tests, W1 7 / W2 6 / W3 5 failures, 0 errors, the real gate 0. C9 points
  at 05c.
- **Trigger reproducibility.** A fresh-clone re-run used to differ (the
  committed wrong-gate deliveries made W1–W3 REFUSE "already delivered").
  `tools/trigger.py` now clears `logs/trigger/wrong_gate_outbox/` first. A
  fresh clone at `3d571e7`/`0e6111c` reproduced every exit of all 7
  scenarios × 4 gates, with the R2 fix in place.
- **Source:** the reviewer's findings; fixes and judgments Claude Code.

## 15. Closing state

- **Date:** 2026-12-07 (UTC, end of session).
- Full suite 97 OK (`logs/15`); claims 11/11 SUPPORTED (`logs/14e`); links
  all verified on this machine (sibling links need JS1–JS4 beside this
  folder); sibling fingerprint at end identical to start (`logs/16` vs
  `logs/00`, comment line excepted).
- `SIGNOFF-DRAFT.md` is in the folder and **untracked**, as in JS1 and JS4:
  the decision and sign-off are Om's. In a clone, the brief's link to it
  fails until Om commits his version.
- **Open, for Om:** every `[[ ]]` in SIGNOFF-DRAFT.md; whether to run
  `tools/live_recheck.py` (the only network command; never run); whether
  to approve or reject the real proposal live; FRICTIONAL.md entry 8
  (ranking rewards keyword stuffing); the Gap Account's eight items.
- Nothing pushed. No remote configured.
- **Source:** Claude Code.
