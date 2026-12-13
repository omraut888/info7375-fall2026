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

## 8. The real proposal (filled in 2026-12-07 from `logs/10_real_proposal.txt`)

**Proposal `p-20261207T233506Z-5ddf5aa2`**, file `state/proposals/p-20261207T233506Z-5ddf5aa2.json` (the full text Om
would read is inside it).

- **Digest to approve:** `5ddf5aa2cabcd945669d112a8229f4d0ae4878ccc766c0cee22c65df8d34dd4e`
- **Action:** `deliver_shortlist`. **Scope:** boards gitlab, stripe, palantir;
  source run `20261130T121146Z` fetched 2026-11-30T12:11:46+00:00.
- **Expires:** 2026-12-09T23:35:06+00:00. **Source age at proposal time:
  179.39 h** — already past `FRESHNESS_HOURS`, so this
  proposal can be approved but the gate will DEFER it until a person
  authorizes a live re-check (REGISTER.md section 6).
- **Screened:** all 1,316 postings in the source. **Skipped 1,314** (1,309 by
  JS3's filter v1.1.0, 5 by location). `needs_decision` 0, `deferred` 0.

| Posting | Title | Location (ATS) | Flags | Words | Item digest | URL |
|---|---|---|---|---|---|---|
| gitlab `8556658002` | Senior Applied AI Engineer, Enterprise AI | Remote, United States | sponsorship_not_mentioned | 1734 | `8bb5adde6d2b6b5a…` | https://job-boards.greenhouse.io/gitlab/jobs/8556658002 |
| gitlab `8738179002` | Senior Software Engineer, Security Factory: Code Security | Remote, Canada; Remote, United States | sponsorship_not_mentioned | 1444 | `f47baf2081b811f5…` | https://job-boards.greenhouse.io/gitlab/jobs/8738179002 |

**What a reviewer should know before approving it.** Both postings are
ones Om has already judged **not relevant** (JS4 H03 and H04, APPROVAL.md
section 9). The screen keeps them because neither fails a mechanical rule:
"Senior" is not one of JS3's seniority words, both are US-remote, and
neither mentions sponsorship. An honest review of this proposal ends in a
refusal; that is the gate doing its job, not failing it. Tonight it is
approved only in **rehearsal** mode, by `claude-code`, for the controlled
failure (PREDICTION.md).

## 9. Evaluation result (filled in 2026-12-07 from `logs/07_eval_run.txt`, `logs/eval_result.json`)

Run once, over the set committed in `54503f2` before `js5/screen.py` existed.
Nothing in the screen was changed after seeing these numbers.

**Skip rate: 34 of 42 = 81.0%** (target ≥ 50%). By pool:

| Pool | n | skip | keep | needs_decision |
|---|---|---|---|---|
| E-REAL-KW | 25 | 23 (92%) | 2 | 0 |
| E-REAL-DEAD | 3 | 3 | 0 | 0 |
| E-REAL-AUTHZ | 4 | 4 | 0 | 0 |
| E-CONSTRUCTED | 10 | 4 | 5 | 1 |

On the 32 real items alone: 30 skipped (94%).

**Agreement with the expected outcome:** 38 of 42 on outcome; 34 of 42 on
outcome *and* reason. Confusion (expected → screen): skip→skip 34,
keep→keep 3, needs_decision→needs_decision 1, **skip→keep 4**, keep→skip 0.
**Hard subset** (deciding label from an independent reader): 25 of 27.

**What embarrassed the screen (every disagreement, by name):**

1. **Two real false keeps, both judged by Om.** gitlab `8556658002` *Senior
   Applied AI Engineer* (Om: "they want someone who's already taken complex
   AI projects from figuring out the problem to shipping the solution on
   their own") and gitlab `8738179002` *Senior Software Engineer, Code
   Security* (Om: "substantial production Go or Rust experience and hands-on
   application security work"). Both pass JS3's rules 1–4 ("Senior" is not a
   seniority word; JS3 FILTER.md lists that as a known limit), both are
   US-remote, neither mentions sponsorship. **These two are the entire real
   shortlist** (section 8). The screen cannot see what Om saw.
2. **CONSTRUCTED-06, the keyword-stuffed community role, was kept**, as
   designed: all six skill words, no sales title word, no years minimum.
3. **CONSTRUCTED-10, still listed but "applications are no longer being
   accepted", was kept**, as designed: the screen's "live" means present in
   the source, and it does not read closure text (pinned by
   `tests/test_screen.py::ExpiredTextIsNotRead`).
4. **The 4 real authorization mismatches were skipped for the wrong
   reason.** All four fail rule 1 (0–1 skill words) before authorization is
   ever read. Predicted in section 6 ("easy skips"); counted here as
   reason-disagreements, not as authorization catches. **The screen's
   authorization rule was exercised on real text only through the
   cross-check below.**

**A finding the design did not anticipate: the budget ranks keyword
stuffing first.** Section 7 ranks by number of skill words. In the eval
proposal (`logs/07`), the 5 slots went to CONSTRUCTED-01 (6 words),
CONSTRUCTED-06 (6, the stuffed one), CONSTRUCTED-10 (5, the closed one),
CONSTRUCTED-02 (3), and CONSTRUCTED-08 (needs_decision). **CONSTRUCTED-03, a
genuinely good posting with 3 skill words, was deferred**, along with both
real false keeps. Nothing was dropped (all three are in `deferred[]`), but
the attention budget spent two of five slots on postings a reader would
reject at once, and pushed a good one to the next review. Not fixed
tonight: changing the ranking after seeing the eval would be tuning to the
test. Recorded for Om (FRICTIONAL.md entry 8).

**The authorization rule vs JS4's 14 real Claude labels** (JS4
`logs/authz_20261130T091131Z.json`): 10 of 14 agree on category.
- `not_about_work_authorization` (travel visas, the Visa card network) →
  screen `not_mentioned`: **5 of 5**.
- `unclear` (Palantir Singapore "particularly interested") → screen
  `unclear`: **5 of 5**.
- `requires_existing_authorization` → screen `mismatch` **1 of 4** (gitlab
  `8859063002`, "you must be a United States Citizen"); the other 3 →
  screen `unclear`, i.e. `needs_decision`. Two are Palantir's "What We
  Require Eligibility to work in the United States"; one is stripe
  `7981587`, where the located "sentence" is a whole run-together
  requirements section (the same splitter limit JS4 EVIDENCE.md check 4
  reports).
- **Direction of every disagreement:** the screen asks Om where Claude
  would have skipped. None of Claude's 4 hard requirements became a `keep`.

**What this evaluation does not show:**
- that the 3 good CONSTRUCTED postings resemble real good postings; no real
  posting in the pool was a good fit, so the screen's ability to *keep* a
  real good posting is untested;
- anything about the screen's location rule beyond the ATS strings in this
  pool (the label and the screen read the same field: "easy");
- independence of the 3 `claude-code-reading` fit labels (stripe `8338845`,
  `8399913`, `8417797`), which are mine.

### 9a. Amendment after the cold review (2026-12-07, audit note R3/R4; nothing above edited)

- **The skip rate is not evidence of the screen's judgment.** Every one of
  the 32 real items is expected `skip`, so a screen that skips everything
  agrees on **32 / 32** real items and **27 / 27** hard items; this screen
  agrees on 30 / 32 and 25 / 27 (`logs/07b_eval_run_with_baseline.txt`,
  `baseline_skip_all` in `logs/eval_result.json`). The screen beats the
  skip-everything baseline only on the 10 CONSTRUCTED items (8 / 10 vs
  6 / 10), which I wrote. The "≥ 50%" target was the brief's; meeting it
  says the pool is bad, not that the screen is good.
- **Precision on real keeps is 0 / 2.** Both real postings the screen kept
  (gitlab `8556658002`, `8738179002`) were expected `skip`, and they are the
  whole real shortlist.
- **18 of the 27 hard labels are Om's JS3 reject-audit labels, the data
  JS3's rule 4 was designed on.** JS5's screen *is* JS3's filter plus rule 4,
  so agreement on those items is partly agreement with its own training
  data. "Independent reader" meant independent of JS5, not of JS3.
- Not changed: the set, the screen, the labels. The amendment changes only
  what the numbers are claimed to show.

