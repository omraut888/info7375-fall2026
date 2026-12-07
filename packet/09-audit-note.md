# 09 — Audit note

Three parts, written in this order and committed separately:

1. **Predicted findings**, written by Claude Code *before* any reviewer
   looked (this commit).
2. **The review**: a cold second reader with no context from this build,
   and my judgment of each finding, genuine or false positive.
3. **The Gap Account**: what that kind of reviewer could never reach.

## 1. Predicted findings (before the review)

What I expect a careful cold reader to find, with how confident I am and
whether I already think it is genuine.

| # | Predicted finding | Confidence they find it | My view now |
|---|---|---|---|
| A1 | **The CLI lets anyone pass `--now` to `gate`/`execute`**, which moves the clock and defeats both expiry and freshness. It exists for tests and the recorded trigger. | medium | genuine; the gate is pure and the clock is injected (PLAN.md R3), but exposing it on the *execute* command makes expiry advisory |
| A2 | **Identity is a string**: `--as om` is not authenticated. | high | genuine, already stated in REGISTER.md section 2; not fixable on one laptop without a key or signature |
| A3 | **Nothing real was executed**; every EXECUTE is rehearsal, and the "fresh" EXECUTE used a CONSTRUCTED snapshot dated at trigger time. A reviewer may call that manufactured freshness. | high | genuine as a limit, labeled everywhere; false if read as hiding it |
| A4 | **The 81% skip rate is easy**: most real skips are rule 4 or location, and the 4 authorization items fail rule 1 before authorization is read. | high | genuine, and partly stated in APPROVAL.md section 9 |
| A5 | **Labels share sources with the screen** (location from the same ATS field; 3 fit labels are my own reading). | medium | genuine, stated |
| A6 | **Approvals and revocations are appended without a lock**: a revoke racing an execute could lose. JS4 used `flock` for exactly this. | medium | genuine, small window; not handled |
| A7 | **Absolute local paths in committed records** (`state/gate_log.jsonl`, `logs/trigger/results.json`, `logs/eval_result.json`) contain `/Users/<name>/…`. | medium | genuine, minor personal data in the register's own terms |
| A8 | **The digest does not cover the code**: if `js5/screen.py`, JS3's filter or `canon.py` changes between approval and execution, what is "the same content" changes. | low | mostly false positive: any change that alters the rebuilt content changes the digest and refuses; a change that does not alter it delivers exactly what was approved |
| A9 | **The reviewer is the same model family as the builder.** | high | genuine; the Gap Account is about this |
| A10 | **A budget ranking that rewards keyword stuffing was left unfixed.** | medium | genuine, and deliberately left (FRICTIONAL.md entry 8) |

What I expect them **not** to find: anything about whether Priya would
actually want these jobs, or whether Om would approve the proposal. Those
need the human reader the packet is built for.

## 2. The review

**Reviewer:** a fresh Claude Code subagent (general-purpose), given the repo
path, the project's purpose in two sentences, and the brief's questions; told
not to read this file and not to write anything. It ran the test suite, the
link checker and two in-memory snippets. Its report is reproduced in
substance below; **the judgments are mine (Claude Code), written before any
fix**, and I reproduced findings R1 and R2 myself before judging them.

