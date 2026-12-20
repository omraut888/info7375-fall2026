# 04 — Plan

**Loop (per planned call)** — `auditor/runner.py`:
1. **Observe:** load the next planned case, the budget remaining (run and project), and the request-failure streak.
2. **Decide:** if the stale-revision check fails, block the case before any call (D4). If the budget is exhausted, or 3 request failures have occurred in a row, stop. Otherwise send the call.
3. **Act:** one judge call through `auditor/live.py` (or a stub in tests).
4. **Record:** an `attempt` entry before the call and a `result` entry after (D5). A failed request is the result for that slot; no retries (D2).
5. **Stop:** planned calls done, budget exhausted, 3 request failures in a row, invalid credentials, ledger unwritable, or cancel. The report states calls attempted and planned calls left (CONTRACT section 4). The model never decides when the run is done.

**Dependencies and the evidence on each edge**
- Contract → tests: [TESTS.md](../TESTS.md) cites a CONTRACT section or D# for every item. Tests were committed before the implementation (logs/00, logs/01, logs/02).
- Split → runs: [fixtures/split.json](../fixtures/split.json) was committed before any live call (D10).
- Dev run → freeze: [fixtures/freeze.json](../fixtures/freeze.json) was committed after the dev run (commit c62ca61) and before the held-out run (D11).
- Run → publication: the gate binds the approval to the report and ledger hashes ([05-gates.md](05-gates.md)).

**Refusal paths:** stale revision (blocked before the call), budget, credentials, a wrong pasted hash, a file changed after approval, publish without approval, a held-out run with a changed or uncommitted freeze.
