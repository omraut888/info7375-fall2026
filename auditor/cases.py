"""Building cases from vendored postings (DECISIONS D3, D4, D26, D27). INTERFACE ONLY."""

FAULT_TYPES = ("empty", "whitespace", "missing", "wrong_type", "stale")
WRONG_TYPE_BODY = 12345   # D27


def build_cases(postings, ids, phase):
    """Normal cases for the postings whose ids are listed (in that order), plus
    the five fault cases generated from the first listed posting (D26)."""
    raise NotImplementedError
