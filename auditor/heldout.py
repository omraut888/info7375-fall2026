"""Held-out discipline (CONTRACT s3). INTERFACE ONLY."""

SPLIT_PATH = "fixtures/split.json"  # repo-relative; must be committed


def load_split(path=SPLIT_PATH):
    """Return {"dev": [posting ids], "heldout": [posting ids]} from the committed split file."""
    raise NotImplementedError


def write_freeze(freeze_path, prompt_text, scoring_rules_text):
    """Record the frozen prompt and scoring rules before the held-out set is opened."""
    raise NotImplementedError


def check_freeze(freeze_path, prompt_text, scoring_rules_text):
    """Raise errors.FreezeMismatch if prompt_text or scoring_rules_text differ from the freeze."""
    raise NotImplementedError
