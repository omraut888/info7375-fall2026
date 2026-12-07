# 05 — Gates

The rules are [APPROVAL.md](../APPROVAL.md "quote: Written 2026-12-07 (UTC) by Claude Code, **before any gate code**."),
written before the gate; the code is `js5/gate.py`.

## The predicate, in one breath

An approval counts only if it exists for this proposal and mode, was given
by someone the register allows for that mode, is unrevoked and unexpired,
**and the digest recomputed from the current source equals the digest
approved and the digest of the proposal as presented**
([APPROVAL.md section 2](../APPROVAL.md "quote: The gate **recomputes** the digest (section")).

## Exit states

| State | Meaning | Real example tonight |
|---|---|---|
| REFUSE | this approval will never count | live mode, no Om approval ([logs/11](../logs/11_real_gate_defer_and_live_refuse.txt "quote: no live approval for p-20261207T233506Z-5ddf5aa2; approvals exist only for mode(s) ['rehearsal'], which never count for live")); the edited posting ([logs/12](../logs/12_trigger.txt "quote: REFUSE   failed=['digest->REFUSE'] changed=['gitlab:8738179002']")) |
| ESCALATE | a judgment the agent may not make | none in the real data; CONSTRUCTED-08 in the eval ([APPROVAL.md section 9](../APPROVAL.md "quote: needs_decision→needs_decision 1")) |
| DEFER | wait for a person | the real source is 179 h old ([logs/11](../logs/11_real_gate_defer_and_live_refuse.txt "quote: stop and ask a person to authorize a live re-check")) |
| EXECUTE | deliver, once | rehearsal only, against a CONSTRUCTED re-check snapshot ([logs/13](../logs/13_rehearsal_execute_once.txt "quote: GATE EXIT: EXECUTE")) |

## Numbers

Attention budget 5, freshness 72 h, approval at most 24 h, proposal 48 h,
each with a reason ([APPROVAL.md section 3](../APPROVAL.md "quote: average **1,249 words** (812–1,734)")),
and a test that fails if the document and the code disagree.

## What the gate cannot do

- **Authenticate anyone.** `--as om` is a string
  ([REGISTER.md section 2](../REGISTER.md "quote: **Identity is asserted, not authenticated.**")).
- **Judge fit.** It guarantees Om reads exactly what will be delivered. It
  does not make the shortlist good: the real one holds two postings Om
  already rejected.
- **Explain a refusal's content.** It names the changed posting, not how it
  changed ([PREDICTION.md](../PREDICTION.md "quote: **What the refusal does not tell Om.**")).

Compare JS2's gate, which bounded a *loop* (exits, budgets, precedence)
rather than an *action* ([JS2 GATE.md](../../js2-loop-tools-diff/GATE.md "quote: Precedence when more than one applies: `error` > `budget-exhausted` >")).
