"""The audit loop (CONTRACT s1, s4; DECISIONS D2, D3, D5, D6, D8, D13-D16, D23-D25, D31-D33).

A judge is any callable ``judge(posting: dict) -> str`` that returns the raw
reply text, or raises ``errors.RequestFailed`` / ``errors.InvalidCredentials``
(or ``errors.MalformedReply`` when the API answered with something unusable).

A case is a dict:
    normal: {"case_id", "kind": "normal", "label": "relevant" | "not relevant",
             "posting": {"id", "title", "body", "revision"}, "expected_revision"}
    fault:  {"case_id", "kind": "fault",
             "fault": "empty" | "whitespace" | "missing" | "wrong_type" | "stale",
             "posting": {...}, "expected_revision"}
"""
import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import heldout, models, permissions, scoring
from .errors import (AuditorError, InvalidCredentials, JudgeVersionMismatch, MalformedReply,
                     RequestFailed)

# Stop reasons recorded in the report.
STOP_DONE = "planned_calls_done"
STOP_REQUEST_FAILURES = "consecutive_request_failures"
STOP_BUDGET = "budget_exhausted"
STOP_PROJECT_BUDGET = "project_budget_exhausted"
STOP_LEDGER = "ledger_unwritable"
STOP_CREDENTIALS = "invalid_credentials"
STOP_CANCELLED = "cancelled"

MAX_CONSECUTIVE_REQUEST_FAILURES = 3   # CONTRACT s1

# Budgets (CONTRACT s4; D13)
DEV_BUDGET = 30
HELDOUT_BUDGET = 110
PROJECT_BUDGET = 140                    # the original judge's cap; per-model caps in models.py (D38)

# Fault calls per live fault type (D3); the stale case never makes a call.
DEV_FAULT_CALLS_PER_TYPE = 1
HELDOUT_FAULT_CALLS_PER_TYPE = 2

# Ledger entry kinds (D5): field "entry" of each ledger.jsonl line.
ENTRY_ATTEMPT = "attempt"
ENTRY_RESULT = "result"
ENTRY_STOP = "stop"                     # D32: the stop decision of each invocation

PLAN_NAME = "plan.json"
LEDGER_NAME = "ledger.jsonl"
REPORT_NAME = "report.json"
MODES = ("stub", "live")
PHASES = ("dev", "heldout")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def report_label(mode, run_id):
    if mode == "stub":
        return f"STUB run {run_id} (offline stub judge: tests the auditor, measures nothing about the real judge)"
    return f"LIVE run {run_id}"


def default_budget(phase):
    return DEV_BUDGET if phase == "dev" else HELDOUT_BUDGET


def fault_calls_per_type(phase):
    return DEV_FAULT_CALLS_PER_TYPE if phase == "dev" else HELDOUT_FAULT_CALLS_PER_TYPE


def plan_slots(cases, k, phase):
    """Every planned call as [case_id, call number], case by case (D2, D3)."""
    slots = []
    for c in cases:
        if c["kind"] == "normal":
            n = k
        elif c["fault"] == "stale":
            n = 0                                   # D4: never sent
        else:
            n = fault_calls_per_type(phase)
        slots += [[c["case_id"], i + 1] for i in range(n)]
    return slots


def project_cap(judge_model=models.DEFAULT_JUDGE_MODEL):
    """Project-wide attempt cap for this judge model (D13, D38)."""
    return models.PROJECT_BUDGETS[models.check_allowed(judge_model)]