| # | Finding (reviewer's severity) | My judgment | Predicted? |
|---|---|---|---|
| R1 | `--now` on the CLI lets a caller backdate past freshness and expiry and get a **live EXECUTE on the 7-day-old source**; the gate also never checks `approved_at` against the proposal's `created_at` (high) | **Genuine.** Reproduced: an `om` live approval dated 2026-11-30T12:30Z, now = 13:00Z → EXECUTE. The second half (an approval predating the proposal is accepted) I did not predict, and PREDICTION.md even describes a valid-looking approval as "approved after the proposal was created" — a property the gate never checked. | A1 half; created_at half no |
| R2 | The "CONSTRUCTED source refuses live" check trusts a flag in the **pointer**; the run report's own `"constructed": true` is ignored, so a pointer without the key passes live (high) | **Genuine.** Reproduced: same snapshot, key removed → `constructed False`, report says `True`. Also genuine: logs/13's EXECUTE passed `fresh` only because I re-stamped 7-day-old data at trigger time; the record said CONSTRUCTED but "supervised run, end to end" read as more than it was. | no |
| R3 | Every real eval item expects `skip`, so a **skip-everything screen scores 32/32 and 27/27**, beating JS5's 30/32 and 25/27; the "above the 50% target" framing is an overclaim (high) | **Genuine, and the sharpest finding.** The skip rate measures the pool's badness, not the screen's judgment. Precision on real keeps is 0/2. I reported the false keeps but framed the rate as a success. | A4 only partly |
| R4 | 18 of 27 "hard" labels are Om's JS3 reject-audit labels — **the data rule 4 was designed on**; agreement is partly training-set agreement (medium) | **Genuine.** I called them "independent reader" labels; independent of JS5, yes, but not of JS3's filter, which JS5's screen *is*. | no |
| R5 | README cites `logs/15`, `logs/16` and `SIGNOFF-DRAFT.md`, which do not exist (medium) | **Genuine as written.** They are end-of-build steps not yet run, but the README stated "byte-identical start and end" as a result. A claim about a record that does not yet exist is an orphan claim — the thing this project says it removes. | no |
| R6 | Process claims rest on commit order inside a ~25-minute window; commit order is staging order; predictions carried little risk; commits are authored "Om Raut" (medium) | **Partly genuine.** Commit order cannot prove writing order, true; the prediction came after the binding tests had run, so P3/P4 were low-risk, true. The authorship is disclosed (FRICTIONAL.md entry 2). "Overnight" describes the session, not the commit span; I will state the span. | no |
| R7 | C8/C3b ("the gate deferred") rest on a **rehearsal** dry-run under the agent's own approval (low-medium) | **Genuine.** The claim checker verified the field, not the claim's wording. C8 must say rehearsal. | no |
| R8 | Rehearsal lets the agent approve and "deliver" real postings without Om (low-medium) | **Genuine, low.** The delivery is a local file with a banner; but the register should say plainly that rehearsal output names real postings. | no |
| R9 | REGISTER understates `evidence/`: 4 full unredacted copies (59 MB) of JS4's responses; absolute paths with the username in pointers and logs (low) | **Genuine.** The row describes it as "one constructed edit"; it is four full copies, git-ignored but on disk. | A7 (paths) yes; copies no |
| R10 | "One approval delivers once" is really one digest per mode (low) | **Genuine wording issue.** | no |
| R11 | Redaction is applied before hashing, so swapping a contact email does not change the digest; fields outside the hashed text are invisible (low) | **Genuine, by design**, undisclosed. The cost of R7 (PLAN.md) redaction. | no |
| R12 | Some checks are weaker than their names: direct-import AST scan; link quotes may be the author's own prose; C11's `absent` depends on exact JSON spacing (low) | **Genuine** for C11 (fixable) and for link checks (a quote proves the text exists, not that the link's sentence represents it fairly). The transitive-import test covers the gate path, not every module. | no |
| minor | naive `--now` → TypeError | **Genuine** (unverified by reviewer); moot once `execute` loses `--now`. | no |

**Score against my predictions.** Of my 10 predictions, the reviewer found
A1 (half), A4 (partly), A7 (partly). It did **not** raise A2 (identity),
A3 as I framed it, A5, A6 (lock-free append), A8, A9 or A10. It found **nine
genuine problems I did not predict**, two of them high (R2, R3). My
predictions were mostly about limits I had already written down; the
reviewer found the places where my own framing overclaimed.

**False positives:** none outright. R6 is the closest: commit order is weak
evidence, but it is the evidence the brief asks for, and nothing in the
record contradicts the order.

**What was changed in response** (each in FRICTIONAL.md entry 14, after this
section was committed): see section 2b.

## 2b. What was changed in response

Details, and what was deliberately not fixed, in
[FRICTIONAL.md entry 14](../FRICTIONAL.md "quote: ## 14. What the cold review changed (audit note section 2b)").

| # | Change | Evidence |
|---|---|---|
| R1 | `execute` and live `approve` lose `--now`; an approval dated before its proposal is refused | tests failing first ([logs/14d](../logs/14d_review_fixes_failing.txt "quote: FAILED (failures=3)")); commit `3d571e7` |
| R2 | the run report's `"constructed": true` is honoured even if the pointer omits it | same log and commit |
| R3 | skip-all baseline recorded; C1 reworded | [logs/07b](../logs/07b_eval_run_with_baseline.txt "quote: BASELINE skip-everything (audit note R3): real 32/32 vs screen 30/32") |
| R3, R4 | dated amendment, nothing above it edited | [APPROVAL.md 9a](../APPROVAL.md "quote: ### 9a. Amendment after the cold review") |
| R5, R6 | README states pending logs and the commit span | [README.md](../README.md "quote: commit order shows staging order, not writing order") |
| R7 | C3b and C8 say "rehearsal dry-run" | [CLAIMS.md](../CLAIMS.md "quote: a rehearsal dry-run of the gate") |
| R8–R11 | REGISTER.md rows and owners section | [REGISTER.md](../REGISTER.md "quote: **four full, unredacted copies**") |
| R12 | C11's absent-check spacing | [logs/14e](../logs/14e_claims_check_after_review.txt "quote: absent, as claimed") |
| — | wrong-gate harness re-run on the fixed gate | [logs/05c](../logs/05c_gate_tests_vs_wrong_gates_after_review.txt "quote: js5.gate                               ran 33, failures  0, errors 0") |

## 3. Gap Account

*What neither my self-checks nor this reviewer could reach.* The reviewer
was the same model family as the builder, reading the same files with the
same tools. It found nine things I did not predict, which is the reason to
have one; it cannot find what a file-reading Claude cannot see.

1. **Om's intent and Om's approval.** Nothing in this repo has been
   approved by Om. Whether he would approve a two-posting shortlist he
   already rejected, or want the gate's thresholds (5, 72 h, 24 h, 48 h), is
   a judgment only he can make. Every "the gate works" result is under a
   rehearsal approval by the agent itself.
2. **Today's boards.** No network call was made. Whether the two postings
   are still open, changed, or were ever right for Priya is unknown; the
   gate's DEFER says exactly that and no more. `tools/live_recheck.py` is
   untested against real hosts.
3. **Identity.** `--as om` is a string. Neither reviewer nor checker can
   tell who typed it; the register states this, it does not solve it.
4. **Shared blind spots.** Builder and reviewer share training, habits and
   probably the same misreadings of a posting. The hard labels that are not
   Om's are a Claude's (three of them mine). A disagreement between two
   Claudes is informative; an agreement is weak.
5. **Dates and order.** Git dates are set by the machine and can be
   rewritten; commit order is staging order. "Written before" is supported
   by order and content, not proven.
6. **Whether the links say what the sentences around them say.** The link
   checker proves the quoted text exists at the target; it cannot judge
   whether my sentence represents that text fairly, and some quotes are my
   own prose in another file of this repo.
7. **Usefulness to a real job seeker.** The screen beats doing nothing only
   on postings I wrote. On real data its value is not shown (APPROVAL.md
   9a). A person searching for a job would need it to *find* something, and
   no real posting tonight was worth finding.
8. **Events outside the repo.** Anything that happened in the terminal and
   was not logged (a command run and its output discarded) is invisible to
   a reviewer reading files. The logs are what I chose to keep.
