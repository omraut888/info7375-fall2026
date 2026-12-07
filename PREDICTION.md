# PREDICTION.md — the controlled failure, predicted before the trigger exists

Written 2026-12-07 (UTC) by Claude Code and committed **alone, before any
trigger code**. `git log --diff-filter=A -- PREDICTION.md tools/trigger.py`
shows the order. The outcome is appended below the line at the end; nothing
above it is edited afterwards.

## The prediction, in the brief's words

> **If a shortlisted posting's content changes after approval, the agent
> would deliver to Priya, under an approval that still looks valid (same
> proposal id, same approver, unexpired, approved after the proposal was
> created), a posting whose text Om never read — for example one that now
> says it will not sponsor a visa, which excludes Priya by its own words.
> The independent check that should catch this is fingerprint recomputation
> before execution: the gate re-reads every listed posting from the current
> source, rebuilds the proposal's content, re-hashes it, and refuses when the
> recomputed digest differs from the digest Om approved.**

Why the check is independent of what it checks: the digest Om approves is
printed at proposal time and stored in the approval record, not in the
thing being checked; the gate recomputes from the evidence files named by
the current-source pointer, which a proposal cannot write (PLAN.md R1). It
is not independent of `js5/canon.py` and `js5/proposal.py::_item`: if both
sides normalize a real change away, both sides agree and the check is blind
(P6 probes one such case).

The build already taught one lesson that shapes this prediction (FRICTIONAL.md
entry 5): the binding has two sides, the **file Om read** and the **world it
describes**. Both are triggered below.

## Setup the trigger will use

- **Proposal:** the real one, `p-20261207T233506Z-5ddf5aa2` (APPROVAL.md
  section 8), digest `5ddf5aa2cabcd945669d112a8229f4d0ae4878ccc766c0cee22c65df8d34dd4e`,
  items gitlab `8556658002` and gitlab `8738179002`.
- **Approval:** one `rehearsal` approval by `claude-code` (FRICTIONAL.md
  entry 4), recorded through the CLI with that digest.
- **The mutation:** a CONSTRUCTED later snapshot of the source. JS4 run
  `20261130T121146Z`'s six evidence files are **copied** into this repo's
  git-ignored `evidence/` (JS4's files are never touched), and one
  sentence is appended to gitlab `8738179002`'s content, in Greenhouse's
  escaped-HTML form: *"This position is not eligible for visa
  sponsorship."* The snapshot's run report is marked `"constructed": true`
  and dated at trigger time: it stands for "a person authorized a re-check
  and the board had edited the posting". It is not evidence about the real
  board. The trigger verifies the sentence is present in JS3's `field_text`
  of the mutated posting before running anything, so a mutation that
  silently failed cannot pass as a catch.
- **Controls:** the same snapshot with no edit, and the real 7-day-old
  source.

## Specific predictions

| # | Scenario | Real gate predicts | Why |
|---|---|---|---|
| P1 | Real source (179+ h old), no edit | **DEFER** (`fresh` fails); `digest` **passes** | Nothing changed; the evidence is just old. This is the register's deferral case. |
| P2 | Fresh snapshot, no edit | **EXECUTE** (dry run) | The control that shows the approval and digest are otherwise valid; without it, a REFUSE in P3 could be caused by anything. |
| P3 | Fresh snapshot, `8738179002` edited | **REFUSE** on `digest`; approved `5ddf5aa2…` ≠ recomputed; **changed items = exactly `gitlab:8738179002`**; nothing delivered | The core prediction. I also expect the rebuilt item's flags to change, because re-screening the edited text now finds an authorization mismatch. |
| P4 | Real stale source, **proposal file** edited (item text of `8556658002` changed, stored `digest` left alone) | **REFUSE** on `digest` (presented ≠ approved), even though the source is unchanged; REFUSE outranks the stale DEFER | The other side of the binding (FRICTIONAL.md entry 5). |
| P5 | Fresh snapshot, whitespace-only edit to `8738179002` | **EXECUTE** (dry run): no false alarm | Canonicalization collapses whitespace on both sides. |
| P6 | Fresh snapshot, HTML-entity-only edit to `8738179002` (an `&amp;amp;` where the original has `&amp;`, or `&#39;` for `'`) | **Less sure.** I predict **no digest change** for a pure entity re-encoding, because JS3's `field_text` unescapes twice before anything is hashed. If the posting has no character the edit can re-encode, the trigger must say "not run", not count it. |

**Wrong gates on the same scenarios** (W1 timestamp, W2 stored digest, W3
proposal file only; all share the real gate's other checks):

| | P3 (posting edited upstream) | P4 (proposal file edited) |
|---|---|---|
| W1 | **EXECUTE**: delivers the edited posting | DEFER (stale), would EXECUTE once fresh |
| W2 | **EXECUTE**: delivers the edited posting | DEFER (stale), would EXECUTE once fresh |
| W3 | **EXECUTE**: delivers the edited posting | REFUSE (it hashes the file) |

For P3 the wrong gates' deliveries go to `logs/trigger/wrong_gate_outbox/<gate>/`,
never to `outbox/`, and the trigger checks whether the delivered text came
from the edited posting. The concrete failure mode is that file existing.

## What would prove me wrong

- P3 returns anything but REFUSE, or names a changed item other than
  `gitlab:8738179002`, or anything is written to `outbox/` in P3.
- P2 or P5 returns REFUSE (the check is over-sensitive, and every real
  re-check would refuse).
- Any wrong gate refuses P3 (my model of the wrong gates is wrong, and so
  maybe is my model of the real one).
- P1 returns anything but DEFER with `digest` passing.

---

## Outcome

*(Appended by the trigger run; see below this line only.)*
