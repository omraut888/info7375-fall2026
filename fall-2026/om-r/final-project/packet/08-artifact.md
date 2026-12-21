# 08 — Artifact

The working system is this repository. Run it from a fresh clone:

```bash
git clone <repo-url> && cd <folder>
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                                  # offline tests, no key needed
.venv/bin/python -m auditor run --phase dev --mode stub         # stub run, no key needed
.venv/bin/python -m auditor replay <run_id>                     # rebuild a report from its ledger, zero live calls
.venv/bin/python -m auditor status <run_id>
.venv/bin/python tools/make_dashboard.py                       # docs/dashboard.html from the committed ledgers, zero live calls
```

Live runs need an Anthropic API key in `ANTHROPIC_API_KEY` and spend real budget:
`.venv/bin/python -m auditor run --phase dev --mode live`

Gate commands: `approve <run_id> --report-sha256 … --ledger-sha256 …`, `refuse <run_id> --reason …`, `defer`, `open-request`, `publish <run_id>`. See `python -m auditor --help`.
