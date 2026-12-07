# REGISTER.md — AI-use register for Job-Search Agent 5

Written 2026-12-07 (UTC) by Claude Code. **Owner: Om Raut.** Nothing in this
register is in force until Om reviews it; until then it describes what the
code enforces tonight. Sections 2 and 3 have a machine copy,
`register.json`, which the gate reads; `tests/test_register.py` fails if the
two disagree.

## 1. What this agent is

A job-search agent for **Priya Nair, a fictional persona** (JS1
`resume.json`, `"fictional": true`). It screens public job postings, proposes
a shortlist, and — only after an approval that passes the gate
(APPROVAL.md) — writes that shortlist to a local file. It never contacts
anyone and never applies to anything.

## 2. Owners: who decides, who can stop it

| Party | approve live | approve rehearsal | pause | revoke |
|---|---|---|---|---|
| `om` | yes | no | yes | any approval |
| `claude-code` | no | yes | no | own rehearsal approvals only |

- **Om Raut (`om`) is the owner.** He decides what the agent may do: this
  register, `register.json`, the numbers in APPROVAL.md section 3, and every
  `live` approval. He is the only party who can pause the agent
  (`python3 -B -m js5.cli pause --by om`, which creates `state/PAUSED`; the
  gate then returns DEFER for everything) and the only one who can revoke
  any approval.
- **Claude Code (`claude-code`)** built JS5. It may record `rehearsal`
  approvals only, which deliver only to `outbox/rehearsal/` and never count
  for a live execution (FRICTIONAL.md entry 4). It cannot pause or unpause.
  **A rehearsal delivery names real postings** (titles, urls) without Om
  having seen them: it is a local file under a REHEARSAL banner, sent
  nowhere, but it is the agent acting on its own approval (audit note R8).
- **"Delivers once" means once per digest per mode**: the same content may
  be delivered once to `outbox/rehearsal/` and once to `outbox/` (audit
  note R10).
- **The clock on the acting path is real.** `execute` and live `approve`
  take no `--now`; the gate refuses an approval dated before its proposal
  (audit note R1). Python code that calls `js5.gate` directly still passes
  its own `now`: the library is a pure function of its inputs, and the CLI
  is the only supported way to act.
- **Identity is asserted, not authenticated.** `--as om` is a string. On one
  laptop with one user there is no login to check; anyone with shell access
  can type it. The register's protection is the record (every approval and
  gate decision is appended to `state/approvals.jsonl` and
  `state/gate_log.jsonl`), not a lock.

## 3. Never-list: things the agent may never do

