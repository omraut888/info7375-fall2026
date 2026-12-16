"""Publication gate (CONTRACT s5). INTERFACE ONLY."""

REPORT_NAME = "report.json"
LEDGER_NAME = "ledger.jsonl"
PUBLISHED_DIR = "published"


def approve(run_dir, run_id, report_sha256, ledger_sha256):
    """Check the pasted hashes against the current report and ledger and record
    the approval against run_id and the hash pair. Raise errors.GateRefused on
    any mismatch."""
    raise NotImplementedError


def refuse(run_dir, run_id, reason):
    """Close the publication request and record the reason. Publishes nothing."""
    raise NotImplementedError


def defer(run_dir, run_id):
    """Leave the publication request pending. Publishes nothing."""
    raise NotImplementedError


def publish(run_dir, run_id):
    """Copy report and ledger into run_dir/published/. Raise errors.GateRefused
    unless an approval exists whose hash pair matches the current files."""
    raise NotImplementedError


def status(run_dir, run_id):
    """Return {"run_id", "state": "approved" | "refused" | "pending",
    "reason", "report_sha256", "ledger_sha256"}."""
    raise NotImplementedError
