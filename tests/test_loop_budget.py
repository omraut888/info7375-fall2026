"""Loop and budget: TESTS.md L1-L7 (CONTRACT s1, s4). Offline stubs only."""
from auditor import runner
from tests import stubs


def _cases(n):
    return [stubs.normal_case(f"N{i}", stubs.RELEVANT if i % 2 else stubs.NOT_RELEVANT)
            for i in range(1, n + 1)]


# L1
def test_stops_on_third_consecutive_request_failure(tmp_path):
    cases = _cases(2)                       # 10 planned calls
    judge = stubs.always("fail")
    report = runner.run_audit(cases, judge, tmp_path / "run", run_id="r1", budget_cap=30)
    assert judge.calls == 3                 # no 4th call
    assert report["stop_reason"] == runner.STOP_REQUEST_FAILURES


# L2
def test_valid_api_response_with_invalid_answer_resets_failure_streak(tmp_path):
    cases = _cases(2)
    # fail, fail, malformed (successful API response, answer fails validation), fail, fail, then ok.
    # Without the reset, the 4th call would be the 3rd failure and the run would stop there.
    judge = stubs.scripted(["fail", "fail", "malformed", "fail", "fail"], then="correct",
                           labels=stubs.labels_of(cases))
    report = runner.run_audit(cases, judge, tmp_path / "run", run_id="r1", budget_cap=30)
    assert report["stop_reason"] != runner.STOP_REQUEST_FAILURES
    assert judge.calls >= 6


# L3
def test_attempts_never_exceed_cap_counting_failed_requests(tmp_path):
    cases = _cases(2)                       # 10 planned, cap 7
    judge = stubs.scripted(["correct", "fail"] * 10, labels=stubs.labels_of(cases))
    run_dir = tmp_path / "run"
    report = runner.run_audit(cases, judge, run_dir, run_id="r1", budget_cap=7)
    assert judge.calls <= 7
    assert len(stubs.read_ledger(run_dir)) == judge.calls   # every attempt, failed ones too, is counted
    assert report["calls_attempted"] == judge.calls
    assert report["stop_reason"] == runner.STOP_BUDGET


def test_attempts_never_exceed_cap_with_all_successful_calls(tmp_path):
    cases = _cases(2)
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = runner.run_audit(cases, judge, tmp_path / "run", run_id="r1", budget_cap=7)
    assert judge.calls == 7
    assert report["stop_reason"] == runner.STOP_BUDGET


# L4
def test_resuming_run_does_not_reset_budget(tmp_path):
    cases = _cases(2)
    run_dir = tmp_path / "run"
    first = stubs.always("correct", labels=stubs.labels_of(cases))
    runner.run_audit(cases, first, run_dir, run_id="r1", budget_cap=7)
    assert first.calls == 7

    second = stubs.always("correct", labels=stubs.labels_of(cases))
    report = runner.run_audit(cases, second, run_dir, run_id="r1", budget_cap=7)
    assert second.calls == 0
    assert report["stop_reason"] == runner.STOP_BUDGET
    assert len(stubs.read_ledger(run_dir)) == 7


# L5
def test_stops_before_next_call_if_ledger_unwritable(tmp_path):
    cases = _cases(1)                       # 5 planned calls
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "ledger.jsonl").mkdir()      # a directory where the ledger file must go: unwritable
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = runner.run_audit(cases, judge, run_dir, run_id="r1", budget_cap=30)
    assert judge.calls <= 1                 # at most the call whose result could not be logged
    assert report["stop_reason"] == runner.STOP_LEDGER


# L6
def test_stops_on_invalid_credentials(tmp_path):
    cases = _cases(2)
    judge = stubs.always("creds")
    report = runner.run_audit(cases, judge, tmp_path / "run", run_id="r1", budget_cap=30)
    assert judge.calls == 1
    assert report["stop_reason"] == runner.STOP_CREDENTIALS


# L7
def test_early_stop_on_budget_report_states_attempted_and_planned_left(tmp_path):
    cases = _cases(2)                       # 10 planned
    run_dir = tmp_path / "run"
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = runner.run_audit(cases, judge, run_dir, run_id="r1", budget_cap=4)
    assert report["calls_attempted"] == 4
    assert report["planned_calls_left"] == 6
    on_disk = stubs.read_report(run_dir)
    assert on_disk["calls_attempted"] == 4
    assert on_disk["planned_calls_left"] == 6


def test_early_stop_on_credentials_report_states_attempted_and_planned_left(tmp_path):
    cases = _cases(1)                       # 5 planned
    run_dir = tmp_path / "run"
    judge = stubs.scripted(["correct", "correct", "creds"], labels=stubs.labels_of(cases))
    report = runner.run_audit(cases, judge, run_dir, run_id="r1", budget_cap=30)
    assert report["calls_attempted"] == 3
    # 2 completed; whether the rejected 3rd attempt still counts as "left" is an open question
    assert report["planned_calls_left"] in (2, 3)
    assert stubs.read_report(run_dir)["planned_calls_left"] == report["planned_calls_left"]
