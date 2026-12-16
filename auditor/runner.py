"""The audit loop (CONTRACT s1, s4). INTERFACE ONLY.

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
STOP_LEDGER = "ledger_unwritable"
STOP_CREDENTIALS = "invalid_credentials"
STOP_CANCELLED = "cancelled"

MAX_CONSECUTIVE_REQUEST_FAILURES = 3  # CONTRACT s1: "Three request failures in a row stops the run."


def run_audit(cases, judge, run_dir, *, run_id, budget_cap, k=5, fault_k=1,
              mode="stub", phase="dev", freeze_path=None, prompt_text=None,
              scoring_rules_text=None):
    """Run every case through the judge and write the ledger and report into run_dir.

    Returns the report dict, which is also written to run_dir/report.json. Keys:
      run_id, stop_reason, calls_attempted, planned_calls_left,
      per_posting: {case_id: {"label", "results": [{"passed", "reason"}],
                              "pass_at_k", "pass_hat_k"}},
      hand_label: {"passed": int, "total": int},
      faults: {case_id: {"fault", "results": [outcome, ...]}}
    The ledger (run_dir/ledger.jsonl) has one JSON line per call attempt with at
    least "case_id", "status" and "failure_reason".
    """
    raise NotImplementedError
