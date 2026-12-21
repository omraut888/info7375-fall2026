# 03 — Action-surface map

| Component | Reads | Writes | Sends | Authority needed |
|---|---|---|---|---|
| `auditor/live.py` | judge prompt, candidate profile, one posting | nothing | one API request per call to Anthropic | `--mode live`, an API key in the environment, and remaining budget. It is the only module allowed to import a network library (test P4, D20). It refuses before building a client unless mode is live (test P2). |
| `auditor/runner.py` (the loop) | fixtures, split, existing ledgers (for budget) | `plan.json`, `ledger.jsonl`, `report.json` inside its own run folder only | nothing directly; calls the judge | none beyond starting the run. Writes outside the run folder are refused (test P1). |
| `auditor/permissions.py` | paths | via the safe write helper, inside the run folder | nothing | enforces the write and input limits (tests P1, P3). |
| `auditor/gate.py` | report, ledger, `gate.jsonl` | `gate.jsonl`, `published/` inside the run folder | nothing | Om's pasted SHA-256 hashes (tests G1–G6). |
| `auditor/replay.py` | a recorded ledger | a replay report in that run folder | nothing | none; zero live calls (D22). |
| `auditor/heldout.py` | split, freeze file | `fixtures/freeze.json`, only when Om runs the freeze step by hand | nothing | Om's command; the loop only reads it. A held-out run refuses unless the freeze file is committed and unchanged (D11, D19). |
| `tools/make_split.py` | postings | `fixtures/split.json` (run once, committed) | nothing | Om's command. |

**Things it must never do** (from [CONTRACT.md](../CONTRACT.md) section 4): call past the budget cap, write outside its run folder, publish without approval, touch Om's real résumé, contacts or transcripts, send messages, or take irreversible actions.
\n\n**Model allowlist (D38):** `auditor/models.py` accepts only `claude-opus-5-5` and `claude-sonnet-5-5`; any other `--judge-model` is refused before a client is built. Each model has its own budget (opus 140, sonnet 115 under CONTRACT-AMENDMENT-1).\n