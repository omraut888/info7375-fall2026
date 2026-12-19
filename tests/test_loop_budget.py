"""Loop and budget: TESTS.md L1-L13 (CONTRACT s1, s4; DECISIONS D2, D5, D6, D13, D14, D16, D23, D24). Offline stubs only."""
import json

import pytest

from auditor import runner
from tests import stubs


# L1 (s1; D2)
def test_stops_on_third_consecutive_request_failure(tmp_path):
    cases = stubs.normal_cases(2)           # 10 planned calls
    judge = stubs.always("fail")
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30)
    assert judge.calls == 3                 # no 4th call
    assert report["stop_reason"] == runner.STOP_REQUEST_FAILURES
    assert report["calls_attempted"] == 3
    assert report["planned_calls_left"] == 7   # D2: every attempt is exactly one planned slot


# L2 (s1; D2)
def test_valid_api_response_with_invalid_answer_resets_failure_streak(tmp_path):
    cases = stubs.normal_cases(2)           # 10 planned calls
    # fail, fail, malformed (successful API response, answer fails validation), fail, fail, then ok.
    # Without the reset, the 4th call would be the 3rd failure and the run would stop there.
    judge = stubs.scripted(["fail", "fail", "malformed", "fail", "fail"], then="correct",
                           labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30)
    assert judge.calls == 10                # D2: no retries, so exactly the 10 planned calls
    assert report["stop_reason"] == runner.STOP_DONE


# L3 (s4)
def test_attempts_never_exceed_cap_counting_failed_requests(tmp_path):
    cases = stubs.normal_cases(2)           # 10 planned, cap 7
    judge = stubs.scripted(["correct", "fail"] * 10, labels=stubs.labels_of(cases))
    run_dir = tmp_path / "run"
    report = stubs.run(cases, judge, run_dir, budget_cap=7)
    assert judge.calls == 7
    assert len(stubs.attempts(run_dir)) == 7   # every attempt, failed ones too, is counted
    assert report["calls_attempted"] == 7
    assert report["stop_reason"] == runner.STOP_BUDGET


def test_attempts_never_exceed_cap_with_all_successful_calls(tmp_path):
    cases = stubs.normal_cases(2)
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=7)
    assert judge.calls == 7
    assert report["stop_reason"] == runner.STOP_BUDGET


# L4 (s4)
def test_resuming_run_does_not_reset_budget(tmp_path):
    cases = stubs.normal_cases(2)
    run_dir = tmp_path / "run"
    first = stubs.always("correct", labels=stubs.labels_of(cases))
    stubs.run(cases, first, run_dir, budget_cap=7)
    assert first.calls == 7

    second = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, second, run_dir, budget_cap=7)
    assert second.calls == 0
    assert report["stop_reason"] == runner.STOP_BUDGET
    assert len(stubs.attempts(run_dir)) == 7


# L5 (s4; D5)
def test_zero_calls_if_ledger_attempt_entry_unwritable(tmp_path):
    cases = stubs.normal_cases(1)           # 5 planned calls
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "ledger.jsonl").mkdir()      # a directory where the ledger file must go: unwritable
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, run_dir, budget_cap=30)
    assert judge.calls == 0                 # D5: the attempt entry comes first, so no call is made
    assert report["stop_reason"] == runner.STOP_LEDGER
    assert report["calls_attempted"] == 0


# L6 (s4)
def test_stops_on_invalid_credentials(tmp_path):
    cases = stubs.normal_cases(2)
    judge = stubs.always("creds")
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30)
    assert judge.calls == 1
    assert report["stop_reason"] == runner.STOP_CREDENTIALS


# L7 (s4; D2)
def test_early_stop_on_budget_report_states_attempted_and_planned_left(tmp_path):
    cases = stubs.normal_cases(2)           # 10 planned
    run_dir = tmp_path / "run"
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, run_dir, budget_cap=4)
    assert report["calls_attempted"] == 4
    assert report["planned_calls_left"] == 6
    on_disk = stubs.read_report(run_dir)
    assert on_disk["calls_attempted"] == 4
    assert on_disk["planned_calls_left"] == 6


def test_early_stop_on_credentials_report_states_attempted_and_planned_left(tmp_path):
    cases = stubs.normal_cases(1)           # 5 planned
    run_dir = tmp_path / "run"
    judge = stubs.scripted(["correct", "correct", "creds"], labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, run_dir, budget_cap=30)
    assert report["calls_attempted"] == 3
    assert report["planned_calls_left"] == 2   # D2: the rejected 3rd attempt used its slot
    assert stubs.read_report(run_dir)["planned_calls_left"] == 2


# L8 (s4; D6)
def test_cancel_stops_cleanly_and_report_states_attempted_and_left(tmp_path):
    cases = stubs.normal_cases(1)           # 5 planned
    run_dir = tmp_path / "run"
    judge = stubs.scripted(["correct", "correct", "interrupt"], labels=stubs.labels_of(cases))
    try:
        report = stubs.run(cases, judge, run_dir, budget_cap=30)
    except KeyboardInterrupt:
        pytest.fail("KeyboardInterrupt escaped run_audit: the cancel did not stop cleanly")
    assert judge.calls == 3
    assert report["stop_reason"] == runner.STOP_CANCELLED
    assert report["calls_attempted"] == 3
    assert report["planned_calls_left"] == 2
    assert stubs.read_report(run_dir)["stop_reason"] == runner.STOP_CANCELLED


