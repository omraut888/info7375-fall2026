"""DELIBERATELY WRONG. W3 PROPOSAL-FILE GATE: recomputes the digest from the proposal file's own
items (so an edited file is caught) but never re-reads the current source
(so a posting changed upstream is not). This is PLAN.md's draft bug R1.

Used only by tools/gate_vs_wrong_stubs.py (JS5_GATE_IMPL=js5.wrong_gate_w3_proposal_file);
tests/test_gate.py must fail against it. Everything except the content
binding is the real gate's code, so a test failure isolates the binding."""
from datetime import datetime  # noqa: F401

from js5 import canon, gate  # noqa: F401


def _binding(proposal, a, source):
    recomputed = canon.proposal_digest(proposal)
    ok = a is not None and a["digest"] == recomputed
    detail = f"approved {a and a['digest']} | recomputed from the proposal file only {recomputed}"
    return {"ok": ok, "detail": detail, "recomputed": None, "changed": [], "missing": [], "verified": proposal}


def decide(*args, **kw):
    return gate.decide(*args, binding=_binding, **kw)


def execute(*args, **kw):
    return gate.execute(*args, decide_fn=decide, **kw)
