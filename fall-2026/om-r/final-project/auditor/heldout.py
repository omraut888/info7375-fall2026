"""Held-out discipline (CONTRACT s3; DECISIONS D10, D11, D19)."""
import hashlib
import json
import subprocess
from pathlib import Path

from .errors import FreezeMismatch, FreezeNotCommitted

REPO = Path(__file__).resolve().parents[1]
SPLIT_PATH = "fixtures/split.json"      # repo-relative; must be committed (D10)
SCORING_PATH = "auditor/scoring.py"     # repo-relative; hashed into the freeze (D11)
FREEZE_PATH = "fixtures/freeze.json"    # repo-relative; must be committed and clean (D19)

FREEZE_KEYS = ("judge_prompt_sha256", "scoring_sha256", "split_sha256")


def repo_path(path):
    """Repo-relative paths are taken relative to the repository root, not the cwd."""
    path = Path(path)
    return path if path.is_absolute() else REPO / path


def load_split(path=SPLIT_PATH):
    """Return {"seed", "dev": [5 posting ids], "heldout": [20 posting ids]} from the committed split file."""
    split = json.loads(repo_path(path).read_text())
    dev, held = split.get("dev"), split.get("heldout")
    if not isinstance(dev, list) or not isinstance(held, list):
        raise ValueError(f"{path}: 'dev' and 'heldout' must be lists")
    if len(set(dev)) != len(dev) or len(set(held)) != len(held) or set(dev) & set(held):
        raise ValueError(f"{path}: dev and heldout must be duplicate-free and disjoint")
    return {"seed": split.get("seed"), "dev": dev, "heldout": held}


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def current_hashes(prompt_text, scoring_path, split_path):
    return {"judge_prompt_sha256": _sha_bytes(prompt_text.encode("utf-8")),        # D21
            "scoring_sha256": _sha_bytes(repo_path(scoring_path).read_bytes()),
            "split_sha256": _sha_bytes(repo_path(split_path).read_bytes())}


def write_freeze(freeze_path, prompt_text, scoring_path, split_path):
    """Write freeze_path holding the sha256 of prompt_text, of the file at
    scoring_path, and of the file at split_path (D11). Hashes only: no paths,
    so the committed file carries nothing machine-specific."""
    data = current_hashes(prompt_text, scoring_path, split_path)
    repo_path(freeze_path).write_text(json.dumps(data, indent=2) + "\n")
    return data


def check_freeze(freeze_path, prompt_text, scoring_path, split_path):
    """Raise errors.FreezeMismatch if any current sha256 differs from the freeze (D11)."""
    try:
        frozen = json.loads(repo_path(freeze_path).read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise FreezeMismatch(f"cannot read freeze file {freeze_path}: {e}") from None
    now = current_hashes(prompt_text, scoring_path, split_path)
    differ = [k for k in FREEZE_KEYS if frozen.get(k) != now[k]]
    if differ:
        raise FreezeMismatch(f"held-out run refused: {', '.join(differ)} differ from the freeze")


def require_committed(path):
    """Raise errors.FreezeNotCommitted unless path is tracked by git and has no
    uncommitted changes (D19). Used for the freeze file, and for the split
    before a live run (D10)."""
    path = repo_path(path)
    if not path.is_file():
        raise FreezeNotCommitted(f"{path.name} does not exist")
    cwd, name = path.parent, path.name
    try:
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", "--", name], cwd=cwd,
                                 capture_output=True, text=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "--", name], cwd=cwd,
                               capture_output=True, text=True)
    except OSError as e:
        raise FreezeNotCommitted(f"cannot run git to check {name}: {e}") from None
    if tracked.returncode != 0:
        raise FreezeNotCommitted(f"{name} is not tracked by git")
    if dirty.returncode != 0 or dirty.stdout.strip():
        raise FreezeNotCommitted(f"{name} has uncommitted changes")
