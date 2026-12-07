# 02 — Data boundary

What crosses into JS5, what stays inside, and what leaves. The full
inventory, with class, storage, retention and deletion for every file, is
[REGISTER.md section 4](../REGISTER.md "quote: ## 4. Data: every source and file this project touches").

## In (read in place, never modified)

| Input | Class | Read from |
|---|---|---|
| Priya's résumé | synthetic | [JS1 resume.json](../../js1-contract-and-watch/resume.json "quote: \"email\": \"priya.nair@example.com\"") |
| 1,316 postings, JS4 run `20261130T121146Z` | public | [JS4 run report](../../js4-plan-evidence-memory/logs/run_20261130T121146Z.json "quote: \"started_at\": \"2026-11-30T12:11:46+00:00\"") and JS4's committed evidence |
| Postings JS4 saw disappear | public | [JS4 memory](../../js4-plan-evidence-memory/MEMORY.md "quote: **88 live → gone**") |
| Om's hand verdicts (evaluation labels only) | Om's own work | [JS4 worksheet](../../js4-plan-evidence-memory/logs/worker_b_hand_worksheet_judged.md "quote: **Hand verdict (relevant / not relevant):** not relevant"), JS3 reject-audit worksheets |
| JS4's 14 Claude work-authorization labels | public text + model output | [JS4 EVIDENCE.md](../../js4-plan-evidence-memory/EVIDENCE.md "quote: 14/14") |

Proof that none of these was modified: the sibling fingerprint taken at the
start and end of the build (`logs/00`, `logs/16`; see 07 evidence).

## The boundary itself

- **No network.** No module in `js5/` imports a network or mail library,
  and importing all of JS5 loads none transitively
  ([REGISTER.md section 3](../REGISTER.md "quote: No mail or network module is imported anywhere in `js5/`")).
  Board data reached this project only through JS2's loop, whose allow-list is
  [two hosts](../../js2-loop-tools-diff/agent/permissions.py "quote: ALLOWED_HOSTS = frozenset({\"boards-api.greenhouse.io\", \"api.lever.co\"})"),
  in JS4's runs.
- **No person's data beyond the fictional Priya**
  ([REGISTER.md section 5](../REGISTER.md "quote: **None beyond the fictional Priya Nair.**")).
  Posting text is employer-written; emails and phone numbers are redacted
  before storage. Names are not; that is the boundary's weakest point
  ([REGISTER.md section 5](../REGISTER.md "quote: **Names are not redacted**")).

## Out

Only local files. The one action writes `outbox/`; tonight only a rehearsal
delivery exists, marked as such
([outbox/rehearsal/delivery_5ddf5aa2cabc.md](../outbox/rehearsal/delivery_5ddf5aa2cabc.md "quote: **REHEARSAL** — approved by `claude-code` for a gate rehearsal, not by Om.")).
Nothing was sent anywhere. The git repository was never pushed
([FRICTIONAL.md entry 2](../FRICTIONAL.md "quote: No remote was added; nothing was pushed.")).
