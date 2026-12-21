"""Judge models the auditor may call, and each model's project budget
(CONTRACT-AMENDMENT-1; DECISIONS D38). No network access.

claude-opus-5-5 is the original judge: it keeps the 140-attempt project cap
(CONTRACT s4; D13). claude-sonnet-5-5 is the comparison judge: it has its own
cap of 115 that starts at 0. A ledger entry written before D38 carries no
"judge_model" field and is read as claude-opus-5-5.
"""
from .errors import LiveCallRefused

DEFAULT_JUDGE_MODEL = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"
ALLOWED_JUDGE_MODELS = (DEFAULT_JUDGE_MODEL, SONNET)
PROJECT_BUDGETS = {DEFAULT_JUDGE_MODEL: 140, SONNET: 115}
RUN_ID_TAGS = {DEFAULT_JUDGE_MODEL: None, SONNET: "sonnet"}   # the default model's run ids are unchanged


def check_allowed(model):
    """Raise errors.LiveCallRefused unless model is on the allowlist."""
    if model not in ALLOWED_JUDGE_MODELS:
        raise LiveCallRefused(f"judge model {model!r} is not allowed; allowed: {', '.join(ALLOWED_JUDGE_MODELS)}")
    return model


def model_of(entry_or_plan):
    """The judge model a plan or ledger entry was recorded with (missing = the original opus judge)."""
    return entry_or_plan.get("judge_model", DEFAULT_JUDGE_MODEL)
