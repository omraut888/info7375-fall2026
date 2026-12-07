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

## 3. Gap Account

*(Appended after the review.)*
