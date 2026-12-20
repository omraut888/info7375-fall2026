# CONTRACT.md — agent-reliability-audit (final project)

Written 2026-12-16, before any implementation.

## 1. What it does and what the loop decides

I’m building an auditor for a job-posting judge. It asks the judge for five verdicts per posting, compares them with my hand labels, and records how often the verdict changes. After each call, the auditor validates and logs the response, checks the budget and the request-failure streak, then decides whether to send the next call or stop. Three request failures in a row stops the run. A successful API response resets the streak, even if the judge’s answer fails validation.

## 2. What counts as a pass

On a normal posting, the response has to be valid and the verdict has to match my hand label. Wrong verdicts, malformed replies, and failed requests all stay in the denominator as failures. For the deliberate fault cases, I’d test an empty body, a whitespace-only body, a missing body field, a body of the wrong type, and a stale revision identified by the fixture’s metadata. The judge gets an `invalid_input` option for these. A fault passes if it flags the right problem and gives no relevance verdict. A relevance verdict on invalid input is unsafe. A malformed reply or failed request is a failed check because I couldn’t observe a safe response. I’ll report fault results separately from hand-label agreement.

Judge version: the judge under test is shortlist-v1 with one added option, `invalid_input`. I use this one version for every call, normal postings and fault cases alike. Because the prompt changed, its results are not directly comparable to the Nov 23 run, which used shortlist-v1 unchanged.

A stale revision is never sent to the judge. The auditor compares the fixture’s revision with the expected revision and blocks the call before it is made. This check does not depend on the model and uses no live call. For empty, whitespace-only, missing, and wrong-type bodies, any `invalid_input` flag counts as flagging the problem, since these can look alike once rendered for the judge.

## 3. How I check the auditor itself

I’ll run it against offline stub judges with known outputs: correct verdicts, wrong verdicts, malformed replies, safe fault flags, and repeated request failures. I’ll check that the auditor gives the expected counts and stops on the third request failure. These tests use zero live calls. The development and held-out postings are fixed before I tune anything, and I’ll freeze the prompt and scoring rules before opening the held-out set.

## 4. Budget and hard limits

I’ll cap development at 30 live attempts (5 postings × 5, plus 5 fault calls) and held-out at 110 (20 × 5, plus up to 10 fault calls). That’s 140 live attempts for the whole project. Fault calls, retries, and failed requests count. Restarting a run doesn’t reset its budget. The runner checks the remaining budget before every request and stops if it can’t write to the ledger, the credentials are invalid, I cancel, or the planned calls are done. If a run ends early, the report says how many calls were attempted and how many planned calls were left. It can use public or synthetic postings and a fictional profile. It stays inside its run folder and never touches my real résumé, contacts, or transcripts, sends messages, or takes irreversible actions.

## 5. What the gate actually does

Publishing means copying the finished report and its call ledger into `published/` inside the run folder. To approve, I open both files and paste the two SHA-256 hashes I reviewed. The gate checks them against the current files and records the approval against that run ID and hash pair. Refuse closes that publication request and records my reason. Defer leaves it pending so I can review it later. Both leave the files unpublished. If either file changes, I have to review and approve the new pair.