# L9 (s4; D6)
def test_finishing_planned_calls_stops_with_own_reason(tmp_path):
    cases = stubs.normal_cases(2)           # 10 planned, cap 30
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30)
    assert judge.calls == 10
    assert report["stop_reason"] == runner.STOP_DONE
    assert report["planned_calls_left"] == 0


# L10 (s4; D13, D14, D24)
def test_project_wide_total_from_ledgers_refuses_calls_past_140_across_runs(tmp_path):
    cases = stubs.normal_cases(6)           # 30 planned per run
    run_dirs = [tmp_path / f"run{i}" for i in range(6)]
    calls = []
    for i, run_dir in enumerate(run_dirs):
        judge = stubs.always("correct", labels=stubs.labels_of(cases))
        report = stubs.run(cases, judge, run_dir, run_id=f"r{i}", budget_cap=30)
        calls.append(judge.calls)
    assert calls == [30, 30, 30, 30, 20, 0]  # 140 in total, then nothing
    assert report["stop_reason"] == runner.STOP_PROJECT_BUDGET
    assert runner.project_attempts(tmp_path, "stub") == 140
    # D14: no counter file; everything written lives inside some run folder
    stray = [str(p) for p in tmp_path.rglob("*") if p.is_file()
             and not any(d in p.parents for d in run_dirs)]
    assert stray == []


# L11 (s4; D13)
def test_default_dev_budget_is_30(tmp_path):
    cases = stubs.normal_cases(7)           # 35 planned
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run")       # no budget_cap given
    assert judge.calls == 30
    assert report["stop_reason"] == runner.STOP_BUDGET


def test_default_heldout_budget_is_110(tmp_path):
    cases = stubs.normal_cases(23)          # 115 planned
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", **stubs.heldout_inputs(tmp_path))
    assert judge.calls == 110
    assert report["stop_reason"] == runner.STOP_BUDGET


# L12 (s4; D5)
def test_attempt_entry_written_before_call_and_result_after(tmp_path):
    cases = stubs.normal_cases(1)
    run_dir = tmp_path / "run"
    labels = stubs.labels_of(cases)
    seen_at_call = []

    def judge(posting):
        # what the ledger holds at the moment the judge is called
        lines = (run_dir / "ledger.jsonl").read_text().splitlines()
        entries = [json.loads(x) for x in lines if x.strip()]
        seen_at_call.append([e["entry"] for e in entries])
        return stubs.reply_verdict(labels[posting["id"]])

    stubs.run(cases, judge, run_dir, budget_cap=30)
    assert len(seen_at_call) == 5
    for i, kinds in enumerate(seen_at_call):
        # before call i+1: i complete attempt/result pairs, then this call's attempt, no result yet
        assert kinds == [runner.ENTRY_ATTEMPT, runner.ENTRY_RESULT] * i + [runner.ENTRY_ATTEMPT]
    assert len(stubs.attempts(run_dir)) == 5 and len(stubs.results(run_dir)) == 5


def test_attempt_without_result_counts_against_budget(tmp_path):
    cases = stubs.normal_cases(2)           # 10 planned
    run_dir = tmp_path / "run"
    first = stubs.scripted(["correct", "correct", "crash"], labels=stubs.labels_of(cases))
    with pytest.raises(stubs.SimulatedCrash):
        stubs.run(cases, first, run_dir, budget_cap=7)
    assert first.calls == 3
    assert len(stubs.attempts(run_dir)) == 3 and len(stubs.results(run_dir)) == 2

    second = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, second, run_dir, budget_cap=7)
    assert second.calls == 4                # 7 - 3: the crashed attempt still counted
    assert report["stop_reason"] == runner.STOP_BUDGET


# L13 (s4; D23)
def _write_ledger(run_dir, mode, n):
    run_dir.mkdir(parents=True)
    lines = []
    for i in range(n):
        lines.append(json.dumps({"entry": runner.ENTRY_ATTEMPT, "mode": mode, "case_id": f"X{i}"}))
        lines.append(json.dumps({"entry": runner.ENTRY_RESULT, "mode": mode, "case_id": f"X{i}",
                                 "status": "ok", "failure_reason": None}))
    (run_dir / "ledger.jsonl").write_text("\n".join(lines) + "\n")


def test_project_attempts_counts_only_same_mode_attempt_entries(tmp_path):
    _write_ledger(tmp_path / "a", "live", 7)
    _write_ledger(tmp_path / "b", "stub", 5)
    _write_ledger(tmp_path / "c", "live", 3)
    assert runner.project_attempts(tmp_path, "live") == 10   # attempt entries only, results ignored
    assert runner.project_attempts(tmp_path, "stub") == 5


def test_live_attempts_do_not_block_stub_run(tmp_path):
    _write_ledger(tmp_path / "old-live", "live", 140)        # live budget fully spent
    cases = stubs.normal_cases(1)
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30, mode="stub")
    assert judge.calls == 5
    assert report["stop_reason"] == runner.STOP_DONE
