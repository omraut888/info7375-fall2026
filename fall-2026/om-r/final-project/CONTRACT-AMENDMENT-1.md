# CONTRACT-AMENDMENT-1.md — model comparison extension

Written 2026-12-20, after the planned audit finished and before any extension call. CONTRACT.md (b2b3221) is unchanged.

## Why (Om)

I finished the audit I planned, but it only tells me how one model did. I want to see whether a cheaper judge can hold up on the same cases, so I'm adding a separate comparison and keeping the original results as they were.

## Terms (worded by Claude from Om's answers; approved by Om)

- Second judge model: claude-sonnet-5-5. Same frozen judge prompt (shortlist-v1 plus invalid_input), same scoring rules, same settings as the original runs; only the model changes.
- Cases: the frozen held-out set only (20 postings × 5 calls, plus 8 fault calls; the stale case is blocked before any call). The freeze in fixtures/freeze.json must still match.
- Budget: a separate cap of 115 live attempts for the extension. It does not reuse or reset the original 140-attempt budget, and the original runs' 139 attempts stay as recorded.
- Every rule in CONTRACT.md still applies: failures stay in the denominator, no retries, 3 request failures in a row stop the run, the ledger records every attempt, and the same approve / refuse / defer gate controls publication.
- The original dev and held-out runs, their reports, and every conclusion drawn from them are not changed.
