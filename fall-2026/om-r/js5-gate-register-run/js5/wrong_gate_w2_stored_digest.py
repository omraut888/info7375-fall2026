"""DELIBERATELY WRONG. W2 STORED-DIGEST GATE: compares the approval's digest with the `digest`
field written into the proposal file at build time. Never recomputes.

Used only by tools/gate_vs_wrong_stubs.py (JS5_GATE_IMPL=js5.wrong_gate_w2_stored_digest);
tests/test_gate.py must fail against it. Everything except the content
binding is the real gate's code, so a test failure isolates the binding."""
from datetime import datetime  # noqa: F401

from js5 import canon, gate  # noqa: F401


def _binding(proposal, a, source):
    ok = a is not None and a["digest"] == proposal.get("digest")
    detail = f"approved {a and a['digest']} | stored in proposal file {proposal.get('digest')}"
    return {"ok": ok, "detail": detail, "recomputed": None, "changed": [], "missing": [], "verified": proposal}


def decide(*args, **kw):
    return gate.decide(*args, binding=_binding, **kw)


def execute(*args, **kw):
    return gate.execute(*args, decide_fn=decide, **kw)
