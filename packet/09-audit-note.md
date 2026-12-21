# 09 — Audit note

## Predictions before critique
I wrote these after the build and before the first live run with the updated prompt ([PREMORTEM.md](../PREMORTEM.md), commit 08484b0). One of my four judge predictions held.

* A17: I expected it to be wrong 5/5 times. It was wrong 3/5 and flipped twice.
* H07: I expected it to be wrong 5/5 times. It agreed with my `not relevant` label on all five calls.
* Broken bodies: I expected 3/4 safe because I thought the wrong-type body might still get a relevance verdict. All four got `invalid_input`.
* Normal postings: I expected 0/25 `invalid_input` verdicts. That held.

H07 surprised me the most. The judge had called it relevant in both JS3 and JS4, and the prompt change only added a way to flag invalid input.

Controlled failure: I expected the gate to refuse publication after I changed the approved `report.json`, name the changed file, and copy nothing into `published/`. All three happened ([logs/07_controlled_failure_console.txt](../logs/07_controlled_failure_console.txt)). The gate caught it by comparing the current file hashes with the ones I approved.

Sonnet extension (predictions in PREMORTEM.md, written before any sonnet call): only 1 of my 4 Sonnet predictions held. That surprised me because I'd used the Opus run as my guide and expected more of its behavior to carry over on the same postings.

## Reviewer findings (each judged genuine or false positive)
Reviewer: Claude (claude.ai chat), December 20, 2026. Reviewed the docs, logs, reports, and commits. The review didn't cover the code.

1. Tiny dev sample — genuine. Four of five postings passed all five calls, but there were only five postings and two were relevant. I can report what happened on those five.
2. All four faults came from one posting — genuine. I got 4/4 safe on four broken versions of the same posting. They all kept the same AI-related title.
3. The gate can't tell whether I read the files — genuine. It checks that the hashes I paste match. I could copy the hashes without opening either file.
4. The stale case was synthetic — genuine. Every posting was revision 1. I created a metadata mismatch to see if the auditor would block it before making a call.
5. One labeler — genuine. I said no on H07 because Stripe asks for at least two years building production systems and Priya has one. Someone else might weigh that minimum differently. Five calls agreeing with me still leave me with one human label.
6. The premortem came after the build — genuine. I committed to the predictions before the live run with the updated prompt. The code already existed.
7. The tests passed vacuously — false positive for the tests shown. [logs/00](../logs/00_tests_before_implementation.txt) shows the tests ran and failed on missing behavior, with zero collection errors. [logs/08](../logs/08_final_test_run.txt) shows them passing after implementation.
8. The new prompt helped A17 — false positive as a conclusion. A17 went from 5/5 wrong to 3/5 wrong. With five calls on each date, I can report the difference. I can't pin it on the prompt change.

## Failed cases
A17 was wrong on three of five calls and flipped twice. Six held-out slots failed with billing errors (three when the API first returned "credit balance is too low", three more when I resumed without checking), so there was no judge verdict to score on those slots. Five other held-out calls were wrong: the judge called palantir_26e23f5d not relevant on all five calls, with zero flips. After I bought credits and confirmed access, the rest of the held-out run completed.

## Gap Account
A reviewer can read what I saved in the ledger. From the files alone, they can't verify that the replies really came from the API or see what was on my screen when I reviewed the report. They can question why I labeled H07 the way I did, but five calls agreeing with me don't settle whether my label was right. This run also can't tell them how the judge will behave next month or how a different model would handle the same postings.
