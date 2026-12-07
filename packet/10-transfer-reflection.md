# 10 — Transfer reflection

Two parts. The first is **Claude Code's**: what carried over from JS1–JS4
into JS5, and what should carry beyond it. The second is **Om's**, and is
left empty.

## Part 1 — Claude Code's notes

**What transferred, and where it showed.**

- **Write the contract before the code.** JS1's
  [CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md "quote: This file was written before any code, per the assignment's own instruction")
  → JS2's GATE.md → JS3's FILTER.md → JS4's PLAN.md → JS5's PLAN.md and
  APPROVAL.md. In JS5 the self-review found the bug (R1) that would have made
  the controlled failure meaningless.
- **Wrong implementations the tests must catch.** Every project had them;
  JS5's three differ from the real gate in one function only, so a failure
  isolates that function. JS4's harness lesson (an import error once counted
  as a catch) was built in from the start
  ([JS4 FRICTIONAL.md](../../js4-plan-evidence-memory/FRICTIONAL.md "quote: a mutation harness has to tell \"the test failed\" apart from \"the test never ran\".")).
- **Commit the prediction before the trigger.** JS4's premortem → JS5's
  PREDICTION.md, checked from git by the claim checker.
- **"Fresh is not true."** JS4 found 88 postings gone in nine days while the
  loop reported none removed. JS5 turned that into a rule: evidence older
  than 72 h cannot support "live", and the gate defers instead of guessing.
- **Known limits of earlier layers surface later.** JS3 documented that
  ["Senior" is not a seniority word](../../js3-filter-tool-score/FILTER.md "quote: **\"Senior\" is not a seniority word.**").
  In JS5 that limit *is* the real shortlist: both postings are "Senior …"
  roles Om rejected.

**What should transfer beyond JS5.**

- **A gate guarantees that what runs is what was read; it does not make
  what was read good.** The digest did its job tonight on a shortlist that
  should not be approved. The human review is where fit is judged.
- **Bind both sides.** The approved artifact and the world it describes can
  each change; checking one is a wrong gate (W3, and FRICTIONAL.md entry 5).
- **A link, or a claim, is only as good as what its pointer asks.** Three
  claims and one gate check passed on evidence that did not prove them
  until it was tightened.
- **Measure before tuning, then don't tune.** The ranking flaw was found by
  the pre-registered evaluation and left in place, because fixing it on the
  same set would make the next measurement meaningless.

## Part 2 — Om's reflection

[[Om: your own transfer reflection — what you would carry into the final
project, and what you would not. Not drafted by Claude.]]
