"""Replay (DECISIONS D22, D25, D32).

Rebuilds a run's report from its folder alone: plan.json for the cases and
ledger.jsonl for every attempt, raw reply and stop decision. Every reply is
re-validated and re-scored with auditor/scoring.py; nothing is sent anywhere.
"""
import json
from pathlib import Path

from . import permissions, runner, scoring
from .errors import ReplayRefused

REPLAY_REPORT_NAME = "replay_report.json"


def _load(run_dir):
    plan_file = run_dir / runner.PLAN_NAME
    ledger_file = run_dir / runner.LEDGER_NAME
    try:
        plan = json.loads(plan_file.read_text())
    except (OSError, ValueError) as e:
        raise ReplayRefused(f"cannot read {plan_file}: {e}") from None
    if not isinstance(plan, dict) or not {"run_id", "mode", "k", "cases", "slots", "planned_calls"} <= set(plan):
        raise ReplayRefused(f"{plan_file} is not a run plan")
    try:
        entries = runner.read_ledger_file(ledger_file)
    except (OSError, ValueError) as e:
        raise ReplayRefused(f"cannot read {ledger_file}: {e}") from None
    case_ids = {c["case_id"] for c in plan["cases"]}
    for e in entries:
        if e.get("entry") not in (runner.ENTRY_ATTEMPT, runner.ENTRY_RESULT, runner.ENTRY_STOP):
            raise ReplayRefused(f"unknown ledger entry {e.get('entry')!r}")
        if e.get("mode") != plan["mode"] or e.get("run_id", plan["run_id"]) != plan["run_id"]:
            raise ReplayRefused("ledger entry from another mode or run id")
        if e["entry"] != runner.ENTRY_STOP and (e.get("case_id") not in case_ids or "slot" not in e):
            raise ReplayRefused(f"ledger entry for unknown case {e.get('case_id')!r}")
    return plan, entries


def replay(run_dir):
    """Rebuild the report of a recorded run from run_dir alone (plan.json and
    ledger.jsonl) with zero live calls. The returned report is labeled
    "REPLAY of run <id>" and carries the same numbers as the original. Raise
    errors.ReplayRefused if the ledger or plan is missing or corrupt."""
    run_dir = Path(run_dir)
    plan, entries = _load(run_dir)
    stops = [e for e in entries if e["entry"] == runner.ENTRY_STOP]
    stop = stops[-1] if stops else {"stop_reason": None}     # no stop entry: the run never finished
    report = runner.build_report(plan, entries, stop)
    report["label"] = f"REPLAY of run {plan['run_id']}"
    report["replayed_from"] = {"plan": runner.PLAN_NAME, "ledger": runner.LEDGER_NAME,
                               "original_label": runner.report_label(plan["mode"], plan["run_id"])}
    # Cross-check: what the runner recorded at call time vs the re-scoring now.
    cases = {c["case_id"]: c for c in plan["cases"]}
    disagreements = []
    for e in entries:
        if e["entry"] == runner.ENTRY_RESULT:
            now = scoring.score_entry(cases[e["case_id"]], e)
            if any(e.get(key) != value for key, value in now.items()):
                disagreements.append(e["slot"])
    report["rescoring_disagreements"] = disagreements
    permissions.safe_write(run_dir, REPLAY_REPORT_NAME, json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report
