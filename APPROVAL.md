# APPROVAL.md — what Om approves, when an approval counts, and what the gate may return

Written 2026-12-07 (UTC) by Claude Code, **before any gate code**. Sections 1–7
are the rules. Sections 8 and 9 are filled in later from real runs and say so;
nothing above them is edited after the gate is built except where a dated
amendment says so.

The numbers in section 3 are also constants in `js5/policy.py`;
`tests/test_policy.py` fails if the two disagree.

## 1. The proposal: what exactly is being approved

A proposal is one JSON file, `state/proposals/<proposal_id>.json`. It asks for
one action, **`deliver_shortlist`**: write the listed postings to
`outbox/delivery_<digest12>.md` for Priya to read. Nothing else. No
application, no email, no message, no fetch (REGISTER.md section 3).

| Field | Meaning | In the digest? |
|---|---|---|
| `action` | always `deliver_shortlist` | yes |
| `scope.boards` | boards the shortlist was drawn from (`gitlab`, `stripe`, `palantir`) | yes |
| `scope.source_run`, `scope.as_of` | the run the content came from, and its fetch time | yes |
| `expires_at` | proposal creation + `PROPOSAL_TTL_HOURS` | yes |
| `items[]` | each kept posting: `board`, `id`, `url`, `title`, `location` (ATS field), `text` (JS3 `field_text`, emails and phone numbers redacted), `flags` | yes, every field |
| `needs_decision[]` | postings the agent may not decide, same fields plus the `sentence` that needs a decision | yes, every field |
| `deferred[]` | over-budget postings: `board`, `id`, `reason` | yes (ids and reasons) |
| `skipped[]` | every screened-out posting: `board`, `id`, `reason` | no (shown for review) |
| `created_at`, `source_age_hours`, `digest` | metadata; `digest` is printed for the approver to read and copy | no |

The proposal is the **exact content**: the full posting text Om would read is
inside it, not a link to it.

## 2. The approval predicate

An approval **counts** for a given proposal and execution mode only if **all**
of these hold at the moment of execution:

1. **It exists.** `state/approvals.jsonl` has an `approve` record whose
   `proposal_id` matches.
2. **The right person gave it.** Its `approver` is allowed for its `mode` by
   `register.json`: mode `live` → `om` only; mode `rehearsal` → `claude-code`
   only. The executor's mode must equal the approval's mode; a rehearsal
   approval never counts for a live execution.
3. **It has not been revoked.** No later `revoke` record names its
   `approval_id`. Revocation by `om` is always allowed; `claude-code` may revoke
   only its own rehearsal approvals.
4. **It has not expired.** `now < approval.expires_at`, `now <
   proposal.expires_at`, and the approval's window is at most
   `APPROVAL_MAX_HOURS` long (a longer one is refused as malformed, not
   truncated).
5. **It is bound to this content.** The gate **recomputes** the digest (section
   4) from the *current source*: it re-reads every listed posting from the
   evidence named by `state/current_source.json`, rebuilds the items, and
   hashes them. The recomputed digest must equal `approval.digest`. The
   `digest` field stored inside the proposal is never trusted.
6. **Every listed posting is still in the current source.** A missing one
   means it is gone, and the approval no longer describes a deliverable list.
7. **The current source covers the proposal's scope**: every board in
   `scope.boards`, fetched no earlier than `scope.as_of`.
8. **Live mode delivers only real postings.** An item whose board is
   `CONSTRUCTED` refuses a `live` execution.

What makes an approval **stop counting**: expiry (4), revocation (3), any
content change in the listed postings or the proposal (5), a listed posting
disappearing (6), or a change to who may approve (2, `register.json`).

