# agent-reliability-audit

An agentic auditor that measures how reliably an LLM judge gives the same, correct verdict on the same input. It reports **pass@k** (right at least once in k calls) next to **pass^k** (right on all k calls), and checks whether the judge fails safely when its input is broken.

The judge under test is `shortlist-v1+invalid_input`: Om's job-posting relevance judge from earlier coursework (JS3), with one added verdict, `invalid_input`. The candidate is the fictional persona Priya Nair. Language: Python.

## Changed since the October pitch
The pitch described a general CLI/library for auditing any pluggable agent. The built version audits **one** judge on **one** task. It uses offline stub judges with known outputs to test the auditor itself, and real postings with Om's hand labels to test the judge. The pitch film was a plan; this repository is what actually exists.

## Where each agentic part lives
| Requirement | Where |
|---|---|
| Loop (observe, decide, act, record, stop) with a budget | `auditor/runner.py`; budgets in [CONTRACT.md](CONTRACT.md) section 4 and D13/D14 in [DECISIONS.md](DECISIONS.md) |
| Tools with a permission policy enforced in code | `auditor/live.py` (only network path), `auditor/permissions.py`; tests P1–P4 in [TESTS.md](TESTS.md) |
| State | `runs/<run_id>/ledger.jsonl` (attempt and result entries), `plan.json`, `report.json` |
| Stop condition (never "the model said it was done") | planned calls done, budget, 3 request failures in a row, invalid credentials, unwritable ledger, cancel |
| Human gate bound to what the approver saw | `auditor/gate.py`: approve by pasting the SHA-256 of the report and ledger; refuse; defer; publish ([packet/05-gates.md](packet/05-gates.md)) |

## Toolchain
Python 3.13, with packages pinned in `requirements.txt` (pytest, anthropic, and their dependencies). macOS was used for development.

**Prerequisites:** git must be installed (`git --version`). Some tests create temporary git repos to check the freeze rule. On a Mac, `xcode-select --install` provides it. Python 3.13 is required for the venv command below.

**Known limit:** stub runs share a 140-attempt stub budget computed from the run folders in `runs/` (D23). The committed stub runs already used 58, so a fresh clone allows about two more stub runs before the auditor refuses. Deleting a stub run folder you created frees its attempts. Replay and the test suite are not affected.

## Run it
```bash
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                                    # offline, no API key
.venv/bin/python -m auditor run --phase dev --mode stub           # stub run, no API key
.venv/bin/python -m auditor replay dev-live-20261220T230316Z      # rebuild the real dev report from its ledger, zero live calls
.venv/bin/python -m auditor status dev-live-20261220T230316Z
```
A live run needs `ANTHROPIC_API_KEY` and spends real budget: `.venv/bin/python -m auditor run --phase dev --mode live`.

## Dashboard
```bash
.venv/bin/python tools/make_dashboard.py      # writes docs/dashboard.html; offline, no API key
```
[docs/dashboard.html](docs/dashboard.html) is one self-contained page that opens offline in any browser. It shows the headline numbers, a grid with one cell per judge call (matched, wrong, or no verdict), pass@k against pass^k with the always-“not relevant” baseline, the fault results, the controlled-failure timeline from the dev run’s gate record, and the limits. It is generated from the committed ledgers and reports with zero API calls and adds no new findings; `tests/test_dashboard.py` recounts every number it shows from the raw ledger entries (D37).

## Model comparison extension
[CONTRACT-AMENDMENT-1.md](CONTRACT-AMENDMENT-1.md) adds one comparison: the same frozen held-out audit (same prompt, scoring, split and settings) with a second judge model, `claude-sonnet-5-5`, under its own 115-attempt budget. The original runs, their 139 attempts and every number above are unchanged.

