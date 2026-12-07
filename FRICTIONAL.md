# FRICTIONAL.md — what broke, changed, or needed a judgment call during the JS5 build

A dated log of real events, each traceable to a commit, a log file or a test.
Built overnight 2026-12-07/08 (UTC) by Claude Code while Om was away. Om has
not reviewed any of it yet.

"Source of fix" is **Claude Code**, **Om**, or **Om accepting/modifying a
Claude Code proposal**. Entries marked **DECISION WITHOUT OM** are calls I made
and flagged rather than stall on; each says what I chose, why, and how to
reverse it.

---

## 1. DECISION WITHOUT OM: no network at all, so tonight's real source is 7 days old

- **Date:** 2026-12-07
- **Choice:** The overnight rule says "no API calls without me". JS4's
  SOURCES.md records the same rule as "no *Claude* API calls", and JS4 ran
  live board collections under it. JS5's wording drops "Claude", so I took
  the stricter reading: no board API either. The newest real evidence is JS4
  run `20261130T121146Z` (2026-11-30T12:11:46Z), read in place.
- **Consequence:** with a 72 h freshness rule (APPROVAL.md section 3), no real
  proposal can EXECUTE tonight. The gate returns DEFER and asks a person to
  authorize a live re-check. That is the register's real deferral case
  (REGISTER.md section 5), not a workaround.
- **To reverse:** Om runs the `[live]` command in README.md (JS2's loop,
  6 requests, allow-listed hosts) and re-runs the gate.

## 2. DECISION WITHOUT OM: a local git repository

- **Date:** 2026-12-07
- **Choice:** The folder was not a git repository. "Commit this prediction
  before writing the trigger code" and "keep this removal in the history"
  need one, so I ran `git init` here. No remote was added; nothing was
  pushed. Author is the machine's configured git identity (Om Raut), as in
  JS1–JS4; every commit was made by Claude Code.
- **To reverse:** `rm -rf .git`.

## 3. Found while planning: Om's two "relevant" picks are location-mismatched by the ATS field

- **Date:** 2026-12-07
- **What:** In JS4 run 2, filter v1.1.0 keeps 7 postings; Om hand-judged 2 of
  them relevant (H01 gitlab `8940982002`, H02 gitlab `8704363002`; JS4
  `logs/worker_b_hand_worksheet_judged.md`). Their Greenhouse
  `location.name` fields are `Bangalore, India` and `Remote, Canada; Remote,
  Poland; Remote, United Kingdom`. Priya is in Boston and needs sponsorship.
  Om's labeling rule judged role and level, not location, and JS4 kept the
  location standard strict (body text only), so neither project saw this.
- **What was changed:** nothing in JS3/JS4. JS5's screen reads the ATS field
  (PLAN.md section 3). The evaluation set uses it as the location label and
  marks that label "easy" (same field as the screen).
- **Still open:** whether Om agrees the ATS field should override his
  relevant verdicts. That is his call.

## 4. DECISION WITHOUT OM: the rehearsal approver is `claude-code`

- **Date:** 2026-12-07
- **Choice:** Step 3 says "approve a real shortlist" overnight, and only Om
  may approve. I did not write approvals in Om's name. A separate mode,
  `rehearsal`, accepts only the approver `claude-code` and can only deliver
  to `outbox/rehearsal/`; a rehearsal approval never counts for a `live`
  execution (PLAN.md R6, tested).
- **To reverse:** delete the `rehearsal` row from `register.json` and
  REGISTER.md; the gate then refuses every rehearsal approval.
