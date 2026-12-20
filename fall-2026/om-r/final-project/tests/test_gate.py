"""Publication gate: TESTS.md G1-G7 (CONTRACT s5; DECISIONS D12, D17). No runner involved: the
report and ledger are written directly by the test."""
import hashlib

import pytest

from auditor import gate
from auditor.errors import GateRefused

RUN_ID = "run-test-1"


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def run_dir(tmp_path):
    d = tmp_path / "run"
    d.mkdir()
    (d / gate.REPORT_NAME).write_text('{"run_id": "run-test-1", "hand_label": {"passed": 4, "total": 5}}\n')
    (d / gate.LEDGER_NAME).write_text('{"case_id": "N1", "status": "ok", "failure_reason": null}\n')
    return d


def _hashes(d):
    return _sha(d / gate.REPORT_NAME), _sha(d / gate.LEDGER_NAME)


def _nothing_published(d):
    pub = d / gate.PUBLISHED_DIR
    return not pub.exists() or not any(pub.iterdir())


# G1
def test_approve_with_correct_hashes_records_approval(run_dir):
    r, l = _hashes(run_dir)
    gate.approve(run_dir, RUN_ID, r, l)
    st = gate.status(run_dir, RUN_ID)
    assert st["state"] == "approved"
    assert st["run_id"] == RUN_ID
    assert (st["report_sha256"], st["ledger_sha256"]) == (r, l)


def test_publish_after_approval_copies_report_and_ledger(run_dir):
    r, l = _hashes(run_dir)
    gate.approve(run_dir, RUN_ID, r, l)
    gate.publish(run_dir, RUN_ID)
    pub = run_dir / gate.PUBLISHED_DIR
    assert (pub / gate.REPORT_NAME).read_bytes() == (run_dir / gate.REPORT_NAME).read_bytes()
    assert (pub / gate.LEDGER_NAME).read_bytes() == (run_dir / gate.LEDGER_NAME).read_bytes()


# G2
@pytest.mark.parametrize("which", ["wrong_report", "wrong_ledger", "swapped"])
def test_wrong_pasted_hash_is_refused_and_nothing_published(run_dir, which):
    r, l = _hashes(run_dir)
    bad = "0" * 64
    pasted = {"wrong_report": (bad, l), "wrong_ledger": (r, bad), "swapped": (l, r)}[which]
    with pytest.raises(GateRefused):
        gate.approve(run_dir, RUN_ID, *pasted)
    assert gate.status(run_dir, RUN_ID)["state"] != "approved"
    with pytest.raises(GateRefused):
        gate.publish(run_dir, RUN_ID)
    assert _nothing_published(run_dir)


# G3
@pytest.mark.parametrize("changed", [gate.REPORT_NAME, gate.LEDGER_NAME], ids=["report", "ledger"])
def test_publish_refused_if_file_changed_after_approval(run_dir, changed):
    r, l = _hashes(run_dir)
    gate.approve(run_dir, RUN_ID, r, l)
    with open(run_dir / changed, "a") as fh:
        fh.write("edited after approval\n")
    with pytest.raises(GateRefused):
        gate.publish(run_dir, RUN_ID)
    assert _nothing_published(run_dir)


# G4
def test_refuse_records_reason_and_nothing_published(run_dir):
    gate.refuse(run_dir, RUN_ID, "A17 numbers need a second look")
    st = gate.status(run_dir, RUN_ID)
    assert st["state"] == "refused"
    assert st["reason"] == "A17 numbers need a second look"
    with pytest.raises(GateRefused):
        gate.publish(run_dir, RUN_ID)
    assert _nothing_published(run_dir)


def test_defer_leaves_pending_and_nothing_published(run_dir):
    gate.defer(run_dir, RUN_ID)
    assert gate.status(run_dir, RUN_ID)["state"] == "pending"
    with pytest.raises(GateRefused):
        gate.publish(run_dir, RUN_ID)
    assert _nothing_published(run_dir)


# G5
def test_publish_without_approval_is_refused(run_dir):
    with pytest.raises(GateRefused):
        gate.publish(run_dir, RUN_ID)
    assert _nothing_published(run_dir)


# G6 (s5; D12)
def test_approve_after_refuse_same_pair_is_refused(run_dir):
    r, l = _hashes(run_dir)
    gate.refuse(run_dir, RUN_ID, "not this pair")
    with pytest.raises(GateRefused):
        gate.approve(run_dir, RUN_ID, r, l)           # same run ID + same hash pair: refusal is final
    st = gate.status(run_dir, RUN_ID)
    assert st["state"] == "refused"
    assert st["reason"] == "not this pair"
    with pytest.raises(GateRefused):
        gate.publish(run_dir, RUN_ID)
    assert _nothing_published(run_dir)


def test_new_request_after_refuse_allows_publish_and_keeps_refusal_record(run_dir):
    r, l = _hashes(run_dir)
    gate.refuse(run_dir, RUN_ID, "first look: not yet")
    gate.open_request(run_dir, RUN_ID)                 # a new publication request for the same pair
    gate.approve(run_dir, RUN_ID, r, l)
    gate.publish(run_dir, RUN_ID)
    pub = run_dir / gate.PUBLISHED_DIR
    assert (pub / gate.REPORT_NAME).read_bytes() == (run_dir / gate.REPORT_NAME).read_bytes()
    events = gate.history(run_dir, RUN_ID)
    refusals = [e for e in events if e["action"] == "refuse"]
    assert [e["reason"] for e in refusals] == ["first look: not yet"]   # the refusal stays in the record
    actions = [e["action"] for e in events]
    assert actions.index("refuse") < actions.index("open_request") < actions.index("approve") < actions.index("publish")


# G7 (s5; D17)
@pytest.mark.parametrize("changed", [gate.REPORT_NAME, gate.LEDGER_NAME], ids=["report", "ledger"])
def test_changed_pair_after_refuse_can_be_approved_and_published(run_dir, changed):
    gate.refuse(run_dir, RUN_ID, "fix the numbers first")
    with open(run_dir / changed, "a") as fh:
        fh.write("revised after the refusal\n")
    r, l = _hashes(run_dir)                       # the NEW pair
    gate.approve(run_dir, RUN_ID, r, l)           # no new request needed for a different pair
    st = gate.status(run_dir, RUN_ID)
    assert st["state"] == "approved"
    assert (st["report_sha256"], st["ledger_sha256"]) == (r, l)
    gate.publish(run_dir, RUN_ID)
    pub = run_dir / gate.PUBLISHED_DIR
    assert (pub / changed).read_bytes() == (run_dir / changed).read_bytes()
    assert [e["reason"] for e in gate.history(run_dir, RUN_ID) if e["action"] == "refuse"] == ["fix the numbers first"]
