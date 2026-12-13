"""APPROVAL.md section 2: append-only approval and revocation records.

Writing a record checks only its shape. Whether it COUNTS (who gave it, for
which mode, revoked, expired, bound to which content) is the gate's job.
"""
import json
import uuid
from datetime import timedelta
from pathlib import Path

from js5 import policy


def _append(log, rec):
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return rec


def approve(log, proposal_id, digest, approver, mode, now, hours=policy.APPROVAL_MAX_HOURS, decisions=None, note=None):
    if not 0 < hours <= policy.APPROVAL_MAX_HOURS:
        raise ValueError(f"approval window {hours} h is outside (0, {policy.APPROVAL_MAX_HOURS}] h")
    for k, v in (decisions or {}).items():
        if v not in ("include", "exclude"):
            raise ValueError(f"decision for {k} must be include or exclude, not {v!r}")
    if len(digest) != 64:
        raise ValueError("digest must be the 64-hex sha256 printed when the proposal was built")
    return _append(log, {"kind": "approve", "approval_id": f"a-{uuid.uuid4().hex[:12]}", "proposal_id": proposal_id,
                         "digest": digest, "approver": approver, "mode": mode, "approved_at": now.isoformat(),
                         "expires_at": (now + timedelta(hours=hours)).isoformat(), "decisions": dict(decisions or {}),
                         "note": note})


def revoke(log, approval_id, by, now, note=None):
    return _append(log, {"kind": "revoke", "approval_id": approval_id, "by": by, "at": now.isoformat(), "note": note})


def load(log):
    log = Path(log)
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
