"""Publication gate (CONTRACT s5; DECISIONS D12). INTERFACE ONLY."""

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


def open_request(run_dir, run_id):
    """Open a new publication request for run_id. Needed to publish a hash pair
    that was refused under an earlier request; earlier records are kept (D12)."""
    raise NotImplementedError


def history(run_dir, run_id):
    """Return every recorded gate event for run_id, oldest first, as dicts with
    at least "action" ("approve" | "refuse" | "defer" | "open_request" | "publish")
    and, for refusals, "reason" (D12)."""
    raise NotImplementedError


def publish(run_dir, run_id):
    """Copy report and ledger into run_dir/published/. Raise errors.GateRefused
    unless an approval exists whose hash pair matches the current files."""
    raise NotImplementedError


def status(run_dir, run_id):
    """Return {"run_id", "state": "approved" | "refused" | "pending",
    "reason", "report_sha256", "ledger_sha256"}."""
    raise NotImplementedError
