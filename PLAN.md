# PLAN.md — Job-Search Agent 5: The Gate, the Register, and the Supervised Run

**Om Raut** · INFO 7375, Fall 2026 · due 2026-12-13 · drafted 2026-12-07 (UTC)
by Claude Code, overnight, before any code. A self-review follows in its own
commit (section 10).

## 0. What JS5 adds, in one paragraph

JS1–JS4 built an agent that collects postings (JS2), filters and grounds them
(JS3), and checks its own claims and remembers what was live (JS4). None of
them asks a person before acting. JS5 adds the step between "the agent has a
shortlist" and "the agent does something with it": a **proposal** with exact
content, a **human approval bound to that content by a digest**, and a **gate**
that recomputes the digest from the current source before it lets the one
permitted action run. Around it: an **AI-use register** (what data, who owns,
what is never allowed), a **controlled failure** (a posting changes after
approval), a **claim-to-evidence graph**, and the ten-document packet.

## 1. Inputs (all read in place, none modified)

| Input | Where | Used for |
|---|---|---|
| Persona | `$JS1_ROOT/resume.json` (Priya Nair, `"fictional": true`) | location, sponsorship need, years |
| Latest real postings | JS4 run `20261130T121146Z`: `logs/run_…json` + `evidence/*_20261130T121146Z*.json` | the source pool and the "current source" |
| Liveness history | JS4 `state/memory.json` (v3, 1,316 live / 89 gone) | dead postings |
| Filter | JS3 `js3.filter_v110` (rules 1–4), via JS4's `js4.postings.load_run` | keyword + level screen |
| Authorization sentences | JS4 `js4.checks.locate_work_authorization`; JS4 `logs/authz_20261130T091131Z.json` (14 real Claude labels) | authz screen + its cross-check |
| Om's hand verdicts | JS4 `logs/worker_b_hand_worksheet_judged.md` (H01–H07), JS3 `logs/reject_audit/*_draft.md` | evaluation ground truth for fit, **never** a screen input |

**No network.** The overnight rule is "no API calls without me". I read it
strictly: no Claude API and no board API. The newest real evidence is
therefore 2026-11-30T12:11:46Z, seven days old tonight. That fact is not
worked around; it becomes the real deferral case (section 6).

## 2. The one action, and what is never an action