| Never | How it is enforced in code, tonight |
|---|---|
| `apply` to a job | No apply code exists. The gate refuses any proposal whose action is not `deliver_shortlist`, and names never-list actions as such (`tests/test_gate.py::ExitStates.test_never_list_action_refused_by_name_even_if_approved`). |
| `email` anyone | No mail or network module is imported anywhere in `js5/` (`tests/test_register.py::NeverList.test_no_network_or_mail_modules`). |
| `message` anyone | Same: no network code in `js5/`. |
| `scrape` beyond the allow-list | `js5/` makes no network requests at all. Board data comes only from JS2's loop (allow-list `boards-api.greenhouse.io`, `api.lever.co`, enforced by JS2's `check_url`), read from JS4's committed evidence. |
| `store_third_party_data` (store another person's data) | Proposals store posting text with email addresses and phone numbers redacted, by the same function that computes the digest (`js5/canon.py`; `tests/test_canon.py::Redaction`). The only person-profile is Priya, who is fictional. |

## 4. Data: every source and file this project touches

Classes: **public** (published by an employer on a public job board),
**synthetic** (invented for this project), **personal** (about a real,
identifiable person).

| Data | Class | Where it is stored | Retention | Deletion |
|---|---|---|---|---|
| Priya's `resume.json` (JS1) | synthetic | `~/Desktop/js1-contract-and-watch/`, read in place, never copied | JS1's | not JS5's to delete |
| JS4 run `20261130T121146Z` raw board responses | public | JS4 `evidence/`, read in place (sha256 per file recorded by `js5/source.py`) | JS4's | not JS5's to delete |
| JS3 run `20261121T132140Z` raw board responses (dead pool) | public | JS3 `evidence/`, read in place | JS3's | not JS5's to delete |
| JS4 `state/memory.json`, `logs/authz_*.json`, `logs/run_*.json` | public + model output | JS4, read in place | JS4's | not JS5's to delete |
| Om's hand verdicts (JS4 `logs/worker_b_hand_worksheet_judged.md`, JS3 `logs/reject_audit/*_draft.md`) | personal (Om's own work and opinions) | JS3/JS4, read in place; used only as evaluation labels; short reasons quoted in APPROVAL.md section 9 | JS3/JS4's | not JS5's to delete |
| `eval/constructed_postings.json` | synthetic | this repo | with the repo | `git rm` |
| `eval/eval_set.json`, `logs/eval_result.json` | public + synthetic + Om's labels | this repo | with the repo | `git rm` |
| `state/proposals/*.json` | public (posting text, redacted) | this repo | with the repo; a proposal expires after 48 h but the file is kept as a record | `git rm` |
| `state/approvals.jsonl`, `state/gate_log.jsonl` | records: approver ids (`om`, `claude-code`), digests, times | this repo, append-only | with the repo | `git rm` (removes the audit trail; Om's decision) |
| `state/current_source.json`, `state/queue.json`, `state/last_proposal.json`, `state/PAUSED` | pointers and ids | this repo | overwritten in use | delete the file |
| `outbox/` deliveries | public (titles, urls, locations) | this repo; tonight only `outbox/rehearsal/` | with the repo | `git rm` |
| `evidence/` (the trigger's CONSTRUCTED snapshots) | public text: **four full, unredacted copies** of JS4 run 2's raw responses (about 59 MB together: `unchanged`, `edited`, `whitespace`, `entity`), one with a constructed edit; their `pointer.json` files and several logs hold **absolute paths that include the local username** (audit note R9) | this repo, **git-ignored**, regenerated by the trigger | until the next run | `rm -r evidence/` |
| `logs/` | derived | this repo | with the repo | `git rm` |
| git history | personal: author name and email on each commit (Om's machine identity) | local `.git` only; **never pushed by Claude Code** | with the repo | `rm -rf .git` |

**Retention is proposed, not decided.** "With the repo" means until Om
deletes the repository or the course ends. Om sets the real retention.

## 5. People whose data touches this project

**None beyond the fictional Priya Nair.** Why that holds, and where it is
weakest:

- **Priya is fictional.** `resume.json` says so (`"fictional": true`), its
  email is `@example.com` and its phone is a 555 number.
- **No applicant, recruiter or contact data is collected.** The agent sends
  nothing and receives only public postings.
- **Posting text is written by employers and can name people.** In the real
  source, `tools/pii_scan.py` finds **1 email address and 0 phone numbers**
  in the raw text of 1,316 postings (`logs/09_pii_scan.txt`). Stored
  proposals redact both. **Names are not redacted**: a posting that names a
  hiring manager carries that public name into a proposal. This is the
  register's weakest point, and it is stated rather than solved.
- **Redaction happens before hashing**, so a change that only swaps one
  email address or phone number for another does not change the digest and
  would not be caught by the gate (audit note R11). It is the price of not
  storing contact data; Om should know it exists.
- **Om is the owner, not a data subject of the agent.** His name and email
  appear in git metadata and his hand verdicts are used as labels; both are
  his own work, used with his direction.

## 6. The real deferral case: "stop and ask a person"

**When the only evidence about the postings is older than 72 hours, the gate
returns DEFER and asks a person to authorize a live re-check.** It is the
gate's `fresh` check (`js5/gate.py`, fail state `DEFER`), not prose:

- Tonight the newest real evidence is JS4 run `20261130T121146Z`, fetched
  2026-11-30T12:11:46Z. JS5 makes no network calls (FRICTIONAL.md entry 1),
  so the agent cannot refresh it itself.
- On the real proposal, the gate's honest output is DEFER, with the detail
  "stop and ask a person to authorize a live re-check" (`logs/11`).
- Why it must be a person: re-fetching means calling the boards' APIs, which
  this build may not do without Om. If the agent refreshed and re-approved
  on its own, the approval would describe a list Om never saw.

The register's second person-only exit is **ESCALATE**: a posting whose
authorization wording the agent may not interpret for Priya (for example
"particularly interested in applicants who have a current right to work in
the United States") must be decided by Om, posting by posting, inside the
approval (`decisions`).

## 7. How to stop, undo or delete

- Pause everything: `python3 -B -m js5.cli pause --by om` (undo: `unpause --by om`).
- Withdraw an approval: `python3 -B -m js5.cli revoke <approval_id> --by om`.
- Remove a delivery: delete the file under `outbox/`; nothing was sent anywhere.
- Delete everything JS5 holds: delete this folder. The siblings are untouched.
