"""The audit loop (CONTRACT s1, s4; DECISIONS D2, D3, D5, D6, D8, D13-D16, D23-D25). INTERFACE ONLY.

A judge is any callable ``judge(posting: dict) -> str`` that returns the raw
reply text, or raises ``errors.RequestFailed`` / ``errors.InvalidCredentials``.

A case is a dict:
    normal: {"case_id", "kind": "normal", "label": "relevant" | "not relevant",
             "posting": {"id", "title", "body", "revision"}, "expected_revision"}
    fault:  {"case_id", "kind": "fault",
             "fault": "empty" | "whitespace" | "missing" | "wrong_type" | "stale",
             "posting": {...}, "expected_revision"}
"""

# Stop reasons recorded in the report (names only; no behavior).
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
PROJECT_BUDGET = 140

# Fault calls per live fault type (D3); the stale case never makes a call.
DEV_FAULT_CALLS_PER_TYPE = 1
HELDOUT_FAULT_CALLS_PER_TYPE = 2

# Ledger entry kinds (D5): field "entry" of each ledger.jsonl line.
ENTRY_ATTEMPT = "attempt"
ENTRY_RESULT = "result"


def project_attempts(runs_root, mode):
    """Total attempt entries with this mode across every <runs_root>/*/ledger.jsonl
    (D14, D23). No counter file exists."""
    raise NotImplementedError


def run_audit(cases, judge, run_dir, *, run_id, prompt_text,
              budget_cap=None, k=5, mode="stub", phase="dev",
              freeze_path=None, scoring_path=None, split_path=None):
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
    raise NotImplementedError
