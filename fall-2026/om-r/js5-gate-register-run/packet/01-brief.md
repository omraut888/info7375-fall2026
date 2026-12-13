# 01 — Brief

**Job-Search Agent 5: the gate, the register, and the supervised run.**
Om Raut · INFO 7375 · due 2026-12-13. Built overnight 2026-12-07/08 by Claude
Code under Om's constraints; not yet reviewed by Om.

## What it is

JS1–JS4 built an agent that collects public postings, filters them, checks
its own claims and remembers what it saw, for one fictional candidate,
[Priya Nair](../../js1-contract-and-watch/resume.json "quote: \"fictional\": true").
None of them asked a person before acting. JS5 adds that step:

1. a **proposal** holding the exact shortlist text
   ([APPROVAL.md section 1](../APPROVAL.md "quote: The proposal is the **exact content**"));
2. an **approval bound to that content by a sha256 digest**, which only Om
   may give for real ([REGISTER.md section 2](../REGISTER.md "quote: **Om Raut (`om`) is the owner.**"));
3. a **gate** that recomputes the digest from the current source and returns
   one of four exit states: REFUSE, ESCALATE, DEFER or EXECUTE
   ([APPROVAL.md section 5](../APPROVAL.md "quote: precedence **REFUSE > ESCALATE > DEFER > EXECUTE**"));
4. exactly one permitted action, writing the shortlist to a local file. It
   never applies, emails or messages
   ([REGISTER.md section 3](../REGISTER.md "quote: No apply code exists."));

## Where it stands tonight (the facts a decision needs)

- **Nothing real has been delivered.** No live approval exists
  ([CLAIMS.md C11](../CLAIMS.md "quote: No live approval exists; the only approval is a rehearsal approval by claude-code."));
  the gate refuses live execution.
- **The real shortlist is two postings Om already rejected.** The screen
  kept them; Om's hand verdicts said not relevant
  ([CLAIMS.md C4](../CLAIMS.md "quote: Both postings on the real shortlist were judged not relevant by Om in JS4's hand worksheet (H03 and H04), and JS5's screen kept them anyway.")).
- **The evidence is 7 days old**, so a rehearsal dry-run of the gate DEFERs
  and asks a person to authorize a re-check ([CLAIMS.md C8](../CLAIMS.md "quote: a rehearsal dry-run of the gate (under claude-code's rehearsal approval; no live approval exists) deferred and asked a person to authorize a live re-check.")).
- **The controlled failure was caught**: a posting edited after approval
  was refused by digest mismatch; three wrong gates delivered it
  ([PREDICTION.md outcome](../PREDICTION.md "quote: All as predicted; P4b confirms \"would EXECUTE once fresh\" for W1 and W2.")).

The ship / narrow / defer / stop decision is Om's and is not made here
([SIGNOFF-DRAFT.md](../SIGNOFF-DRAFT.md "quote: Everything in `[[ ]]` is Om's to write.")).

## Reading order

02 data boundary → 03 action-surface map → 04 plan → 05 gates → 06
premortem → 07 evidence → 08 artifact → 09 audit note → 10 transfer
reflection.
