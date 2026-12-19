"""Held-out discipline (CONTRACT s3; DECISIONS D10, D11). INTERFACE ONLY."""

SPLIT_PATH = "fixtures/split.json"      # repo-relative; must be committed (D10)
SCORING_PATH = "auditor/scoring.py"     # repo-relative; hashed into the freeze (D11)
FREEZE_PATH = "fixtures/freeze.json"    # repo-relative; must be committed and clean (D19)


def load_split(path=SPLIT_PATH):
    """Return {"dev": [5 posting ids], "heldout": [20 posting ids]} from the committed split file."""
    raise NotImplementedError


def write_freeze(freeze_path, prompt_text, scoring_path, split_path):
    """Write freeze_path holding the sha256 of prompt_text, of the file at
    scoring_path, and of the file at split_path (D11)."""
    raise NotImplementedError


def check_freeze(freeze_path, prompt_text, scoring_path, split_path):
    """Raise errors.FreezeMismatch if any current sha256 differs from the freeze (D11)."""
    raise NotImplementedError
