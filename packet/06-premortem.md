# 06 — Premortem

[PREDICTION.md](../PREDICTION.md "quote: Written 2026-12-07 (UTC) by Claude Code and committed **alone, before any trigger code**.")
was committed alone (`72ec9d0`) before any trigger code, following
[JS4's premortem](../../js4-plan-evidence-memory/PREMORTEM.md "quote: This is committed on its own, before any code for the notes file or for the trigger exists.").
The claim checker verifies the order from git
([CLAIMS.md C7](../CLAIMS.md "quote: The prediction was committed before the trigger code existed.")).

## The predicted failure

> If a shortlisted posting's content changes after approval, the agent
> would deliver … a posting whose text Om never read … The independent check
> that should catch this is fingerprint recomputation before execution.

## What happened

All six predictions held, including the two controls (an unchanged
snapshot executes; whitespace and entity re-encodings do not false-alarm).
The real gate refused; the three wrong gates delivered a stale
`sponsorship_not_mentioned` for a posting that now refuses sponsorship
([CLAIMS.md C6](../CLAIMS.md "quote: All three wrong gates executed on the changed posting and delivered a stale 'sponsorship_not_mentioned' flag.")).

## What I got wrong

The prediction said the trigger would check whether the delivered *text*
came from the edited posting. Deliveries carry flags, not text; the failure
is a stale flag ([PREDICTION.md](../PREDICTION.md "quote: **Where my prediction was imprecise.**")).

## Other ways this agent will fail (not triggered)

- **A real re-check will often refuse.** Boards edit postings; each edit to
  a listed posting forces a new proposal ([PLAN.md R2](../PLAN.md "quote: **R2 — the re-proposal loop.**")).
- **Identity is a string.** Anyone at the keyboard can type `--as om`.
- **The screen keeps what Om would reject**, and ranks keyword stuffing
  first ([APPROVAL.md section 9](../APPROVAL.md "quote: **A finding the design did not anticipate: the budget ranks keyword")).
- **"Live" means "present in the source."** A posting still listed but
  closed is kept ([tests/test_screen.py](../tests/test_screen.py "quote: A posting still listed whose text says it is closed is KEPT.")).
