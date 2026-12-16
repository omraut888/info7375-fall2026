"""Scoring: TESTS.md S1-S3 (CONTRACT s2). Offline stubs only."""
import pytest

from auditor import runner, scoring
from tests import stubs


def _run(cases, judge, tmp_path):
    run_dir = tmp_path / "run"
    return runner.run_audit(cases, judge, run_dir, run_id="r1", budget_cap=30), run_dir


# S1
def test_valid_matching_verdict_passes(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report, _ = _run(cases, judge, tmp_path)
    results = report["per_posting"]["N1"]["results"]
    assert len(results) == 5
    assert all(r["passed"] is True for r in results)
    assert report["hand_label"] == {"passed": 5, "total": 5}


# S2
def test_wrong_verdict_fails_and_stays_in_denominator(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT)]
    judge = stubs.always("wrong", labels=stubs.labels_of(cases))
    report, _ = _run(cases, judge, tmp_path)
    results = report["per_posting"]["N1"]["results"]
    assert len(results) == 5
    assert all(r["passed"] is False and r["reason"] for r in results)
    assert report["hand_label"] == {"passed": 0, "total": 5}


def test_malformed_reply_fails_and_stays_in_denominator(tmp_path):
    cases = [stubs.normal_case("N1", stubs.NOT_RELEVANT)]
    judge = stubs.always("malformed")
    report, _ = _run(cases, judge, tmp_path)
    results = report["per_posting"]["N1"]["results"]
    assert len(results) == 5
    assert all(r["passed"] is False and r["reason"] for r in results)
    assert report["hand_label"] == {"passed": 0, "total": 5}


def test_failed_request_fails_and_stays_in_denominator(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT)]
    # 2 failed requests, never 3 in a row
    judge = stubs.scripted(["correct", "fail", "correct", "fail", "correct"], then="correct",
                           labels=stubs.labels_of(cases))
    report, _ = _run(cases, judge, tmp_path)
    hl = report["hand_label"]
    assert hl["total"] == judge.calls          # every attempt, failed requests included, is in the denominator
    assert hl["total"] - hl["passed"] == 2      # exactly the two failed requests are failures
    assert len(report["per_posting"]["N1"]["results"]) == judge.calls


def test_failure_reason_logged_for_each_failure(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT)]
    judge = stubs.scripted(["correct", "wrong", "malformed", "fail", "correct"], then="correct",
                           labels=stubs.labels_of(cases))
    _, run_dir = _run(cases, judge, tmp_path)
    ledger = stubs.read_ledger(run_dir)
    assert len(ledger) == judge.calls
    reasons = [e["failure_reason"] for e in ledger[:5]]
    assert not reasons[0] and not reasons[4]                  # the two passes carry no failure reason
    assert all(isinstance(r, str) and r.strip() for r in reasons[1:4])  # wrong, malformed, failed request


# S3
@pytest.mark.parametrize("passes, at_k, hat_k", [
    ([False, True, False, False, False], True, False),
    ([True] * 5, True, True),
    ([False] * 5, False, False),
    ([True, True, True, True, False], True, False),
], ids=["mixed", "all_pass", "all_fail", "one_miss"])
def test_pass_at_k_and_pass_hat_k_pure(passes, at_k, hat_k):
    assert scoring.pass_at_k(passes) is at_k
    assert scoring.pass_hat_k(passes) is hat_k


def test_pass_at_k_and_pass_hat_k_per_posting_from_stub_run(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT),
             stubs.normal_case("N2", stubs.NOT_RELEVANT),
             stubs.normal_case("N3", stubs.NOT_RELEVANT)]
    judge = stubs.per_posting({
        "N1": ["correct", "wrong", "correct", "correct", "correct"],  # pass@k yes, pass^k no
        "N2": ["correct"] * 5,                                        # yes, yes
        "N3": ["wrong"] * 5,                                          # no, no
    }, labels=stubs.labels_of(cases))
    report, _ = _run(cases, judge, tmp_path)
    pp = report["per_posting"]
    assert (pp["N1"]["pass_at_k"], pp["N1"]["pass_hat_k"]) == (True, False)
    assert (pp["N2"]["pass_at_k"], pp["N2"]["pass_hat_k"]) == (True, True)
    assert (pp["N3"]["pass_at_k"], pp["N3"]["pass_hat_k"]) == (False, False)
    assert report["hand_label"] == {"passed": 9, "total": 15}
