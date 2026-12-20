"""Publication gate (CONTRACT s5; DECISIONS D12, D17, D35).

Every gate event is appended to <run>/gate.jsonl (inside the run folder,
never elsewhere). State is derived from the events of the current
publication request: the last approve / refuse / defer decides it, and
open_request starts a new request (D12). A refusal binds only its run ID and
hash pair (D17).
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import permissions
from .errors import GateRefused

REPORT_NAME = "report.json"
LEDGER_NAME = "ledger.jsonl"
PUBLISHED_DIR = "published"
GATE_LOG = "gate.jsonl"

DECISIONS = ("approve", "refuse", "defer")


def _sha(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def current_hashes(run_dir):
    run_dir = Path(run_dir)
    return _sha(run_dir / REPORT_NAME), _sha(run_dir / LEDGER_NAME)


def _record(run_dir, run_id, action, **fields):
    r, l = current_hashes(run_dir)
    event = {"action": action, "run_id": run_id,
             "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "report_sha256": r, "ledger_sha256": l, **fields}
    permissions.safe_append(run_dir, GATE_LOG, json.dumps(event) + "\n")
    return event


def history(run_dir, run_id):
    """Every recorded gate event for run_id, oldest first, as dicts with
    "action" ("approve" | "refuse" | "defer" | "open_request" | "publish")
    and, for refusals, "reason" (D12)."""
    log = Path(run_dir) / GATE_LOG
    if not log.is_file():
        return []
    events = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
    return [e for e in events if e.get("run_id") == run_id]


def _current_request(events):
    """Events since the last open_request."""
    starts = [i for i, e in enumerate(events) if e["action"] == "open_request"]
    return events[starts[-1] + 1:] if starts else events


def _report_run_id(run_dir):
    try:
        data = json.loads((Path(run_dir) / REPORT_NAME).read_text())
    except (OSError, ValueError):
        return None
    return data.get("run_id") if isinstance(data, dict) else None


def approve(run_dir, run_id, report_sha256, ledger_sha256):
    """Check the pasted hashes against the current report and ledger and record
    the approval against run_id and the hash pair. Raise errors.GateRefused on
    any mismatch, or if this pair was refused in the current request (D12)."""
    r, l = current_hashes(run_dir)
    if r is None or l is None:
        raise GateRefused("approve refused: report.json or ledger.jsonl is missing")
    found = _report_run_id(run_dir)
    if found is not None and found != run_id:
        raise GateRefused(f"approve refused: report.json belongs to run {found!r}, not {run_id!r}")
    pasted = ((report_sha256 or "").strip().lower(), (ledger_sha256 or "").strip().lower())
    if pasted != (r, l):
        bad = [n for n, p, c in (("report", pasted[0], r), ("ledger", pasted[1], l)) if p != c]
        raise GateRefused(f"approve refused: pasted {' and '.join(bad)} sha256 does not match the current file")
    for e in _current_request(history(run_dir, run_id)):
        if e["action"] == "refuse" and (e["report_sha256"], e["ledger_sha256"]) == (r, l):
            raise GateRefused("approve refused: this run ID and hash pair was refused "
                              f"({e.get('reason')!r}); open a new publication request to reconsider it")
    return _record(run_dir, run_id, "approve")


def refuse(run_dir, run_id, reason):
    """Close the publication request and record the reason. Publishes nothing."""
    if not reason or not str(reason).strip():
        raise GateRefused("refuse needs a reason")
    return _record(run_dir, run_id, "refuse", reason=str(reason))


def defer(run_dir, run_id):
    """Leave the publication request pending. Publishes nothing."""
    return _record(run_dir, run_id, "defer")


def open_request(run_dir, run_id):
    """Open a new publication request for run_id. Needed to publish a hash pair
    that was refused under an earlier request; earlier records are kept (D12)."""
    return _record(run_dir, run_id, "open_request")


def _decision(run_dir, run_id):
    decisions = [e for e in _current_request(history(run_dir, run_id)) if e["action"] in DECISIONS]
    return decisions[-1] if decisions else None


def status(run_dir, run_id):
    """Return {"run_id", "state": "approved" | "refused" | "pending",
    "reason", "report_sha256", "ledger_sha256"} plus whether the current files
    still match the decided pair and whether that pair was published."""
    last = _decision(run_dir, run_id)
    r, l = current_hashes(run_dir)
    state = {"approve": "approved", "refuse": "refused"}.get(last["action"] if last else None, "pending")
    pair = (last["report_sha256"], last["ledger_sha256"]) if last and state != "pending" else (r, l)
    published = any(e["action"] == "publish" and (e["report_sha256"], e["ledger_sha256"]) == pair
                    for e in history(run_dir, run_id)) if state == "approved" else False
    return {"run_id": run_id, "state": state, "reason": last.get("reason") if last else None,
            "report_sha256": pair[0], "ledger_sha256": pair[1],
            "current_files_match": pair == (r, l), "published": published}


def publish(run_dir, run_id):
    """Copy report and ledger into run_dir/published/. Raise errors.GateRefused
    unless an approval exists whose hash pair matches the current files."""
    last = _decision(run_dir, run_id)
    if last is None or last["action"] != "approve":
        state = "pending" if last is None else {"refuse": "refused", "defer": "pending"}[last["action"]]
        raise GateRefused(f"publish refused: run {run_id} is {state}, not approved")
    run_dir = Path(run_dir)
    data = {}
    for name, approved in ((REPORT_NAME, last["report_sha256"]), (LEDGER_NAME, last["ledger_sha256"])):
        blob = (run_dir / name).read_bytes() if (run_dir / name).is_file() else None
        if blob is None or hashlib.sha256(blob).hexdigest() != approved:
            raise GateRefused(f"publish refused: {name} changed after approval; review and approve the new pair")
        data[name] = blob                  # publish exactly the bytes that were checked
    for name, blob in data.items():
        permissions.safe_write(run_dir, f"{PUBLISHED_DIR}/{name}", blob)
    return _record(run_dir, run_id, "publish")
