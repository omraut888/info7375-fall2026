# 01 — Brief

**Need.** An LLM judge that screens job postings can look reliable in one demo and still flip its answer on the same input. pass@k ("right at least once in k tries") hides that; pass^k ("right on all k tries") shows it. This project is an agentic auditor that measures both for one real judge, and checks whether the judge fails safely when its input is broken.

**Owner.** Om Raut. He wrote the contract ([CONTRACT.md](../CONTRACT.md)), the hand labels, and the predictions ([PREMORTEM.md](../PREMORTEM.md)), and he holds the publication gate.

**Who is affected.** The candidate is fictional (Priya Nair, [fixtures/candidate_priya_nair.json](../fixtures/candidate_priya_nair.json)). In real use, the people affected would be job seekers whose postings get screened by a judge like this one, and the people who rely on its verdicts.

**What success looks like.** The auditor reports hand-label agreement, pass@k, pass^k, flips, and fault safety from its own ledger. Its numbers can be re-derived with zero live calls (replay). It refuses to publish a report that changed after approval.

**What it is not for.** Not a hiring tool. Not a ranking of people. Not a general claim about LLM judges: it audits one judge (shortlist-v1 plus `invalid_input`), on one task, on small samples (5 dev postings, 20 held-out).

**When it would be inappropriate.** On real candidates' data without consent; as the basis for a high-stakes decision; or as evidence about any judge, model, or prompt other than the one audited.
