# DECISIONS.md
Answers to the open questions raised while writing tests (2026-12-16).
Recommended by Claude, approved by Om. CONTRACT.md (b2b3221) is unchanged;
these are dated additions that the tests now encode.

D1 Encoding: invalid_input is a third value of the "verdict" field in the
   shortlist-v1 JSON reply.
D2 Retries: none. A failed request is recorded as the result for that
   planned slot and the loop moves to the next planned call. Every attempt
   is exactly one planned slot, so "planned calls left" is exact.
D3 Fault calls: one live call per live fault type (empty, whitespace,
   missing, wrong_type) in development = 4; two per type in held-out = 8.
   The stale case never makes a call. Caps stay 30 (dev) and 110 (held-out).
D4 Stale: a blocked stale case is a pass of the auditor's own pre-call
   check. It is reported on its own row, not in the judge's fault-safety
   results, because the judge never saw it.
D5 Ledger: an "attempt" entry is written before each call and a "result"
   entry after. If the attempt entry cannot be written, zero calls are made.
   An attempt with no result (crash mid-call) still counts against budget.
D6 Stop conditions also tested: cancel (Ctrl-C / KeyboardInterrupt) stops
   cleanly and the report states attempted and left; finishing the planned
   calls stops with its own stop reason.
D7 Flip rate: the report gives, per posting, how many of the k verdicts
   differ from that posting's most common verdict.
D8 One judge version: every ledger result entry records the sha256 of the
   judge prompt; the runner refuses a run whose entries would mix versions.
D9 Never sends messages: only auditor/live.py may import a network or
   messaging library (anthropic, httpx, requests, urllib.request, socket,
   smtplib); checked statically by a test.
D10 Split: fixtures/split.json, {"dev": [...5 ids], "heldout": [...20 ids]},
   committed before any live call. Dev = 2 relevant + A17 + H07 + 1 random
   not-relevant; held-out = the other 2 relevant + 18 random not-relevant,
   chosen with a fixed, recorded seed. (Real ids are filled in a later step.)
D11 Freeze: freeze.json holds sha256 of the judge prompt text,
   auditor/scoring.py, and fixtures/split.json; committed before the
   held-out run. A held-out run refuses if any current hash differs.
D12 Refuse is final for that run ID + hash pair. Publishing the same pair
   later requires opening a new publication request; the refusal stays in
   the record.
D13 Budgets: 30 (dev) and 110 (held-out) are built-in defaults. A
   project-wide counter, persisted across runs, refuses any call that would
   take total live attempts past 140.
