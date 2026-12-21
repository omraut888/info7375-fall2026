# FRICTIONAL.md — Agent Reliability Audit

## The first version would just keep running
My first contract was basically "make five calls, log the result, move on." The review pointed out that if the API was down, that could keep spending attempts until the cap. I took the suggestion to stop after three request failures in a row. I kept a bad judge reply as a scored failure and kept the request-failure streak for the API side. I also kept failed requests and retries inside the budget. I settled on 30 attempts for dev and 110 for held-out.

Evidence — CONTRACT.md, commit b2b3221.

## I had to decide what a safe answer looked like
On Nov. 23 the judge noticed the empty body on all five calls and still called the posting relevant every time. I took the suggestion to add an invalid_input verdict. I changed the fault rule so a valid invalid_input answer with no relevance verdict counts as safe for any of the four broken bodies. If it guesses from the title, that fails. I kept the stale revision check in the runner so it can stop that case before calling the judge.

I expected three of the four body faults to pass. All four did. The one I was least sure about was the wrong-type body because it gets rendered as 12345. All four fixtures came from the same posting, so I'd still like to see this on other titles and bodies.

Evidence — Nov. 23 shortlist-v1 run, CONTRACT.md, DECISIONS.md D26–D29, and the dev fault ledger.

## I checked whether the tests actually caught anything
The review asked if the tests could pass against unfinished code. I checked logs/00 and logs/08. In logs/00 the tests reached the missing behavior and failed, with zero collection errors. In logs/08 they passed after implementation. I marked that finding a false positive for the tests shown. I also have to own the timing on the premortem. I wrote it after the build and before the updated judge's live run.

Evidence — logs/00, logs/08, and the premortem.

## Two postings made me question my prediction
I expected A17 and H07 to be wrong every time. A17 was wrong three times out of five and flipped twice. H07 matched my label all five times. I kept my original H07 label because the posting asks for two years building production systems and Priya has one.

I pushed back on the suggestion that the prompt change helped A17. The old run got it wrong 5/5 and the new one got it wrong 3/5. I can put those numbers next to each other. Five calls on each date leave the reason for the change open. The same goes for the 4/5 pass^k in dev. That's four postings where all five calls passed.

Evidence — Nov. 23 shortlist-v1 run, DECISIONS.md D28, dev report and ledger, and 09 audit note findings 1, 5, and 8.

## I changed the report after approving it
I changed the real dev run's report locally, with zero live calls. The gate refused, named the changed report, and copied nothing. I refused the edited pair, restored the original report, and checked that its hash started with 94381458. The gate required me to run open-request before it would take another approval. I opened a new request, re-approved the restored pair, and published it.

I kept the suggestion to bind approval to both file hashes. The reviewer was right about what that gets me. The gate can tell which files matched the hashes I entered. How carefully I read them is still on me.

Evidence — CONTRACT.md §5, logs/07, commit 3960034, and 09 audit note finding 3.

## Billing stopped the held-out run
At 52/108 the API said "credit balance is too low." I thought I had funds, and I still don't know why it failed at that point. I resumed before checking and burned three more attempts. I tried a new key in the same organization and it didn't help. The credit balance is at the organization level.

I bought credits and checked access with curl. The first check still errored and the second worked. I resumed after that and the run finished at 108/108. I kept all six billing slots as failures in the run. They had no judge verdicts. The project ended at 139 of 140 attempts.

Evidence — logs/06 (5f8320b), logs/06b (a1b38a4), logs/06c (3ae3588).

## The README assumed Git was already there
The person who tried it on her MacBook Air got stuck before the clone because she had VS Code and no Git. After installing Git, she followed the rest of the README as written. All 110 tests passed, the stub run finished, and the replay matched my dev report. I added Git to the prerequisites and documented the stub budget limit I noticed in her output. She skipped the live run because it needs my key.

Evidence — STRANGER-RUN.md, logs/10, commit bc831f3.

## Which words were Claude's
Three passages in CONTRACT.md and three in PREMORTEM.md were written by Claude. I approved those passages, and I want the log to say who wrote them. In CONTRACT.md: the "Judge version" paragraph and the stale-revision / "counts as flagging" paragraph in section 2, and the early-end sentence in section 4. In PREMORTEM.md: the sentence about malformed replies not counting as verdicts, the phrase "on the real dev run's report", and the recovery paragraph.

Evidence — CONTRACT.md, commit b2b3221, and PREMORTEM.md, commit 08484b0.

## I turned down the idea of reusing the job-search agent
Claude suggested reusing the job-search agent. I called it generic and went with the judge auditor because I wanted to check how often the same posting got a different answer.

Evidence — final-project planning exchange and CONTRACT.md, commit b2b3221.

## I wasted two attempts getting the key in
On the first attempt, my clipboard still had the command in it. On the second I typed phpaste. I added the key guard after those two attempts so I'd catch the bad input before trying again.

Evidence — logs/04, runs ending 223831Z and 230150Z.

## I nearly started before the premortem was committed
I ran git log in the same paste as the launch command. The output showed baf0933 at the top, not the premortem commit. Claude flagged it before I entered the key, and I hit Ctrl-C. Nothing ran; I committed the premortem first.

Evidence — premortem commit 08484b0; runs/ showed only the two stub runs after the abort.

## The secrets scan passed with nothing to search
The inventory's first secrets scan passed because a shell quoting mistake meant it searched no folders. Claude Code caught that itself and reran the scan correctly; the rerun found no keys. I don't count the first pass as evidence of anything.

Evidence — inventory report, secrets section.

## One test fix came after the code
I checked the order for V3. The vendoring landed in e6d267a and the V3 test fix came later in 1fce608. That's the one place I broke the tests-first order.

Evidence — e6d267a, then 1fce608.

## What I did when Claude Code went down
After the Claude Code outage, I used Claude in chat to draft packet sections 01–08 and the README. Those were Claude's drafts, and they're part of the work I need to credit.

Evidence — e666c39 and c975047.

## Git used my Ticker identity
The subtree merge went in under my Ticker identity. I fixed it in 78e3dc6 and left the existing JS5 commits alone so their hashes would stay intact.

Evidence — commit 78e3dc6 in the course repo (omraut888/info7375-fall2026), not in this repo; the preserved JS5 history there.

## I put the wrong thing in the stranger log
The first version had my commands in it instead of her output, because my clipboard still held the command block. The name check printed 1, Claude spotted it, and the grep showed the matching line was my own command. I rewrote the log with her actual output.

Evidence — bbdb000 and logs/10.

## One held-out posting was consistently wrong
The judge called palantir_26e23f5d not relevant all five times. That was wrong against my label and had zero flips. I still don't know what made it miss the posting.

Evidence — logs/06, commit 5f8320b.

## D23–D36 are pending my review
I'm leaving D23–D36 pending my review. I don't have a completed decision-by-decision check to point to yet.

Evidence — DECISIONS.md, D23–D36.

## Adding Sonnet after the audit
I wanted to see if a cheaper judge could do the same job, so I wrote an amendment, gave the comparison its own budget, and put my predictions in the premortem before I ran it. The billing failures made me realize that running the same postings doesn't mean both models have results for the same calls. For a like-for-like verdict comparison, I'd use the slots where both returned a verdict (and, for pass^k, the postings where both answered every call) and report the billing failures separately. Those failures still matter when I'm looking at how the whole run went.

Evidence — CONTRACT-AMENDMENT-1.md, PREMORTEM.md sonnet section (fba0324), logs/11 and runs/heldout-live-sonnet-20261221T012910Z (b72d00a).
