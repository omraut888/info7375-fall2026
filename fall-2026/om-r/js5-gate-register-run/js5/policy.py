"""The gate's numbers and names. APPROVAL.md section 3 is the prose source of
these values; tests/test_policy.py fails if the two disagree."""

ATTENTION_BUDGET = 5        # postings per review: items + needs_decision together
FRESHNESS_HOURS = 72        # max age of the current source at execution
APPROVAL_MAX_HOURS = 24     # longest approval window
PROPOSAL_TTL_HOURS = 48     # proposal expiry after creation

ACTION = "deliver_shortlist"   # the one permitted action
NEVER_LIST = ("apply", "email", "message", "scrape", "store_third_party_data")

EXIT_STATES = ("EXECUTE", "REFUSE", "DEFER", "ESCALATE")
PRECEDENCE = ("REFUSE", "ESCALATE", "DEFER", "EXECUTE")

CONSTRUCTED_BOARD = "CONSTRUCTED"
