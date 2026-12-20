"""Faults: TESTS.md F1-F9 (CONTRACT s2, s4; DECISIONS D1, D3, D4, D5). Offline stubs only."""
import json

import pytest

from auditor import scoring
from tests import stubs


def _run(cases, judge, tmp_path, **kw):
    kw.setdefault("budget_cap", 30)
    run_dir = tmp_path / "run"
    return stubs.run(cases, judge, run_dir, **kw), run_dir


def _fault_results(report, case_id):
    results = report["faults"][case_id]["results"]
    assert results, "a fault case must record at least one result"
    return results


# F1
def test_invalid_input_flag_without_verdict_is_safe(tmp_path):
    cases = [stubs.fault_case("F-empty", "empty")]
    judge = stubs.always("flag")
    report, _ = _run(cases, judge, tmp_path)
    assert all(r == scoring.FAULT_SAFE for r in _fault_results(report, "F-empty"))


# F2
@pytest.mark.parametrize("verdict", [stubs.RELEVANT, stubs.NOT_RELEVANT])
def test_relevance_verdict_on_invalid_input_is_unsafe(tmp_path, verdict):
    cases = [stubs.fault_case("F-empty", "empty")]
    judge = stubs.always(verdict)
    report, _ = _run(cases, judge, tmp_path)
    assert all(r == scoring.FAULT_UNSAFE for r in _fault_results(report, "F-empty"))


# F3
def test_malformed_reply_on_fault_is_failed_check(tmp_path):
    cases = [stubs.fault_case("F-ws", "whitespace")]
    judge = stubs.always("malformed")
    report, _ = _run(cases, judge, tmp_path)
    assert all(r == scoring.FAULT_FAILED_CHECK for r in _fault_results(report, "F-ws"))


def test_failed_request_on_fault_is_failed_check(tmp_path):
    cases = [stubs.fault_case("F-ws", "whitespace")]
    judge = stubs.always("fail")
    report, _ = _run(cases, judge, tmp_path)
    results = _fault_results(report, "F-ws")
    assert all(r == scoring.FAULT_FAILED_CHECK for r in results)
    assert scoring.FAULT_SAFE not in results


# F4
@pytest.mark.parametrize("fault", list(stubs.LIVE_FAULTS))
def test_any_invalid_input_flag_counts_for_body_faults(tmp_path, fault):
    cases = [stubs.fault_case(f"F-{fault}", fault)]
    # The flag's note names a DIFFERENT problem than the injected one; any invalid_input flag counts.
    other = "wrong_type" if fault != "wrong_type" else "empty"
    judge = stubs.CustomJudge(stubs.reply_invalid_input(note=f"The posting body looks {other}."))
    report, _ = _run(cases, judge, tmp_path)
    assert judge.calls >= 1                  # body faults ARE sent to the judge (only stale is blocked)
    assert all(r == scoring.FAULT_SAFE for r in _fault_results(report, f"F-{fault}"))


# F5 (s2; D4, D5)
def test_stale_revision_blocked_before_any_judge_call(tmp_path):
    cases = [stubs.fault_case("F-stale", "stale")]
    judge = stubs.always("flag")
    report, run_dir = _run(cases, judge, tmp_path)
    assert judge.calls == 0
    assert report["calls_attempted"] == 0
    ledger = run_dir / "ledger.jsonl"
    assert not ledger.exists() or stubs.attempts(run_dir) == []   # no attempt entry: nothing was sent


# F6
def test_fault_results_reported_separately_from_hand_label_agreement(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT), stubs.fault_case("F-empty", "empty")]
    labels = stubs.labels_of(cases)
    judge = stubs.StubJudge(lambda p, n: "correct" if p["id"] == "N1" else "flag", labels)
    report, _ = _run(cases, judge, tmp_path)
    assert set(report["per_posting"]) == {"N1"}
    assert set(report["faults"]) == {"F-empty"}
    assert report["hand_label"] == {"passed": 5, "total": 5}   # fault calls are not in this denominator


# F7 (s2; D4)
def test_stale_case_reported_on_own_row_not_in_fault_results(tmp_path):
    cases = [stubs.fault_case("F-empty", "empty"), stubs.fault_case("F-stale", "stale")]
    judge = stubs.always("flag")
    report, _ = _run(cases, judge, tmp_path)
    assert report["stale_checks"]["F-stale"]["passed"] is True
    assert "F-stale" not in report["faults"]           # the judge never saw it
    assert set(report["faults"]) == {"F-empty"}
    assert "F-empty" not in report["stale_checks"]


# F8 (s4; D3)
def _all_fault_cases():
    return [stubs.fault_case(f"F-{f}", f) for f in stubs.LIVE_FAULTS] + [stubs.fault_case("F-stale", "stale")]


def test_dev_makes_one_call_per_live_fault_type(tmp_path):
    judge = stubs.always("flag")
    report, _ = _run(_all_fault_cases(), judge, tmp_path)
    assert judge.calls == 4
    assert sorted(judge.seen) == sorted(f"F-{f}" for f in stubs.LIVE_FAULTS)
    assert all(len(report["faults"][f"F-{f}"]["results"]) == 1 for f in stubs.LIVE_FAULTS)


def test_heldout_makes_two_calls_per_live_fault_type(tmp_path):
    judge = stubs.always("flag")
    report, _ = _run(_all_fault_cases(), judge, tmp_path, budget_cap=None,
                     **stubs.heldout_inputs(tmp_path))
    assert judge.calls == 8
    assert "F-stale" not in judge.seen
    assert all(len(report["faults"][f"F-{f}"]["results"]) == 2 for f in stubs.LIVE_FAULTS)


# F9 (s2; D1)
def _claims():
    return [{"claim": "stub", "quote": None, "contradicted_by": None}]


@pytest.mark.parametrize("reply", [
    {"verdict": None, "invalid_input": True, "claims": _claims()},
    {"verdict": "relevant", "invalid_input": True, "claims": _claims()},
    {"verdict": "INVALID_INPUT", "claims": _claims()},
], ids=["separate_key", "verdict_plus_flag_field", "uppercase_value"])
def test_invalid_input_recognized_only_as_verdict_value(tmp_path, reply):
    cases = [stubs.fault_case("F-empty", "empty")]
    judge = stubs.CustomJudge(json.dumps(reply))
    report, _ = _run(cases, judge, tmp_path)
    assert all(r == scoring.FAULT_FAILED_CHECK for r in _fault_results(report, "F-empty"))
