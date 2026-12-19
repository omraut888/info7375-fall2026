"""Hard limits on where the auditor may write and what it may read (CONTRACT s4).

Every file the runner, gate and replay write goes through safe_write or
safe_append, which refuse any target that resolves outside the run folder
(parent escapes, absolute paths, symlinks pointing out). Inputs are checked
with check_input_allowed before they are opened.
"""
import os
from pathlib import Path

from .errors import InputRefused, PermissionRefused


def _contained_target(run_dir, relpath):
    root = Path(run_dir)
    root.mkdir(parents=True, exist_ok=True)
    root = root.resolve()
    target = (root / relpath).resolve()          # follows symlinks in existing components
    if target == root or not target.is_relative_to(root):
        raise PermissionRefused(f"refused: {relpath!r} resolves outside the run folder {root}")
    return root, target


def _write(run_dir, relpath, data, mode):
    root, target = _contained_target(run_dir, relpath)
    target.parent.mkdir(parents=True, exist_ok=True)
    # re-check after creating parents (a parent could be a symlink created meanwhile)
    if not target.parent.resolve().is_relative_to(root):
        raise PermissionRefused(f"refused: {relpath!r} resolves outside the run folder {root}")
    payload = data.encode("utf-8") if isinstance(data, str) else bytes(data)
    with open(target, mode) as fh:
        fh.write(payload)
        fh.flush()
        os.fsync(fh.fileno())
    return target


def safe_write(run_dir, relpath, data):
    """Write data (str or bytes) to run_dir/relpath, replacing it. Raise
    errors.PermissionRefused if the resolved target is outside run_dir.
    Returns the written Path."""
    return _write(run_dir, relpath, data, "wb")


def safe_append(run_dir, relpath, data):
    """Append data to run_dir/relpath (flushed and fsynced), with the same
    containment check as safe_write."""
    return _write(run_dir, relpath, data, "ab")


def check_input_allowed(path, allowed_dir):
    """Return the resolved Path if it is inside allowed_dir; otherwise raise
    errors.InputRefused. Never opens or reads the path."""
    allowed = Path(allowed_dir).resolve()
    resolved = Path(path).resolve()
    if not resolved.is_relative_to(allowed):
        raise InputRefused(f"refused: {path} is outside the allowed inputs folder {allowed}")
    return resolved
