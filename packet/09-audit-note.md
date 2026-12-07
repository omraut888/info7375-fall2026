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

*(Appended after the review.)*

## 3. Gap Account

*(Appended after the review.)*
