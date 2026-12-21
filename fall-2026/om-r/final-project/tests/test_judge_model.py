"""Second judge model (CONTRACT-AMENDMENT-1; DECISIONS D38). Offline stubs only, zero live calls.

M1  run accepts --judge-model (default claude-opus-5-5) and --plan-only.
M2  the model is recorded in plan.json and on every attempt/result entry.
M3  the model is passed to the live request (fake client; no network).
M4  only allowlisted models are accepted; anything else is refused before any client is built.
M5  existing ledgers without a model field count as claude-opus-5-5 (139 live, 58 stub).
M6  budgets per judge model: opus 140, sonnet 115 from 0; neither counts toward the other.
M7  a sonnet held-out run still needs the committed, unchanged freeze and the same prompt.
M8  run ids name a non-default model: heldout-live-sonnet-<UTC>; default ids unchanged.
M9  replay of a sonnet run reproduces its numbers with zero live calls.
M10 P4 still holds: network imports only in auditor/live.py.
M11 --plan-only prints planned calls and "budget: N of CAP used" and makes no call and no file.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from auditor import heldout, judge_prompt, live, replay, runner
from auditor.errors import AuditorError, FreezeMismatch, FreezeNotCommitted, LiveCallRefused
from tests import stubs
from tests.test_permissions import network_imports

REPO = Path(__file__).resolve().parents[1]
OPUS, SONNET = "claude-opus-5-5", "claude-sonnet-5-5"
FROZEN_PROMPT_SHA = "c35f48271d67f350c5e418b3a796a943468c24555377068708ac1a2ef3411ec2"


def cli(*args, cwd=REPO):
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    return subprocess.run([sys.executable, "-m", "auditor", *args], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=120)


def _write_ledger(run_dir, mode, n, model=None):
    """n attempt+result pairs; model None writes no judge_model field (a legacy ledger)."""
    run_dir.mkdir(parents=True)
    lines = []
    for i in range(n):
        extra = {} if model is None else {"judge_model": model}
        lines.append(json.dumps({"entry": runner.ENTRY_ATTEMPT, "mode": mode, "case_id": f"X{i}", **extra}))
        lines.append(json.dumps({"entry": runner.ENTRY_RESULT, "mode": mode, "case_id": f"X{i}",
                                 "status": "ok", "failure_reason": None, **extra}))
    (run_dir / "ledger.jsonl").write_text("\n".join(lines) + "\n")


def _no_network(monkeypatch):
    import anthropic
    calls = []
    monkeypatch.setattr(anthropic, "Anthropic", lambda *a, **kw: calls.append("client") or pytest.fail("client built"))
    monkeypatch.setattr(socket.socket, "connect", lambda *a, **kw: calls.append("socket") or pytest.fail("socket"))
    monkeypatch.setattr(live, "_client", None)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return calls


# M1
def test_run_help_lists_judge_model_with_opus_default_and_plan_only():
    res = cli("run", "--help")
    assert res.returncode == 0, res.stderr
    out = " ".join(res.stdout.split())
    assert "--judge-model" in out and "--plan-only" in out
    assert OPUS in out and SONNET in out
    assert "default: claude-opus-5-5" in out


# M2
@pytest.mark.parametrize("model", [None, OPUS, SONNET], ids=["default", "opus", "sonnet"])
def test_model_recorded_in_plan_and_every_attempt_and_result(tmp_path, model):
    cases = [stubs.normal_case("N1", stubs.RELEVANT), stubs.fault_case("F-empty", "empty")]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    kw = {} if model is None else {"judge_model": model}
    run_dir = tmp_path / "runs" / "r1"
    report = stubs.run(cases, judge, run_dir, budget_cap=30, **kw)
    expected = model or OPUS
    plan = json.loads((run_dir / "plan.json").read_text())
    assert plan["judge_model"] == expected
    entries = [e for e in stubs.read_ledger(run_dir) if e["entry"] in (runner.ENTRY_ATTEMPT, runner.ENTRY_RESULT)]
    assert len(entries) == 12
    assert {e["judge_model"] for e in entries} == {expected}
    assert report["judge_model"] == expected


def test_resume_refuses_a_different_judge_model(tmp_path):
    cases = stubs.normal_cases(2)
    run_dir = tmp_path / "runs" / "r1"
    stubs.run(cases, stubs.always("correct", labels=stubs.labels_of(cases)), run_dir, budget_cap=3)
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    with pytest.raises(AuditorError):
        stubs.run(cases, judge, run_dir, budget_cap=30, judge_model=SONNET)
    assert judge.calls == 0


def test_resume_of_a_legacy_plan_without_model_field_still_works(tmp_path):
    """A run folder written before D38 (no judge_model in plan or ledger) resumes as opus."""
    cases = stubs.normal_cases(2)
    run_dir = tmp_path / "runs" / "r1"
    stubs.run(cases, stubs.always("correct", labels=stubs.labels_of(cases)), run_dir, budget_cap=3)
    plan = json.loads((run_dir / "plan.json").read_text())
    plan.pop("judge_model", None)
    (run_dir / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    lines = [json.loads(l) for l in (run_dir / "ledger.jsonl").read_text().splitlines()]
    for e in lines:
        e.pop("judge_model", None)
    (run_dir / "ledger.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, run_dir, budget_cap=30)
    assert judge.calls == 7 and report["calls_attempted"] == 10


# M3
class _FakeResp:
    def __init__(self, model):
        self.id, self.model, self.stop_reason, self.usage = "msg_fake", model, "end_turn", None
        self.content = [type("B", (), {"type": "text", "text": stubs.reply_verdict(stubs.RELEVANT)})()]


@pytest.mark.parametrize("model", [OPUS, SONNET])
def test_model_is_passed_to_the_live_request(monkeypatch, model):
    _no_network(monkeypatch)
    sent = []

    class FakeClient:
        class messages:
            @staticmethod
            def create(**kw):
                sent.append(kw)
                return _FakeResp(kw["model"])

    monkeypatch.setattr(live, "_get_client", lambda: FakeClient)
    assert live.build_request(stubs.posting("N1"), model=model)["model"] == model
    assert live.build_request(stubs.posting("N1"))["model"] == OPUS          # default unchanged
    reply = live.live_judge(stubs.posting("N1"), mode="live", model=model)
    assert sent[-1]["model"] == model and reply.meta["served_model"] == model


def test_served_model_must_match_the_requested_model(monkeypatch):
    from auditor.errors import MalformedReply
    _no_network(monkeypatch)

    class FakeClient:
        class messages:
            @staticmethod
            def create(**kw):
                return _FakeResp(OPUS)          # asked for sonnet, served by opus

    monkeypatch.setattr(live, "_get_client", lambda: FakeClient)
    with pytest.raises(MalformedReply):
        live.live_judge(stubs.posting("N1"), mode="live", model=SONNET)


# M4
@pytest.mark.parametrize("bad", ["claude-haiku-5-5", "claude-opus-5-5-fallback", "", "CLAUDE-SONNET-5-5"])
def test_unlisted_model_refused_before_any_client(monkeypatch, tmp_path, bad):
    calls = _no_network(monkeypatch)
    with pytest.raises(LiveCallRefused):
        live.live_judge(stubs.posting("N1"), mode="live", model=bad)
    with pytest.raises(LiveCallRefused):
        live.build_request(stubs.posting("N1"), model=bad)
    judge = stubs.always("correct", labels={"N1": stubs.RELEVANT})
    with pytest.raises(AuditorError):
        stubs.run([stubs.normal_case("N1", stubs.RELEVANT)], judge, tmp_path / "runs" / "r1",
                  budget_cap=30, judge_model=bad)
    assert judge.calls == 0 and calls == []
    assert not (tmp_path / "runs").exists()


def test_cli_refuses_unlisted_model_before_anything(tmp_path):
    runs = tmp_path / "runs"
    res = cli("run", "--phase", "dev", "--mode", "stub", "--judge-model", "claude-haiku-5-5",
              "--runs-dir", str(runs))
    assert res.returncode != 0 and "invalid choice" in res.stderr
    assert not runs.exists()


# M5
def test_committed_ledgers_without_model_field_count_as_opus():
    runs = REPO / "runs"
    assert runner.project_attempts(runs, "live") == 139                  # unchanged signature and number
    assert runner.project_attempts(runs, "live", OPUS) == 139
    # the committed sonnet run (heldout-live-sonnet-20261221T012910Z, b72d00a) spent 108 of its own 115
    assert runner.project_attempts(runs, "live", SONNET) == 108
    assert runner.project_attempts(runs, "stub", OPUS) == 58
    assert runner.project_attempts(runs, "stub", SONNET) == 0


def test_legacy_entry_without_model_is_opus(tmp_path):
    _write_ledger(tmp_path / "old", "live", 4)                           # no judge_model field
    _write_ledger(tmp_path / "new", "live", 3, model=SONNET)
    assert runner.project_attempts(tmp_path, "live") == 4
    assert runner.project_attempts(tmp_path, "live", OPUS) == 4
    assert runner.project_attempts(tmp_path, "live", SONNET) == 3


def test_corrupt_line_still_counts_for_every_model(tmp_path):        # D33 unchanged
    d = tmp_path / "bad"
    d.mkdir()
    (d / "ledger.jsonl").write_text("{not json\n")
    assert runner.project_attempts(tmp_path, "live", OPUS) == 1
    assert runner.project_attempts(tmp_path, "live", SONNET) == 1


# M6
def test_project_caps_per_model():
    assert runner.project_cap(OPUS) == runner.PROJECT_BUDGET == 140
    assert runner.project_cap(SONNET) == 115


@pytest.mark.parametrize("mode", ["live", "stub"])
def test_sonnet_run_refuses_calls_past_115(tmp_path, mode):
    _write_ledger(tmp_path / "earlier-sonnet", mode, 112, model=SONNET)
    cases = stubs.normal_cases(2)                                         # 10 planned
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30, mode=mode, judge_model=SONNET)
    assert judge.calls == 3
    assert report["stop_reason"] == runner.STOP_PROJECT_BUDGET
    assert report["budget"]["project_cap"] == 115
    assert report["budget"]["project_attempts"] == 115
    assert runner.project_attempts(tmp_path, mode, SONNET) == 115


@pytest.mark.parametrize("mode", ["live", "stub"])
def test_opus_attempts_never_count_toward_sonnet(tmp_path, mode):
    _write_ledger(tmp_path / "old-opus", mode, 140)                       # opus fully spent (legacy entries)
    cases = stubs.normal_cases(2)
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30, mode=mode, judge_model=SONNET)
    assert judge.calls == 10 and report["stop_reason"] == runner.STOP_DONE
    assert report["budget"]["project_attempts"] == 10


@pytest.mark.parametrize("mode", ["live", "stub"])
def test_sonnet_attempts_never_count_toward_opus(tmp_path, mode):
    _write_ledger(tmp_path / "old-sonnet", mode, 115, model=SONNET)
    _write_ledger(tmp_path / "old-opus", mode, 135, model=OPUS)
    cases = stubs.normal_cases(2)
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30, mode=mode)
    assert judge.calls == 5 and report["stop_reason"] == runner.STOP_PROJECT_BUDGET
    assert report["budget"]["project_cap"] == 140


def test_stub_and_live_stay_separate_per_model(tmp_path):             # D23 unchanged
    _write_ledger(tmp_path / "live-sonnet", "live", 115, model=SONNET)
    cases = stubs.normal_cases(1)
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30, mode="stub", judge_model=SONNET)
    assert judge.calls == 5 and report["stop_reason"] == runner.STOP_DONE


# M7
def test_sonnet_heldout_run_requires_committed_freeze(tmp_path):
    inputs = stubs.heldout_inputs(tmp_path, commit=False)
    cases = [stubs.normal_case("H1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    with pytest.raises(FreezeNotCommitted):
        stubs.run(cases, judge, tmp_path / "run", run_id="h1", judge_model=SONNET, **inputs)
    assert judge.calls == 0


def test_sonnet_heldout_run_refuses_a_changed_prompt(tmp_path):
    inputs = stubs.heldout_inputs(tmp_path, prompt_text="FROZEN PROMPT v1")
    inputs["prompt_text"] = "FROZEN PROMPT v1 (tweaked for sonnet)"
    cases = [stubs.normal_case("H1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    with pytest.raises(FreezeMismatch):
        stubs.run(cases, judge, tmp_path / "run", run_id="h1", judge_model=SONNET, **inputs)
    assert judge.calls == 0


def test_sonnet_heldout_run_proceeds_with_the_frozen_prompt(tmp_path):
    inputs = stubs.heldout_inputs(tmp_path)
    cases = [stubs.normal_case("H1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", run_id="h1", judge_model=SONNET, **inputs)
    assert judge.calls == 5 and report["judge_model"] == SONNET
    shas = {e["judge_prompt_sha256"] for e in stubs.results(tmp_path / "run")}
    assert len(shas) == 1


def test_real_freeze_and_prompt_are_the_ones_the_opus_runs_used():
    freeze = json.loads((REPO / "fixtures" / "freeze.json").read_text())
    assert freeze["judge_prompt_sha256"] == FROZEN_PROMPT_SHA == judge_prompt.PROMPT_SHA256
    heldout.check_freeze(REPO / heldout.FREEZE_PATH, judge_prompt.SYSTEM_PROMPT,
                         REPO / heldout.SCORING_PATH, REPO / heldout.SPLIT_PATH)


# M8
def test_sonnet_stub_run_id_names_the_model(tmp_path):
    runs = tmp_path / "runs"
    res = cli("run", "--phase", "dev", "--mode", "stub", "--judge-model", SONNET, "--runs-dir", str(runs))
    assert res.returncode == 0, res.stderr
    (d,) = [p for p in runs.iterdir() if p.is_dir()]
    assert re.fullmatch(r"dev-stub-sonnet-\d{8}T\d{6}Z", d.name), d.name
    assert json.loads((d / "plan.json").read_text())["judge_model"] == SONNET


def test_default_run_id_is_unchanged(tmp_path):
    runs = tmp_path / "runs"
    res = cli("run", "--phase", "dev", "--mode", "stub", "--runs-dir", str(runs))
    assert res.returncode == 0, res.stderr
    (d,) = [p for p in runs.iterdir() if p.is_dir()]
    assert re.fullmatch(r"dev-stub-\d{8}T\d{6}Z", d.name), d.name


# M9
def test_replay_of_a_sonnet_run_reproduces_numbers_with_zero_live_calls(tmp_path, monkeypatch):
    cases = [stubs.normal_case("N1", stubs.RELEVANT), stubs.normal_case("N2", stubs.NOT_RELEVANT),
             stubs.fault_case("F-empty", "empty"), stubs.fault_case("F-stale", "stale")]
    judge = stubs.per_posting({"N1": ["correct", "wrong", "malformed", "fail", "correct"],
                               "N2": ["correct"] * 5, "F-empty": ["flag"]}, labels=stubs.labels_of(cases))
    run_dir = tmp_path / "runs" / "heldout-live-sonnet-x"
    original = stubs.run(cases, judge, run_dir, run_id="heldout-live-sonnet-x", budget_cap=30,
                         mode="live", judge_model=SONNET)
    calls = _no_network(monkeypatch)
    monkeypatch.setattr(live, "live_judge", lambda *a, **kw: calls.append("live") or pytest.fail("live"))
    rep = replay.replay(run_dir)
    assert calls == []
    for key in ("per_posting", "hand_label", "faults", "stale_checks", "calls_attempted",
                "planned_calls_left", "stop_reason", "budget", "judge_model"):
        assert rep[key] == original[key], key
    assert rep["judge_model"] == SONNET and rep["rescoring_disagreements"] == []


def test_replay_of_committed_opus_runs_still_matches():
    for run_id in ("dev-live-20261220T230316Z", "heldout-live-20261220T230915Z"):
        src = REPO / "runs" / run_id
        original = json.loads((src / "report.json").read_text())
        plan = json.loads((src / "plan.json").read_text())
        entries = runner.read_ledger_file(src / "ledger.jsonl")
        stop = [e for e in entries if e["entry"] == runner.ENTRY_STOP][-1]
        rebuilt = runner.build_report(plan, entries, stop)     # in memory: nothing written to runs/
        for key in ("per_posting", "hand_label", "faults", "fault_totals", "stale_checks",
                    "calls_attempted", "planned_calls_left", "stop_reason", "budget"):
            assert rebuilt[key] == original[key], (run_id, key)
        assert rebuilt["judge_model"] == OPUS


# M10
def test_network_imports_still_only_in_live_py():
    offenders = {str(f.relative_to(REPO)): network_imports(f)
                 for f in sorted((REPO / "auditor").rglob("*.py")) if f.name != "live.py"}
    assert {k: v for k, v in offenders.items() if v} == {}
    assert (REPO / "auditor" / "models.py").exists()
    assert network_imports(REPO / "auditor" / "models.py") == []


# M11
def _runs_copy(tmp_path, with_sonnet=True):
    runs = tmp_path / "runs"
    for d in (REPO / "runs").iterdir():
        if not with_sonnet and (d / "plan.json").is_file() and \
                json.loads((d / "plan.json").read_text()).get("judge_model") == SONNET:
            continue
        if (d / "ledger.jsonl").is_file():
            (runs / d.name).mkdir(parents=True)
            shutil.copy2(d / "ledger.jsonl", runs / d.name / "ledger.jsonl")
    return runs


def _snapshot(root):
    return sorted((str(p.relative_to(root)), p.stat().st_size) for p in root.rglob("*"))


@pytest.mark.parametrize("model, used, cap, with_sonnet", [(SONNET, 0, 115, False), (SONNET, 108, 115, True),
                                                         (OPUS, 139, 140, True)],
                         ids=["sonnet-fresh", "sonnet-after-run", "opus"])
def test_plan_only_prints_plan_and_budget_and_makes_no_call(tmp_path, monkeypatch, capsys, model, used, cap,
                                                            with_sonnet):
    from auditor import __main__ as cli_main
    calls = _no_network(monkeypatch)
    monkeypatch.setattr(live, "live_judge", lambda *a, **kw: calls.append("live") or pytest.fail("live"))
    runs = _runs_copy(tmp_path, with_sonnet)
    before = _snapshot(runs)
    code = cli_main.main(["run", "--phase", "heldout", "--mode", "live", "--judge-model", model,
                          "--plan-only", "--runs-dir", str(runs)])
    out = capsys.readouterr().out
    assert code == 0, out
    assert calls == []
    assert _snapshot(runs) == before                       # no run folder, no file
    assert "planned calls: 108" in out
    assert f"budget: {used} of {cap} used" in out
    assert f"judge model: {model}" in out
    assert "plan only: no call made" in out
    if model == SONNET:
        assert re.search(r"heldout-live-sonnet-\d{8}T\d{6}Z", out), out
