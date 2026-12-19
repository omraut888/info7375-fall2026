"""Replay (DECISIONS D22, D25). INTERFACE ONLY."""

REPLAY_REPORT_NAME = "replay_report.json"


def replay(run_dir):
    """Rebuild the report of a recorded run from run_dir alone (plan.json and
    ledger.jsonl) with zero live calls. The returned report is labeled
    "REPLAY of run <id>" and carries the same numbers as the original. Raise
    errors.ReplayRefused if the ledger or plan is missing or corrupt."""
    raise NotImplementedError
