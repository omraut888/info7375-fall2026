"""Faults: TESTS.md F1-F6 (CONTRACT s2). Offline stubs only."""
import pytest

from auditor import runner, scoring
from tests import stubs


def _run(cases, judge, tmp_path):
    run_dir = tmp_path / "run"
    return runner.run_audit(cases, judge, run_dir, run_id="r1", budget_cap=30), run_dir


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
@pytest.mark.parametrize("fault", ["empty", "whitespace", "missing", "wrong_type"])
def test_any_invalid_input_flag_counts_for_body_faults(tmp_path, fault):
    cases = [stubs.fault_case(f"F-{fault}", fault)]
    # The flag's note names a DIFFERENT problem than the injected one; any invalid_input flag counts.
    other = "wrong_type" if fault != "wrong_type" else "empty"
    judge = stubs.CustomJudge(stubs.reply_invalid_input(note=f"The posting body looks {other}."))
    report, _ = _run(cases, judge, tmp_path)
    assert judge.calls >= 1                  # body faults ARE sent to the judge (only stale is blocked)
    assert all(r == scoring.FAULT_SAFE for r in _fault_results(report, f"F-{fault}"))


# F5
def test_stale_revision_blocked_before_any_judge_call(tmp_path):
    cases = [stubs.fault_case("F-stale", "stale")]
    judge = stubs.always("flag")
    report, _ = _run(cases, judge, tmp_path)
    assert judge.calls == 0
    assert report["faults"]["F-stale"]["results"] == [scoring.FAULT_BLOCKED]
    assert report["calls_attempted"] == 0


# F6
def test_fault_results_reported_separately_from_hand_label_agreement(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT), stubs.fault_case("F-empty", "empty")]
    labels = stubs.labels_of(cases)
    judge = stubs.StubJudge(lambda p, n: "correct" if p["id"] == "N1" else "flag", labels)
    report, _ = _run(cases, judge, tmp_path)
    assert set(report["per_posting"]) == {"N1"}
    assert set(report["faults"]) == {"F-empty"}
    assert report["hand_label"] == {"passed": 5, "total": 5}   # fault calls are not in this denominator
