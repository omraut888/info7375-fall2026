"""Scoring: TESTS.md S1-S6 (CONTRACT s1, s2; DECISIONS D2, D7, D8, D15, D21). Offline stubs only."""
import hashlib

import pytest

from auditor import scoring
from auditor.errors import JudgeVersionMismatch
from tests import stubs


def _run(cases, judge, tmp_path, **kw):
    run_dir = tmp_path / "run"
    return stubs.run(cases, judge, run_dir, budget_cap=30, **kw), run_dir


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
    judge = stubs.scripted(["correct", "fail", "correct", "fail", "correct"],
                           labels=stubs.labels_of(cases))
    report, _ = _run(cases, judge, tmp_path)
    assert judge.calls == 5                     # D2: no retries; each failed request is its slot's result
    assert report["hand_label"] == {"passed": 3, "total": 5}
    passed = [r["passed"] for r in report["per_posting"]["N1"]["results"]]
    assert passed == [True, False, True, False, True]


def test_failure_reason_logged_for_each_failure(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT)]
    judge = stubs.scripted(["correct", "wrong", "malformed", "fail", "correct"],
                           labels=stubs.labels_of(cases))
    _, run_dir = _run(cases, judge, tmp_path)
    res = stubs.results(run_dir)
    assert len(res) == 5
    reasons = [e["failure_reason"] for e in res]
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


# S4 (s1 "records how often the verdict changes"; D7, D15)
R, N = stubs.RELEVANT, stubs.NOT_RELEVANT


# None stands for a call with no valid verdict (malformed reply or failed request).
@pytest.mark.parametrize("verdicts, flips", [
    ([R, R, R, R, R], 0),
    ([R, N, R, R, R], 1),
    ([N, R, N, R, N], 2),
    ([R, None, N, None, R], 1),      # D15: no-verdict calls are not counted as flips
    ([R, N, R, N, None], 2),         # D15: a 2-2 tie gives 2 whichever verdict is taken as the mode
    ([None, None, None, None, None], 0),
], ids=["stable", "one_flip", "two_flips", "ignores_no_verdict", "tie", "all_no_verdict"])
def test_flip_count_pure(verdicts, flips):
    assert scoring.flip_count(verdicts) == flips


def test_flip_count_per_posting_from_stub_run(tmp_path):
    cases = [stubs.normal_case("N1", R), stubs.normal_case("N2", N), stubs.normal_case("N3", R)]
    judge = stubs.per_posting({
        "N1": ["correct", "wrong", "correct", "correct", "correct"],  # 1 differs from the mode
        "N2": ["wrong", "correct", "wrong", "correct", "wrong"],      # mode is the wrong verdict; 2 differ
        "N3": ["correct", "malformed", "wrong", "fail", "correct"],   # D15: valid R, N, R -> 1
    }, labels=stubs.labels_of(cases))
    report, _ = _run(cases, judge, tmp_path)
    assert report["per_posting"]["N1"]["flips"] == 1
    assert report["per_posting"]["N2"]["flips"] == 2
    assert report["per_posting"]["N3"]["flips"] == 1


# S5 (s2 "Judge version"; D8, D21)
def test_every_result_entry_records_judge_prompt_sha256(tmp_path):
    cases = [stubs.normal_case("N1", R)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    _, run_dir = _run(cases, judge, tmp_path)
    expected = hashlib.sha256(stubs.STUB_PROMPT.encode("utf-8")).hexdigest()
    res = stubs.results(run_dir)
    assert len(res) == 5
    assert all(e["judge_prompt_sha256"] == expected for e in res)


def test_resume_with_different_judge_prompt_is_refused(tmp_path):
    cases = stubs.normal_cases(2)
    run_dir = tmp_path / "run"
    first = stubs.always("correct", labels=stubs.labels_of(cases))
    stubs.run(cases, first, run_dir, budget_cap=4, prompt_text="PROMPT v1")
    second = stubs.always("correct", labels=stubs.labels_of(cases))
    with pytest.raises(JudgeVersionMismatch):
        stubs.run(cases, second, run_dir, budget_cap=30, prompt_text="PROMPT v2")
    assert second.calls == 0
    assert len(stubs.results(run_dir)) == 4     # nothing appended under the second version


# S6 (s1; D15)
def test_no_verdict_calls_reported_separately_per_posting(tmp_path):
    cases = [stubs.normal_case("N1", R), stubs.normal_case("N2", N)]
    judge = stubs.per_posting({
        "N1": ["correct", "malformed", "wrong", "fail", "correct"],   # 2 no-verdict calls
        "N2": ["correct"] * 5,                                        # 0
    }, labels=stubs.labels_of(cases))
    report, _ = _run(cases, judge, tmp_path)
    assert report["per_posting"]["N1"]["no_verdict"] == 2
    assert report["per_posting"]["N2"]["no_verdict"] == 0
