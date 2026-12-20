"""Command line: TESTS.md C1-C3 (brief B, E, F). Offline only: stub mode, no API key in the environment."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests import stubs

REPO = Path(__file__).resolve().parents[1]
COMMANDS = ("run", "replay", "approve", "refuse", "defer", "publish", "status")


def cli(*args, cwd=REPO):
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    return subprocess.run([sys.executable, "-m", "auditor", *args], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=120)


# C1 (brief B)
def test_help_lists_all_commands():
    res = cli("--help")
    assert res.returncode == 0, res.stderr
    for cmd in COMMANDS:
        assert cmd in res.stdout, f"--help does not list {cmd!r}"


# C2 (brief E)
@pytest.mark.parametrize("args, expect", [
    (["run", "--mode", "stub"], "--phase"),
    (["run", "--phase", "dev"], "--mode"),
    (["run", "--phase", "test", "--mode", "stub"], "invalid choice"),
], ids=["no_phase", "no_mode", "bad_phase"])
def test_run_requires_phase_and_mode(tmp_path, args, expect):
    res = cli(*args, "--runs-dir", str(tmp_path / "runs"))
    assert res.returncode != 0
    assert expect in res.stderr, res.stderr
    assert not (tmp_path / "runs").exists() or not any((tmp_path / "runs").iterdir())


def test_stub_run_prints_planned_calls_and_budget_remaining(tmp_path):
    runs = tmp_path / "runs"
    res = cli("run", "--phase", "dev", "--mode", "stub", "--runs-dir", str(runs))
    assert res.returncode == 0, res.stderr
    out = res.stdout.lower()
    assert "planned calls" in out
    assert "budget remaining" in out
    run_dirs = [d for d in runs.iterdir() if d.is_dir()]
    assert len(run_dirs) == 1
    assert (run_dirs[0] / "report.json").exists() and (run_dirs[0] / "ledger.jsonl").exists()


# C3 (brief F)
def test_stub_report_is_labeled_stub(tmp_path):
    cases = [stubs.normal_case("N1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", budget_cap=30, mode="stub")
    assert report["mode"] == "stub"
    assert "STUB" in report["label"]
    runs = tmp_path / "runs"
    res = cli("run", "--phase", "dev", "--mode", "stub", "--runs-dir", str(runs))
    assert res.returncode == 0, res.stderr
    (run_dir,) = [d for d in runs.iterdir() if d.is_dir()]
    on_disk = json.loads((run_dir / "report.json").read_text())
    assert on_disk["mode"] == "stub" and "STUB" in on_disk["label"]
