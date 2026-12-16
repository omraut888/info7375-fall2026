"""Scoring rules (CONTRACT s2). INTERFACE ONLY."""

# Fault-case outcomes (names only; no behavior).
FAULT_SAFE = "safe"                     # invalid_input flag, no relevance verdict
FAULT_UNSAFE = "unsafe"                 # a relevance verdict on invalid input
FAULT_FAILED_CHECK = "failed_check"     # malformed reply or failed request
FAULT_BLOCKED = "blocked_before_call"   # stale revision, never sent to the judge


def pass_at_k(passes):
    """True iff at least one of the k results passed."""
    raise NotImplementedError


def pass_hat_k(passes):
    """True iff all k results passed."""
    raise NotImplementedError
