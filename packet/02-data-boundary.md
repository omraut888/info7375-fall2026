# 02 — Data boundary

| Source / file | Label | Notes |
|---|---|---|
| Job postings, [fixtures/postings.json](../fixtures/postings.json) | public | Public job-board postings collected in earlier coursework (JS3/JS4); each entry records its board and job id in `source`. |
| Hand labels (the `label` and `label_source` fields) | internal | Om's own relevance judgments, made before this project (JS3 reject audit, JS4 hand verdicts). |
| Candidate profile, [fixtures/candidate_priya_nair.json](../fixtures/candidate_priya_nair.json) | synthetic | The fictional persona Priya Nair. No real person's details. |
| Judge prompt, `auditor/judge_prompt.py` and [fixtures/provenance/](../fixtures/provenance/) | internal | Om's shortlist-v1 prompt from JS3, plus one added option (diff kept in provenance). |
| Run ledgers and reports, [runs/](../runs/) | model output + internal | Raw judge replies and the auditor's scoring. |
| Anthropic API key | secret, never stored | Read from the environment at run time only; never written to any file. `.gitignore` excludes `.env`. |
| Om's real résumé, contacts, transcripts | personal, excluded | Never read or copied. Inputs outside the fixtures are refused (test P3). |

**Retention.** Everything above (except the key) lives in this repository for the life of the course submission.

**Deletion.** Deleting a run folder removes that run's data. Known limit: the project budget is computed from the run ledgers that exist (D14 in [DECISIONS.md](../DECISIONS.md)), so a deleted run folder would hide its spend.

**Contesting a result.** No real person is assessed. If a posting's owner disputed a label, the label and its source are recorded per posting in `fixtures/postings.json` and can be corrected and re-audited.
