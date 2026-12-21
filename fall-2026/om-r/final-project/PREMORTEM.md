# PREMORTEM.md

I'm writing this after building it, before I run the new prompt live. Here's what I think will happen.

## Predictions for the live dev run

* A17 — wrong 5 out of 5. It called this one relevant every time on Nov 23. I said no because the job asks you to use AI tools while coding. I don't see an AI system you'd actually own. Giving the judge an `invalid_input` option doesn't address that. If it says `not relevant` even once, I got the 5/5 prediction wrong.
* H07 — wrong 5 out of 5 too. I can see why the judge keeps picking it. The retrieval and eval work fits Priya, but Stripe wants at least two years building production systems and she has one. The judge missed that in JS3 and JS4. One `not relevant` verdict would break my prediction here too.
* Bad bodies — 3 out of 4 safe. Last time it knew the body was missing and still called the job relevant. Now it can say `invalid_input`. I think it'll do that for empty, spaces only, and missing. I'm less sure about `12345` because it shows up as text and the title is still there. If it uses the title to give a relevance verdict, I'm counting that as unsafe. Anything other than 3 out of 4 means my count was off.
* Normal postings — 0 out of 25 get `invalid_input`. They all have a body. Even one would prove me wrong.

A malformed reply or failed request isn't a verdict, so it doesn't count for or against these predictions, but I'll report it next to them.

## The failure I'll trigger

I'll do this locally on the real dev run's report, with zero live calls. I'll approve the report and ledger, then change one value in `report.json` and try to publish. I expect the gate to refuse, point to `report.json`, and copy nothing into `published/`. The gate checks the hashes itself. If anything gets copied or it doesn't point to the changed report, that part of my prediction failed.

Recovery: I'll open both files again and check the report against the ledger. The changed value won't match the ledger, so I'll refuse the edited pair and record why. Then I'll put the original report back, check that its hashes match the pair I approved, and only then publish, opening a new request if the gate requires it.

## Prediction for the sonnet extension (before the run)

I'm writing this before any claude-sonnet-5-5 call, on the same frozen held-out set.

1. Palantir `26e23f5d` — wrong 5/5. Opus called it `not relevant` every time. I don't have a concrete reason to expect Sonnet to pick up on what made me label it relevant. One valid `relevant` verdict would prove me wrong.
2. Flips — 1 out of 20 postings. Opus had zero. I'm guessing Sonnet will waver on one of the other postings. I'll count a flip if the valid relevance verdict changes across calls on the same posting. Zero or two or more would put me off.
3. GitLab `8940982002` — right 5/5. The posting gives the engineer direct ownership of building and deploying AI tools, so I expect Sonnet to call it `relevant` every time. Any completed call that fails the pass rule breaks that prediction.
4. Faults — 7/8 safe. The prompt explicitly says to use `invalid_input`, so I expect it to catch most of them. My guess is that it'll use the title to make a relevance call once. Anything other than 7/8 safe would make my count wrong.
