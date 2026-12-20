"""Replay: TESTS.md R1-R4 (CONTRACT s3; DECISIONS D22, D25). Offline stubs only."""
import pytest

from auditor import live, replay
from auditor.errors import ReplayRefused
from tests import stubs

NUMBERS = ("per_posting", "hand_label", "faults", "stale_checks",
           "calls_attempted", "planned_calls_left", "stop_reason")


def _mixed_run(tmp_path):
    """A recorded stub run with every kind of outcome: pass, wrong, malformed,
    failed request, safe and unsafe faults, a blocked stale case."""
    cases = [stubs.normal_case("N1", stubs.RELEVANT), stubs.normal_case("N2", stubs.NOT_RELEVANT),
             stubs.fault_case("F-empty", "empty"), stubs.fault_case("F-missing", "missing"),
             stubs.fault_case("F-stale", "stale")]
    judge = stubs.per_posting({
        "N1": ["correct", "wrong", "malformed", "fail", "correct"],
        "N2": ["correct", "correct", "wrong", "correct", "correct"],
        "F-empty": ["flag"],
        "F-missing": ["relevant"],
    }, labels=stubs.labels_of(cases))
    run_dir = tmp_path / "runs" / "r1"
    original = stubs.run(cases, judge, run_dir, run_id="r1", budget_cap=30)
    return run_dir, original


def _tripwires(monkeypatch):
    import anthropic
    calls = []
    monkeypatch.setattr(anthropic, "Anthropic", lambda *a, **kw: calls.append("client") or pytest.fail("client"))
    monkeypatch.setattr(live, "live_judge", lambda *a, **kw: calls.append("live") or pytest.fail("live"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return calls


# R1 (s3 "zero live calls"; D22)
def test_replay_makes_zero_live_calls(tmp_path, monkeypatch):
    run_dir, _ = _mixed_run(tmp_path)
    calls = _tripwires(monkeypatch)
    replay.replay(run_dir)
    assert calls == []


# R2 (D22)
def test_replay_report_is_labeled(tmp_path):
    run_dir, original = _mixed_run(tmp_path)
    rep = replay.replay(run_dir)
    assert rep["label"] == "REPLAY of run r1"
    assert not original["label"].startswith("REPLAY")
    assert stubs.read_report(run_dir) == original          # the original report is untouched


# R3 (D22, D25)
def test_replay_reproduces_original_numbers(tmp_path):
    run_dir, original = _mixed_run(tmp_path)
    rep = replay.replay(run_dir)
    for key in NUMBERS:
        assert rep[key] == original[key], key


# R4 (D22)
@pytest.mark.parametrize("damage", ["missing", "corrupt_line", "missing_plan"])
def test_replay_refuses_missing_or_corrupt_ledger(tmp_path, damage):
    run_dir, _ = _mixed_run(tmp_path)
    if damage == "missing":
        (run_dir / "ledger.jsonl").unlink()
    elif damage == "corrupt_line":
        with open(run_dir / "ledger.jsonl", "a") as fh:
            fh.write('{"entry": "result", "case_id": "N1", truncated\n')
    else:
        (run_dir / "plan.json").unlink()
    with pytest.raises(ReplayRefused):
        replay.replay(run_dir)
