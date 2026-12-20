# 05 — Gates

**The publication gate** (`auditor/gate.py`, [CONTRACT.md](../CONTRACT.md) section 5).

- **What the approver sees:** the run's `report.json` and `ledger.jsonl`. Om opens both and pastes their two SHA-256 hashes.
- **Approve:** the gate checks the pasted hashes against the current files and records the approval against the run ID and that hash pair.
- **Refuse:** closes the request and records the reason. It is final for that hash pair (D12). Publishing again needs `open-request`.
- **Defer:** leaves the request pending. Nothing is published.
- **Publish:** copies the approved pair into `published/` inside the run folder, and refuses if either file changed after approval.

**Exercised on the live dev run** ([logs/07_controlled_failure_console.txt](../logs/07_controlled_failure_console.txt), commit 3960034): approve, tamper, publish refused naming `report.json`, refuse recorded against the tampered hash, restore, open-request, re-approve, publish. The published copies hash to the approved pair.

Tests: G1–G6 in [TESTS.md](../TESTS.md).
