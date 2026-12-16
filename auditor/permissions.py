"""Hard limits on where the auditor may write and what it may read (CONTRACT s4). INTERFACE ONLY."""


def safe_write(run_dir, relpath, data):
    """Write data to run_dir/relpath. Raise errors.PermissionRefused if the
    resolved target is outside run_dir. Returns the written Path."""
    raise NotImplementedError


def check_input_allowed(path, allowed_dir):
    """Return the resolved Path if it is inside allowed_dir; otherwise raise
    errors.InputRefused. Must not open or read the path."""
    raise NotImplementedError
