# SIGNOFF.md — Agent Reliability Audit

## Checked
* I used a separate script to recount the dev verdicts from ledger.jsonl. Every posting matched the report.
* I ran shasum -a 256 on the dev report and ledger. The hashes started with 94381458 and 73975444, which matched what the run printed. The copies in published/ matched too.
* I edited the real dev report locally with zero live calls. I saw publish refuse and checked that it hadn't created published/. I checked A17 against the ledger myself. The edited report said pass^k was true, but three of the five verdicts were wrong. (logs/07, 3960034)
* I ran the full suite and read logs/00 and logs/08. The early tests failed on missing behavior with zero collection errors. They passed after implementation.
* I ran a fresh clone on my machine. I got 110 passing tests and the replay matched the dev report. (logs/09)
* I read the stranger-run output. That's where I picked up the Git prerequisite and the stub-budget limit. I checked that her name was gone from the corrected log after the first version failed that check. (STRANGER-RUN.md, bbdb000)
* The freeze is recorded at c62ca61, before the held-out run. I ran curl checks to confirm access and resumed only after one succeeded.

## Not checked
* I haven't read auditor/ line by line. Claude Code wrote it. My checks were through tests and runs.
* D23–D38 are still pending my review.
* I reused my JS3 and JS4 labels. I haven't reread all 91 postings and labeled them again.
* I saw the runs happen. I haven't independently verified the API origin of every saved reply.
* I haven't personally opened the vendored prompt diff or checked the licenses in SOURCES.md.
* I haven't opened every packet link and checked what the target says. The script checked file existence.

## Not claiming
* I can't say the prompt change helped A17. It went from five wrong to three wrong, and I don't know why.
* All four dev faults came from one posting. My results are limited to the model, prompt, and postings I ran.
* The Palantir posting whose ID starts with 26e23f5d was wrong five times with zero flips. A stable verdict can still be wrong.
* I was the only labeler. I rejected H07 over the two-year minimum, and another person might weigh that differently.
* The gate shows the hashes matched. What I actually read is something I have to account for myself.
* Six held-out slots failed with billing errors, so I have no judge verdicts for them. The held-out agreement is 89 of 100 including those six, or 89 of the 94 calls the judge actually answered.

* I'm not claiming either model is the better judge. On the 18 postings both answered fully, the difference is one malformed reply, and both missed the same posting.

## Signed or withheld
Withheld for now. I stand behind the checks above, and I still owe myself a review of D23–D38 before I sign.
