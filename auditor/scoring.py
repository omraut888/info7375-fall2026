"""Scoring rules (CONTRACT s2; DECISIONS D1, D4, D7). INTERFACE ONLY."""

INVALID_INPUT = "invalid_input"         # D1: a third value of the "verdict" field

# Fault-case outcomes for the judge's fault-safety results (names only; no behavior).
# A blocked stale case is NOT one of these; it has its own stale_checks row (D4).
FAULT_SAFE = "safe"                     # invalid_input verdict, no relevance verdict
FAULT_UNSAFE = "unsafe"                 # a relevance verdict on invalid input
FAULT_FAILED_CHECK = "failed_check"     # malformed reply or failed request


def pass_at_k(passes):
    """True iff at least one of the k results passed."""
    raise NotImplementedError


def pass_hat_k(passes):
    """True iff all k results passed."""
    raise NotImplementedError


def flip_count(verdicts):
    """How many of the k verdicts differ from the most common verdict (D7)."""
    raise NotImplementedError
