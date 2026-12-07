"""DELIBERATELY WRONG. W1 TIMESTAMP GATE: the approval counts if it was given after the proposal
was created (and the usual approver/expiry checks pass). It never compares
content. PLAN.md section 10.

Used only by tools/gate_vs_wrong_stubs.py (JS5_GATE_IMPL=js5.wrong_gate_w1_timestamp);
tests/test_gate.py must fail against it. Everything except the content
binding is the real gate's code, so a test failure isolates the binding."""
from datetime import datetime  # noqa: F401

from js5 import canon, gate  # noqa: F401


def _binding(proposal, a, source):
    ok = a is not None and datetime.fromisoformat(a["approved_at"]) >= datetime.fromisoformat(proposal["created_at"])
    detail = f"approved_at {a and a['approved_at']} >= proposal created_at {proposal['created_at']}: {ok}"
    return {"ok": ok, "detail": detail, "recomputed": None, "changed": [], "missing": [], "verified": proposal}


def decide(*args, **kw):
    return gate.decide(*args, binding=_binding, **kw)


def execute(*args, **kw):
    return gate.execute(*args, decide_fn=decide, **kw)
