# 04 — Plan

The plan is [PLAN.md](../PLAN.md "quote: by Claude Code, overnight, before any code."),
written before any code and reviewed in its own commit before any code
(`dca2164` draft → `8195015` review), the same discipline as
[JS4's plan](../../js4-plan-evidence-memory/PLAN.md "quote: **Only S1 talks to the job boards.** (Revision R1, section 10.)").

## What the self-review changed

The draft gate would have re-read the proposal's *own* run, so a posting
changed upstream could never have been caught; the controlled failure would
have tested nothing
([PLAN.md R1](../PLAN.md "quote: **R1 — the digest check could not catch the failure it exists for.**")).
The fix, a current-source pointer the proposal cannot write, is what the
trigger later exercised. Eleven more findings: the budget ignoring
needs-decision items (R5), the rehearsal path as a back door (R6), storing
other people's emails (R7), a mutation harness that cannot tell "failed"
from "never ran" (R10), and others.

## Where building departed from the plan

- **The R1 fix over-corrected.** Re-reading only the source, the gate
  passed an edited proposal file; a test caught it before the gate was
  committed ([FRICTIONAL.md entry 5](../FRICTIONAL.md "quote: R1's fix had over-corrected into the mirror image of wrong gate W3")).
- **A test I wrote could never pass** (a 24 h approval expires before a
  fresh source can go stale) ([FRICTIONAL.md entry 6](../FRICTIONAL.md "quote: A 24 h approval of a fresh source can never reach the DEFER-for-staleness state")).
- **The budget's ranking was planned, measured and found wrong**, and left
  unfixed to avoid tuning to the test
  ([FRICTIONAL.md entry 8](../FRICTIONAL.md "quote: Changing the ranking after seeing the eval would be tuning to the test set.")).