The agent may do exactly one thing once a proposal is approved:
**`deliver_shortlist`** — write the approved shortlist to
`outbox/delivery_<digest12>.md` for Priya to read. It applies to nothing, emails
nobody and fetches nothing. Every other action name is refused, and the
never-list (apply, email, message, scrape beyond the allow-list, store another
person's data) is refused by name with the reason "never-list".

Rehearsal approvals (section 5) deliver to `outbox/rehearsal/` with a banner,
never to `outbox/`.

## 3. The screen (builds the proposal)

Per posting, in this order, each producing `keep`, `skip:<reason>` or
`needs_decision:<reason>`:

1. **live** — present in the current source run. Absent → `skip:dead`.
2. **filter** — JS3 v1.1.0 `relevant`. Otherwise → `skip:filter:<JS3 reason>`.
   This is where keyword-only matches are supposed to die (rule 2 sales titles,
   rule 4 years/seniority/management).
3. **location** — ATS location field (Greenhouse `location.name`, Lever
   `categories.location`) must name Boston/MA, or a US-remote form
   ("Remote, United States", "Remote - US", "US - Remote", "Remote-US",
   "United States"). Otherwise → `skip:location`. Missing → `keep` with flag
   `location_unverified`.
4. **authorization** — over the sentences `js4.checks.locate_work_authorization`
   finds: an explicit citizenship / no-sponsorship / "unable to sponsor"
   requirement → `skip:authorization`; an existing-eligibility requirement or
   a "particularly interested in applicants who have a current right to work"
   preference → `needs_decision:authorization` (Priya needs sponsorship; whether
   that wording excludes her is a judgment the agent may not make); nothing
   matched → `keep` with flag `sponsorship_not_mentioned`.

Om's hand verdicts are **not** a screen input. They are the ground truth the
screen is scored against; using them in both places would make the score
circular.

## 4. The proposal and its fingerprint

A proposal is a JSON file `state/proposals/<proposal_id>.json`:

- `action`: `deliver_shortlist`
- `scope`: `{"boards": [...], "source_run": "<stamp>", "as_of": "<run time>"}`
- `expires_at`: created + 48 h
- `items`: at most **ATTENTION_BUDGET = 5** kept postings, each with board, id,
  url, title, ATS location, the full normalized text (JS3 `field_text`), the
  screen's flags
- `deferred`: kept postings beyond the budget — id + reason `over_budget` —
  queued, never dropped
- `needs_decision`: postings the agent may not decide, with the sentence
- `skipped`: counts by reason (ids listed in the log, not the proposal)
- `digest`: sha256 of the canonical form (below), written for display only

**Canonical form.** `json.dumps(obj, sort_keys=True, separators=(",", ":"),
ensure_ascii=False)` over `{action, scope, expires_at, items, deferred ids,
needs_decision ids}`, where every text field is Unicode-NFC-normalized and
whitespace-collapsed. `created_at`, `digest` and `skipped` are **outside** the
digest (metadata). A content change anywhere in an item changes the digest; a
whitespace-only change does not. Per-item digests are also computed so a
mismatch can say *which* item changed.

## 5. Approvals

Append-only `state/approvals.jsonl`. An `approve` record: `approval_id`,
`proposal_id`, `digest` (the digest the approver saw), `approver`,
`mode` (`live` | `rehearsal`), `approved_at`, `expires_at` (≤ 24 h after
approval and ≤ the proposal's own expiry), and `decisions` for every
`needs_decision` id (`include` / `exclude`). A `revoke` record names an
`approval_id` and who revoked it.

**Who may approve.** From `register.json` (machine copy of REGISTER.md's owner
table): `live` approvals only by `om`; `rehearsal` approvals only by
`claude-code`, and a rehearsal can only ever deliver to `outbox/rehearsal/`.
Identity is *asserted*, not authenticated (there is no login on a laptop);
that is a stated limit, not a hidden one.

## 6. The gate: four exit states

`gate.decide(proposal_path, now, source_run)` runs every check, records each
result, and returns one exit state by precedence
**REFUSE > ESCALATE > DEFER > EXECUTE**:

| Check | Fails → |
|---|---|
| action is `deliver_shortlist` (never-list by name) | REFUSE |
| an approval exists for this proposal, approver allowed for its mode | REFUSE |
| approval not revoked | REFUSE |
| `now` < approval expiry and < proposal expiry | REFUSE |
| **recompute** the digest from the current source (re-load every item from `source_run`, re-canonicalize) == approval's digest | REFUSE (shows both digests and which items differ) |
| every item still present in the current source | REFUSE |
| every `needs_decision` id has a decision in the approval | ESCALATE |
| owner pause file `state/PAUSED` absent | DEFER |
| current source's fetch time within **FRESHNESS = 72 h** of `now` | DEFER: "stop and ask a person to authorize a live re-check" |

Only EXECUTE calls `deliver_shortlist`. The recomputation reads the posting
text again from the evidence files, not from the proposal; a proposal file that
was edited and a source posting that changed are both mismatches.

**The real deferral case.** Tonight the only real source is seven days old, so
the gate on the real proposal *must* return DEFER. That is the honest output,
and it is the register's deferral case.

## 7. Evaluation set (built to embarrass the screen)

`eval/eval_set.json`, fixed before the screen is run on it:

- **Real keyword pool:** every posting in JS4 run 2 with ≥ 2 of JS3's 6 skill
  words (rule 1) — whatever that count is.
- **Real dead:** every posting with ≥ 2 skill words in JS3's run
  `20261121T132140Z` that JS4 memory v3 marks `gone`.
- **Real authorization mismatches:** JS4's 4 `requires_existing_authorization`
  postings (easy skips; they fail the filter first, and I will say so).
- **CONSTRUCTED** (labeled in the id, `CONSTRUCTED-…`): genuinely good
  postings (Boston or US-remote, ≤ 2 years, Python/RAG/LLM work), and
  adversarial near-misses — a perfect fit with "must be a U.S. citizen", a
  perfect fit on-site in London, keyword-stuffed non-engineering roles, an
  unclear "right to work" preference.

Each item has an **expected** outcome and a named **label source**: Om's hand
verdict where one exists; JS4 memory for dead; the ATS field for location;
JS4's Claude authz label for authorization; my own reading (labeled as such)
for the rest. Reported: skip rate overall (target ≥ 50%), per category, and
the confusion against expected, with the "easy" items (screen and label read
the same field) separated from the "hard" ones (label from an independent
source).

## 8. The controlled failure (Step 3)

`PREDICTION.md` is written and committed **before** any trigger code. The
trigger then: builds the real proposal, records a rehearsal approval, builds a
**CONSTRUCTED later snapshot** of the source in which one shortlisted posting's
text has a realistic edit, and runs the real gate and the 3 wrong gates on
(a) the unchanged source, (b) the changed source, (c) an edited proposal file.
Outcome appended below the unchanged prediction.

## 9. Files and order of work

`js5/`: `deps.py`, `canon.py`, `screen.py`, `proposal.py`, `approvals.py`,
`gate.py`, `deliver.py`, `wrong_gates.py`. `tests/`: one file per module,
**written and run failing first**, logs saved. `tools/`: fingerprint, eval
runner, trigger, claim checker, link checker. Docs: APPROVAL.md (before gate
code), REGISTER.md + `register.json`, PREDICTION.md, CLAIMS.md, `packet/`
(ten documents), AUDIT-NOTE.md, SIGNOFF-DRAFT.md, FRICTIONAL.md, README.md.

Order: PLAN → self-review → APPROVAL.md → failing tests → code → 3 wrong
gates caught → eval run → REGISTER → prediction → trigger → claims graph
(with an orphan removed in its own commit) → packet + link check → audit
prediction → cold review → gap account → sign-off scaffold → end fingerprint.

## 10. Self-review

(Next commit.)
