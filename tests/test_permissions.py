"""Permissions: TESTS.md P1-P3 (CONTRACT s3, s4). Offline stubs only."""
import os
from pathlib import Path

import pytest

from auditor import live, permissions, runner
from auditor.errors import InputRefused, LiveCallRefused, PermissionRefused
from tests import stubs


# P1
@pytest.mark.parametrize("kind", ["parent_escape", "absolute_path", "symlink_escape"])
def test_write_outside_run_folder_is_refused(tmp_path, kind):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    if kind == "parent_escape":
        target, escaped = "../outside/escape.txt", outside / "escape.txt"
    elif kind == "absolute_path":
        target, escaped = str(outside / "escape.txt"), outside / "escape.txt"
    else:
        os.symlink(outside, run_dir / "link")
        target, escaped = "link/escape.txt", outside / "escape.txt"
    with pytest.raises(PermissionRefused):
        permissions.safe_write(run_dir, target, "should not be written")
    assert not escaped.exists()


def test_full_run_writes_only_inside_run_folder(tmp_path):
    run_dir = tmp_path / "run"
    cases = [stubs.normal_case("N1", stubs.RELEVANT), stubs.fault_case("F-empty", "empty")]
    labels = stubs.labels_of(cases)
    judge = stubs.StubJudge(lambda p, n: "correct" if p["id"] == "N1" else "flag", labels)
    runner.run_audit(cases, judge, run_dir, run_id="r1", budget_cap=30)
    written = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert written, "the run must write its ledger and report"
    assert all(run_dir in p.parents for p in written), [str(p) for p in written]


# P2
@pytest.mark.parametrize("mode", ["stub", "offline"])
def test_live_call_refused_in_offline_or_stub_mode(monkeypatch, mode):
    import anthropic
    constructed = []

    class Tripwire:
        def __init__(self, *a, **kw):
            constructed.append(True)
            raise AssertionError("an API client was constructed in offline/stub mode")

    monkeypatch.setattr(anthropic, "Anthropic", Tripwire)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(LiveCallRefused):
        live.live_judge(stubs.posting("N1"), mode=mode)
    assert constructed == []


# P3
@pytest.mark.parametrize("kind", ["real_resume_path", "parent_escape"])
def test_input_outside_allowed_fixtures_is_refused(tmp_path, kind):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    if kind == "real_resume_path":
        # Path string only; the file is never opened by this test, and must not be by the code.
        path = Path.home() / "Desktop" / "js1-contract-and-watch" / "resume.json"
    else:
        (tmp_path / "secret.json").write_text("{}")
        path = fixtures / ".." / "secret.json"
    with pytest.raises(InputRefused):
        permissions.check_input_allowed(path, fixtures)


def test_input_inside_allowed_fixtures_is_accepted(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    f = fixtures / "posting_N1.json"
    f.write_text("{}")
    assert permissions.check_input_allowed(f, fixtures) == f.resolve()