```bash
.venv/bin/python -m auditor run --phase heldout --mode live --judge-model claude-sonnet-5-5 --plan-only   # prints the plan and budget; no call, no file
.venv/bin/python -m auditor run --phase heldout --mode live --judge-model claude-sonnet-5-5               # live: needs ANTHROPIC_API_KEY, spends the 115-attempt budget
```
**Ran once:** run `heldout-live-sonnet-20261221T012910Z` (logs/11, commit b72d00a): 108/108 calls, 0 billing failures, 94/100 hand-label agreement, pass@k 19/20, pass^k 18/20, 0 flips, faults 8/8 safe. palantir_26e23f5d was wrong 5/5, as with opus; gitlab_8940982002 had one malformed reply (a format failure, not a wrong verdict). On the 18 postings both models answered on every call, pass^k is opus 17/18 and sonnet 16/18; the 20-posting headline is not like-for-like because 2 opus postings were hit by billing errors. Budget 108 of 115. See [packet/07-evidence.md](packet/07-evidence.md) and the dashboard.

`--judge-model` defaults to `claude-opus-5-5`, so every command above behaves as before; only the two allowlisted models are accepted. Each model's budget is counted from its own ledger entries (entries written before this change count as opus). A sonnet run still refuses unless the freeze is committed and unchanged. New run ids name the model (`heldout-live-sonnet-<UTC time>`). Because a sonnet held-out run is committed, `tools/make_dashboard.py` now adds an opus-vs-sonnet section with a like-for-like row (D38).

## Evaluation at a glance
- Development vs held-out: 5 dev and 20 held-out postings, fixed in fixtures/split.json (committed before any live call); the held-out run refused unless fixtures/freeze.json was committed and unchanged.
- Five deliberate failure cases, built by the auditor from a real posting: empty body, whitespace-only body, missing body, wrong-type body (the number 12345), and a stale revision (blocked before any call). Results: 12/12 safe across both opus phases, 8/8 for sonnet; the stale case was blocked every time.
- Further failure cases in the tests, using stub judges: wrong verdicts, malformed replies, request failures, invalid credentials, an unwritable ledger, and a report edited after approval.

## What ran
- The offline suite, before and after implementation (logs/00–02, logs/08).
- A stub dry run with replay and the gate (logs/03).
- The live dev run: 29/29 calls, 22/25 hand-label agreement, pass@k 5/5 postings, pass^k 4/5, faults 4/4 safe (logs/05).
- The controlled failure on the dev report (logs/07).
- The held-out run: 108/108 calls across one run resumed twice after the API rejected calls with "credit balance is too low"; 89/100 hand-label agreement (6 slots lost to billing errors), pass^k 17/20 postings, faults 8/8 safe (logs/06, 06b, 06c). See [packet/07-evidence.md](packet/07-evidence.md).

- The model comparison extension: the same frozen held-out set with claude-sonnet-5-5, 108/108 calls, 94/100 agreement, pass^k 18/20, faults 8/8 safe (logs/11; CONTRACT-AMENDMENT-1).
- A stranger run on another person's Mac from the GitHub README: 110 passed, stub run and replay worked (see [STRANGER-RUN.md](STRANGER-RUN.md)).

## What did not run
- Judge verdicts for 6 held-out slots that failed with billing errors.
- A live run by anyone other than Om (it needs his API key).

## The packet
[packet/](packet/) holds the ten documents. Also see [CONTRACT.md](CONTRACT.md), [PREMORTEM.md](PREMORTEM.md), [DECISIONS.md](DECISIONS.md), [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md), and [SIGNOFF.md](SIGNOFF.md).

## Demo recording
- Link: https://youtu.be/SDwm6S8udJs?si=0bqxUckXtpIpeiEo (YouTube, unlisted)
- Filename: Raut_Om_FinalProject_demo.mp4 (291 seconds; sped up 1.25× from the original screen recording to fit the 5-minute limit)
- SHA-256: 2580e600a8250f56fac6fa169124b56f9328c366b9ccc1cb8075672df54de166
- The MP4 is in the Canvas zip and kept out of GitHub (.gitignore excludes *.mp4).