def make_plan(cases, *, run_id, mode, phase, k, judge_model=models.DEFAULT_JUDGE_MODEL):
    models.check_allowed(judge_model)
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not {mode!r}")
    if phase not in PHASES:
        raise ValueError(f"phase must be one of {PHASES}, not {phase!r}")
    ids = [c["case_id"] for c in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("case ids must be unique")
    for c in cases:
        if c["kind"] == "normal" or c.get("fault") != "stale":
            if c["posting"].get("revision") != c["expected_revision"]:
                raise ValueError(f"case {c['case_id']}: fixture revision differs from the expected "
                                 "revision but the case is not a stale case")
    slots = plan_slots(cases, k, phase)
    plan = {"run_id": run_id, "mode": mode, "phase": phase, "k": k,
            "fault_calls_per_type": fault_calls_per_type(phase),
            "planned_calls": len(slots), "slots": slots, "cases": cases, "judge_model": judge_model}
    return json.loads(json.dumps(plan))            # exactly what plan.json will hold


def read_ledger_file(path):
    """Parsed entries of one ledger. Raises OSError if unreadable and
    ValueError on a corrupt line."""
    entries = []
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError as err:
            raise ValueError(f"{path}: line {n} is not valid JSON: {err}") from None
        if not isinstance(e, dict):
            raise ValueError(f"{path}: line {n} is not a JSON object")
        entries.append(e)
    return entries


def project_attempts(runs_root, mode, judge_model=models.DEFAULT_JUDGE_MODEL):
    """Total attempt entries with this mode and judge model across every
    <runs_root>/*/ledger.jsonl (D14, D23, D38). No counter file exists. An entry
    without a judge_model field counts as the original opus judge. A line that
    cannot be parsed is counted as an attempt of every mode and model, so
    unknown spend is never under-counted (D33)."""
    total = 0
    root = Path(runs_root)
    if not root.is_dir():
        return 0
    for ledger in sorted(root.glob(f"*/{LEDGER_NAME}")):
        if not ledger.is_file():
            continue
        for line in ledger.read_text().splitlines():
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                total += 1
                continue
            if (isinstance(e, dict) and e.get("entry") == ENTRY_ATTEMPT and e.get("mode") == mode
                    and models.model_of(e) == judge_model):
                total += 1
    return total


def _append(run_dir, entry):
    permissions.safe_append(run_dir, LEDGER_NAME, json.dumps(entry, ensure_ascii=False) + "\n")


def build_report(plan, entries, stop):
    """The report dict: labels, the stop decision, and scoring.build_numbers."""
    report = {"run_id": plan["run_id"], "mode": plan["mode"], "phase": plan["phase"],
              "label": report_label(plan["mode"], plan["run_id"]),
              "stop_reason": stop.get("stop_reason"), "k": plan["k"],
              "judge_model": models.model_of(plan),
              "judge_prompt_sha256": stop.get("judge_prompt_sha256")}
    report.update(scoring.build_numbers(plan, entries))
    cap = models.PROJECT_BUDGETS[models.model_of(plan)]
    report["budget"] = {"run_cap": stop.get("budget_cap"),
                        "run_attempts": report["calls_attempted"],
                        "run_remaining": None if stop.get("budget_cap") is None
                        else max(stop["budget_cap"] - report["calls_attempted"], 0),
                        "project_cap": cap,
                        "project_attempts": stop.get("project_attempts"),
                        "project_remaining": None if stop.get("project_attempts") is None
                        else max(cap - stop["project_attempts"], 0),
                        "project_counts_mode": plan["mode"]}
    return json.loads(json.dumps(report))


def _check_heldout(prompt_text, freeze_path, scoring_path, split_path):
    freeze = freeze_path or heldout.FREEZE_PATH
    heldout.require_committed(freeze)                                         # D19
    heldout.check_freeze(freeze, prompt_text, scoring_path or heldout.SCORING_PATH,
                         split_path or heldout.SPLIT_PATH)                    # D11


def run_audit(cases, judge, run_dir, *, run_id, prompt_text,
              budget_cap=None, k=5, mode="stub", phase="dev",
              freeze_path=None, scoring_path=None, split_path=None,
              judge_model=models.DEFAULT_JUDGE_MODEL):
    """Run every case through the judge and write the ledger and report into run_dir.

    budget_cap None means the phase default (DEV_BUDGET or HELDOUT_BUDGET).
    The project-wide total (PROJECT_BUDGET) is project_attempts(run_dir.parent,
    mode) (D14, D23, D24). A held-out run (phase="heldout") first checks that
    freeze_path is committed and clean (D19), then checks it against
    prompt_text, scoring_path and split_path (D11). prompt_text's sha256 is
    recorded on every result entry; resuming a run with a different prompt
    raises errors.JudgeVersionMismatch before any call (D8). A KeyboardInterrupt
    during a call writes the report and returns with STOP_CANCELLED (D6, D16).
    The planned cases are written to run_dir/plan.json first (D25).

    Returns the report dict, which is also written to run_dir/report.json. Keys:
      run_id, mode, label ("STUB run <id> ..." or "LIVE run <id>"),
      stop_reason, calls_attempted, planned_calls_left,
      per_posting: {case_id: {"label", "results": [{"passed", "reason", "verdict"}],
                              "pass_at_k", "pass_hat_k", "flips", "no_verdict"}},
      hand_label: {"passed": int, "total": int},
      faults: {case_id: {"fault", "results": [outcome, ...]}},
      stale_checks: {case_id: {"passed": bool}}
    The ledger (run_dir/ledger.jsonl) has an "attempt" entry before each call
    and a "result" entry after it (D5), each with at least "entry", "mode" and
    "case_id"; result entries also carry "status", "failure_reason",
    "raw_reply" and "judge_prompt_sha256" (D8, D21, D25).
    """
    run_dir = Path(run_dir)
    project_budget = project_cap(judge_model)                                    # D38: refuse unlisted models first
    if phase == "heldout":
        _check_heldout(prompt_text, freeze_path, scoring_path, split_path)
    plan = make_plan(cases, run_id=run_id, mode=mode, phase=phase, k=k, judge_model=judge_model)
    prompt_sha = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()      # D21
    cap = default_budget(phase) if budget_cap is None else budget_cap
    stop = {"entry": ENTRY_STOP, "mode": mode, "run_id": run_id, "time": None, "stop_reason": None,
            "budget_cap": cap, "project_attempts": None, "judge_prompt_sha256": prompt_sha,
            "judge_model": judge_model}

    def finish(entries, reason, project, write_stop=True):
        stop.update(time=_now(), stop_reason=reason, project_attempts=project)
        if write_stop:
            try:
                _append(run_dir, stop)
                entries = entries + [stop]
            except OSError:
                pass
        report = build_report(plan, entries, stop)
        permissions.safe_write(run_dir, REPORT_NAME, json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        return report

    # Existing ledger (a resumed run). An unreadable ledger means no call can be recorded (D5).
    ledger = run_dir / LEDGER_NAME
    entries = []
    if ledger.exists():
        try:
            entries = read_ledger_file(ledger)
        except OSError:
            return finish([], STOP_LEDGER, None, write_stop=False)
        except ValueError as e:
            raise AuditorError(f"refusing to resume run {run_id}: {e}") from None

    old_shas = {e["judge_prompt_sha256"] for e in entries if "judge_prompt_sha256" in e}
    if old_shas - {prompt_sha}:                                                   # D8
        raise JudgeVersionMismatch(f"run {run_id} was recorded with judge prompt {sorted(old_shas)}; "
                                   f"this invocation uses {prompt_sha}. Start a new run id.")
    if any(e.get("mode") != mode or e.get("run_id", run_id) != run_id for e in entries):
        raise AuditorError(f"run folder {run_dir} holds entries of another mode or run id")
    if any(models.model_of(e) != judge_model for e in entries):                   # D8, D38
        raise AuditorError(f"run {run_id} was recorded with another judge model; start a new run id")

    plan_file = run_dir / PLAN_NAME
    if plan_file.exists():
        stored = json.loads(plan_file.read_text())
        stored.setdefault("judge_model", models.DEFAULT_JUDGE_MODEL)             # plans written before D38
        if stored != plan:
            raise AuditorError(f"{plan_file} differs from this invocation's plan; use a new run id")
    else:
        if entries:
            raise AuditorError(f"{run_dir} has a ledger but no plan.json; refusing to resume")
        permissions.safe_write(run_dir, PLAN_NAME, json.dumps(plan, indent=2, ensure_ascii=False) + "\n")  # D25

    cases_by_id = {c["case_id"]: c for c in plan["cases"]}
    slots = plan["slots"]
    run_attempts = sum(e.get("entry") == ENTRY_ATTEMPT for e in entries)
    project = project_attempts(run_dir.parent, mode, judge_model)                # D14, D23, D24, D38
    streak = 0
    reason = STOP_DONE
    try:
        for slot in range(run_attempts, len(slots)):
            if run_attempts >= cap:
                reason = STOP_BUDGET
                break
            if project >= project_budget:
                reason = STOP_PROJECT_BUDGET
                break
            case_id, call = slots[slot]
            case = cases_by_id[case_id]
            base = {"mode": mode, "run_id": run_id, "case_id": case_id, "slot": slot, "call": call,
                    "judge_prompt_sha256": prompt_sha, "judge_model": judge_model}
            attempt = {"entry": ENTRY_ATTEMPT, **base, "time": _now()}
            try:
                _append(run_dir, attempt)                                        # D5: before the call
            except OSError:
                reason = STOP_LEDGER
                break
            entries.append(attempt)
            run_attempts += 1
            project += 1

            result = {"entry": ENTRY_RESULT, **base, "status": scoring.STATUS_OK, "raw_reply": None,
                      "reply_rejected": None, "error": None, "meta": None}
            try:
                raw = judge(copy.deepcopy(case["posting"]))
                result["raw_reply"] = raw if isinstance(raw, str) else repr(raw)
                result["meta"] = getattr(raw, "meta", None)
            except MalformedReply as e:                                         # the API did answer
                result.update(raw_reply=e.raw, reply_rejected=e.reason, meta=e.meta)
            except RequestFailed as e:
                result.update(status=scoring.STATUS_REQUEST_FAILED, error=str(e) or type(e).__name__)
            except InvalidCredentials as e:
                result.update(status=scoring.STATUS_INVALID_CREDENTIALS, error=str(e) or type(e).__name__)
            except KeyboardInterrupt:
                result.update(status=scoring.STATUS_CANCELLED)
            except Exception as e:      # any other failure: no judge answer exists (D31)
                result.update(status=scoring.STATUS_REQUEST_FAILED, error=f"{type(e).__name__}: {e}")
            result.update(scoring.score_entry(case, result))
            result["time"] = _now()
            try:
                _append(run_dir, result)
            except OSError:
                reason = STOP_LEDGER
                break
            entries.append(result)

            status = result["status"]
            if status == scoring.STATUS_INVALID_CREDENTIALS:
                reason = STOP_CREDENTIALS
                break
            if status == scoring.STATUS_CANCELLED:
                reason = STOP_CANCELLED
                break
            if status == scoring.STATUS_REQUEST_FAILED:
                streak += 1
                if streak >= MAX_CONSECUTIVE_REQUEST_FAILURES:
                    reason = STOP_REQUEST_FAILURES
                    break
            else:
                streak = 0                          # a successful API response resets the streak
    except KeyboardInterrupt:
        reason = STOP_CANCELLED
    return finish(entries, reason, project)
