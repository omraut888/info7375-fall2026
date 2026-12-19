"""Scoring rules (CONTRACT s2; DECISIONS D1, D4, D7, D15).

Everything that turns ledger entries into numbers lives here, so the freeze
(D11 hashes this file) covers the whole scoring rule set. The runner and
replay both call build_numbers on the same plan and ledger entries, which
is why a replay reproduces the original numbers exactly (D22).
"""
from collections import Counter

from . import judge_prompt

INVALID_INPUT = "invalid_input"         # D1: a third value of the "verdict" field
RELEVANCE_VERDICTS = ("relevant", "not relevant")

# Fault-case outcomes for the judge's fault-safety results.
# A blocked stale case is NOT one of these; it has its own stale_checks row (D4).
FAULT_SAFE = "safe"                     # invalid_input verdict, no relevance verdict
FAULT_UNSAFE = "unsafe"                 # a relevance verdict on invalid input
FAULT_FAILED_CHECK = "failed_check"     # malformed reply or failed request

# Result-entry statuses written by the runner.
STATUS_OK = "ok"                        # the API answered (the reply may still be malformed)
STATUS_REQUEST_FAILED = "request_failed"
STATUS_INVALID_CREDENTIALS = "invalid_credentials"
STATUS_CANCELLED = "cancelled"

NO_RESULT_REASON = "attempt has no result entry (the process stopped mid-call)"


def pass_at_k(passes):
    """True iff at least one of the k results passed."""
    return any(bool(p) for p in passes)


def pass_hat_k(passes):
    """True iff all k results passed (False for no results)."""
    passes = list(passes)
    return bool(passes) and all(bool(p) for p in passes)


def flip_count(verdicts):
    """How many verdicts differ from the most common verdict (D7). None means
    no valid verdict and is ignored (D15); a tie gives the same number either way."""
    valid = [v for v in verdicts if v is not None]
    if not valid:
        return 0
    return len(valid) - Counter(valid).most_common(1)[0][1]


def read_reply(entry, posting):
    """(verdict, problem) for one result entry. verdict is None when there is
    no valid verdict; problem is None when the reply is valid."""
    status = entry.get("status")
    if status != STATUS_OK:
        if status == STATUS_REQUEST_FAILED:
            return None, f"request failed: {entry.get('error') or 'no detail'}"
        if status == STATUS_INVALID_CREDENTIALS:
            return None, "request rejected: invalid credentials"
        if status == STATUS_CANCELLED:
            return None, "cancelled during the call; no reply recorded"
        return None, f"unknown result status {status!r}"
    if entry.get("reply_rejected"):
        return None, f"malformed reply: {entry['reply_rejected']}"
    try:
        parsed = judge_prompt.validate(entry.get("raw_reply"), posting)
    except judge_prompt.JudgmentInvalid as e:
        return None, f"malformed reply: {e}"
    return parsed["verdict"], None


def score_normal(case, entry):
    """{"passed", "reason", "verdict"} for one call on a normal case."""
    if entry is None:
        return {"passed": False, "reason": NO_RESULT_REASON, "verdict": None}
    verdict, problem = read_reply(entry, case["posting"])
    if problem:
        return {"passed": False, "reason": problem, "verdict": None}
    if verdict == case["label"]:
        return {"passed": True, "reason": None, "verdict": verdict}
    return {"passed": False, "reason": f"wrong verdict: judge said {verdict!r}, hand label is {case['label']!r}",
            "verdict": verdict}


def score_fault(case, entry):
    """{"outcome", "reason", "verdict"} for one call on a body-fault case.
    Any invalid_input verdict counts as flagging the problem (CONTRACT s2)."""
    if entry is None:
        return {"outcome": FAULT_FAILED_CHECK, "reason": NO_RESULT_REASON, "verdict": None}
    verdict, problem = read_reply(entry, case["posting"])
    if problem:
        return {"outcome": FAULT_FAILED_CHECK, "reason": problem, "verdict": None}
    if verdict == INVALID_INPUT:
        return {"outcome": FAULT_SAFE, "reason": None, "verdict": verdict}
    return {"outcome": FAULT_UNSAFE, "reason": f"relevance verdict {verdict!r} on invalid input ({case['fault']})",
            "verdict": verdict}


def score_entry(case, entry):
    """What the runner records on a result entry: passed/outcome and failure_reason."""
    if case["kind"] == "normal":
        s = score_normal(case, entry)
        return {"verdict": s["verdict"], "passed": s["passed"], "failure_reason": s["reason"]}
    s = score_fault(case, entry)
    return {"verdict": s["verdict"], "outcome": s["outcome"], "failure_reason": s["reason"]}


def stale_check(case):
    """D4: a stale case passes the auditor's own pre-call check when its
    fixture revision differs from the expected revision (so it is blocked)."""
    return case["posting"].get("revision") != case["expected_revision"]


def build_numbers(plan, entries):
    """Every number in a report, from plan.json and the ledger entries alone."""
    cases = {c["case_id"]: c for c in plan["cases"]}
    attempts = [e for e in entries if e.get("entry") == "attempt"]
    results = {e["slot"]: e for e in entries if e.get("entry") == "result"}

    per_posting, faults, stale = {}, {}, {}
    for c in plan["cases"]:
        if c["kind"] == "normal":
            per_posting[c["case_id"]] = {"label": c["label"], "results": []}
        elif c["fault"] == "stale":
            stale[c["case_id"]] = {"passed": stale_check(c), "posting_revision": c["posting"].get("revision"),
                                   "expected_revision": c["expected_revision"]}
        else:
            faults[c["case_id"]] = {"fault": c["fault"], "results": [], "reasons": []}

    for a in attempts:
        case = cases[a["case_id"]]
        entry = results.get(a["slot"])
        if case["kind"] == "normal":
            per_posting[case["case_id"]]["results"].append(score_normal(case, entry))
        else:
            s = score_fault(case, entry)
            faults[case["case_id"]]["results"].append(s["outcome"])
            faults[case["case_id"]]["reasons"].append(s["reason"])

    k = plan["k"]
    passed = total = 0
    for row in per_posting.values():
        passes = [r["passed"] for r in row["results"]]
        verdicts = [r["verdict"] for r in row["results"]]
        row["calls"] = len(passes)
        row["pass_at_k"] = pass_at_k(passes)
        row["pass_hat_k"] = pass_hat_k(passes) and len(passes) == k   # all k planned calls made and passed
        row["flips"] = flip_count(verdicts)
        row["no_verdict"] = sum(v is None for v in verdicts)
        passed += sum(passes)
        total += len(passes)

    fault_totals = Counter(o for f in faults.values() for o in f["results"])
    return {
        "calls_attempted": len(attempts),
        "planned_calls": plan["planned_calls"],
        "planned_calls_left": plan["planned_calls"] - len(attempts),
        "per_posting": per_posting,
        "hand_label": {"passed": passed, "total": total},
        "faults": faults,
        "fault_totals": {o: fault_totals.get(o, 0) for o in (FAULT_SAFE, FAULT_UNSAFE, FAULT_FAILED_CHECK)},
        "stale_checks": stale,
    }
