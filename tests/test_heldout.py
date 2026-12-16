"""Held-out discipline: TESTS.md H1-H2 (CONTRACT s3; split sizes from s4). Offline stubs only."""
import subprocess
from pathlib import Path

import pytest

from auditor import heldout, runner
from auditor.errors import FreezeMismatch
from tests import stubs

REPO = Path(__file__).resolve().parents[1]


# H1
def test_split_file_is_committed():
    res = subprocess.run(["git", "ls-files", "--error-unmatch", heldout.SPLIT_PATH],
                         cwd=REPO, capture_output=True, text=True)
    assert res.returncode == 0, f"{heldout.SPLIT_PATH} is not tracked by git: {res.stderr.strip()}"
    dirty = subprocess.run(["git", "status", "--porcelain", "--", heldout.SPLIT_PATH],
                           cwd=REPO, capture_output=True, text=True)
    assert dirty.stdout == "", "the committed split has uncommitted changes"


def test_split_loads_disjoint_dev_and_heldout():
    split = heldout.load_split(REPO / heldout.SPLIT_PATH)
    dev, held = split["dev"], split["heldout"]
    assert len(dev) == 5 and len(held) == 20          # CONTRACT s4: 5 dev postings, 20 held-out
    assert len(set(dev)) == 5 and len(set(held)) == 20
    assert not set(dev) & set(held)


# H2
def _heldout_attempt(tmp_path, prompt, rules):
    freeze = tmp_path / "freeze.json"
    heldout.write_freeze(freeze, prompt_text="FROZEN PROMPT v1", scoring_rules_text="FROZEN RULES v1")
    cases = [stubs.normal_case("H1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    with pytest.raises(FreezeMismatch):
        runner.run_audit(cases, judge, tmp_path / "run", run_id="h1", budget_cap=110,
                         phase="heldout", freeze_path=freeze,
                         prompt_text=prompt, scoring_rules_text=rules)
    assert judge.calls == 0


def test_heldout_run_refuses_if_prompt_differs_from_freeze(tmp_path):
    _heldout_attempt(tmp_path, prompt="FROZEN PROMPT v1 (tweaked)", rules="FROZEN RULES v1")


def test_heldout_run_refuses_if_scoring_rules_differ_from_freeze(tmp_path):
    _heldout_attempt(tmp_path, prompt="FROZEN PROMPT v1", rules="FROZEN RULES v2")