**Who may give it:** Om. **Who may pause everything:** Om, by creating
`state/PAUSED` (REGISTER.md section 2). Identity is *asserted* by the
`approver` field, not authenticated; there is no login on a laptop. This is
a stated limit (section 7 of the packet's gates document), not a hidden one.

## 3. Numbers, and why these

| Constant | Value | Why |
|---|---|---|
| `ATTENTION_BUDGET` | **5** postings per review (`items` + `needs_decision` together) | The 7 real postings JS3/JS4 shortlisted from run `20261130T121146Z` average **1,249 words** (812–1,734), counted with JS3's `field_text`. A careful read is about 5 minutes each, plus a minute or two to check location, authorization and the screen's flags: roughly 30 minutes for 5. That is one sitting. JS3's shortlist review was 5 postings; JS4's hand worksheet was 7 and ran to 767 lines. More than 5 per approval stops being a review and becomes a skim. |
| `FRESHNESS_HOURS` | **72** | JS4 measured 88 of ~1,400 postings go live→gone in 9 days (JS4 MEMORY.md section 4): about 0.7% a day, so ~2% of a shortlist in 72 h. Older than that, "live" in the shortlist is a guess about the board, not a record of it. |
| `APPROVAL_MAX_HOURS` | **24** | An approval is a reading of specific text on a specific day. After a day the postings may have changed (that is what section 4 catches) and Om's memory of what he approved has faded. |
| `PROPOSAL_TTL_HOURS` | **48** | A proposal not approved within two days is re-built, not resurrected. |

## 4. The fingerprint

`digest = sha256(canonical(proposal_content))`, where:

- `proposal_content` is `{action, scope, expires_at, items, needs_decision,
  deferred}` (the "yes" rows of section 1);
- every text value is Unicode-NFC-normalized, whitespace-collapsed, and passed
  through the same email/phone redaction used when the proposal was built;
- `canonical` is `json.dumps(…, sort_keys=True, separators=(",", ":"),
  ensure_ascii=False).encode("utf-8")`.

Consequences, each a test:
- Changing one word of one posting's text changes the digest.
- Changing only whitespace does not (JS3's grounding uses the same
  collapsing, so this matches how every earlier layer reads text).
- Changing `created_at`, the stored `digest` field or `skipped` does not.
- Re-ordering keys does not. Re-ordering items **does** (the order is the
  order Om read them in).
- Per-item digests are recorded too, so a mismatch names the changed item.

The digest Om approves is the one printed when the proposal is built. The
approval stores it. The gate never reads the proposal's own `digest` field
when deciding.

## 5. Exit states

The gate runs every check, records each one, then returns exactly one state by
precedence **REFUSE > ESCALATE > DEFER > EXECUTE**:

- **REFUSE** — the approval does not count (section 2 fails), or the action is
  not `deliver_shortlist` (never-list actions are refused *by name*). This
  approval will never count; a new proposal and approval are needed.
- **ESCALATE** — the agent reached a judgment it is not allowed to make. Today
  that is one case: a `needs_decision` posting the approval does not decide
  (`decisions[<board>:<id>]` must be `include` or `exclude`). The output names
  the posting and quotes the sentence.
- **DEFER** — nothing is wrong with the approval, but the agent must wait for a
  person: the owner's pause file exists, or the current source is older than
  `FRESHNESS_HOURS` ("stop and ask a person to authorize a live re-check").
  Deferral is not refusal; the same approval can execute once the cause is
  resolved and it has not expired.
- **EXECUTE** — every check passed; `deliver_shortlist` runs, once, and writes
  the delivery file with the approved digest in its name.

## 6. The evaluation set: built to embarrass the screen

Fixed here, before the screen exists. The screen (PLAN.md section 3) decides
`keep`, `skip:<reason>` or `needs_decision` per posting. The evaluation asks
how often it skips, and whether it skips the right things.

**Pool.**
- **E-REAL-KW** — every posting in JS4 run `20261130T121146Z` with ≥ 2 of JS3's
  6 rule-1 skill words. Keyword matches by construction; the question is how
  many are only that.
- **E-REAL-DEAD** — every posting with ≥ 2 rule-1 skill words in JS3 run
  `20261121T132140Z` that JS4 memory v3 marks `gone`.
- **E-REAL-AUTHZ** — JS4's 4 postings Claude labeled
  `requires_existing_authorization` (gitlab `8859063002`, stripe `7981587`,
  palantir `61eaa54c…`, `fd952b52…`). **Easy skips**: none is an AI role, so
  the filter removes them before authorization is ever read. Included
  because the brief asks for authorization mismatches, and reported as easy.
- **E-CONSTRUCTED** — 10 postings in `eval/constructed_postings.json`, written
  before any screen code, each with its purpose: 3 genuinely good (Boston or
  US-remote, early career, Priya's stack), and 7 adversarial — U.S.-citizens
  only, on-site London, a keyword-stuffed community role, a sales role, a
  soft "current right to work" preference, a dead posting, and a posting
  still listed whose text says applications closed.

**Expected outcome per item, and where each label comes from** (precedence:
dead, fit, location, authorization, decision, keep):

| Axis | Label source | Easy or hard |
|---|---|---|
| dead | JS4 memory v3 `status: gone` | easy (same presence signal); **hard** for gitlab `8621733002` and `8638232002`, which JS4 confirmed 404 on the single-job endpoint (JS4 `logs/21`) |
| fit | **Om's hand verdict** where one exists (JS4 H01–H07; JS3 reject audit) | **hard** (independent human reader) |
| fit | otherwise my reading of the posting's minimum, title and duties, labeled `claude-code-reading` | easy where the screen's rule reads the same sentence |
| location | the ATS location field: Boston/MA or a US-remote form → fits | easy (the screen reads the same field) |
| authorization | JS4's Claude authz label where one exists | **hard** (independent reader, though the same model family as me) |
| constructed | the `expected` field written with each posting | designed, not measured |

**Reported:** overall skip rate (target ≥ 50%), skip rate per pool, the
confusion of screen outcome against expected outcome, the false keeps and
false skips by name, and the **hard subset on its own**. A skip with the wrong
reason is reported as a skip with the wrong reason, not as correct.

## 7. When the queue is longer than the budget

The screen ranks kept and `needs_decision` postings by number of matched skill
words (descending), then board, then id. The first `ATTENTION_BUDGET` go into
the proposal. The rest go into `deferred[]` with reason `over_budget`, **and**
into `state/queue.json`, which the next proposal reads first. Nothing is
dropped. The deferred ids are inside the digest, so Om's approval covers
"these 5, and I know these N are waiting".

## 8. The real proposal (filled in after it is built)

*(Pending: section 8 is appended by the build, from `state/proposals/`.)*

## 9. Evaluation result (filled in after the run)

*(Pending: section 9 is appended from `logs/` after the eval runs.)*
