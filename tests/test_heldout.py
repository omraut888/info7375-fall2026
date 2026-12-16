"""Held-out discipline: TESTS.md H1-H3 (CONTRACT s3, s4; DECISIONS D10, D11). Offline stubs only."""
import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from auditor import heldout
from auditor.errors import FreezeMismatch
from tests import stubs

REPO = Path(__file__).resolve().parents[1]


def _sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


# H1 (s3, s4; D10)
def test_split_file_is_committed():
    assert heldout.SPLIT_PATH == "fixtures/split.json"     # D10 location
    res = subprocess.run(["git", "ls-files", "--error-unmatch", heldout.SPLIT_PATH],
                         cwd=REPO, capture_output=True, text=True)
    assert res.returncode == 0, f"{heldout.SPLIT_PATH} is not tracked by git: {res.stderr.strip()}"
    dirty = subprocess.run(["git", "status", "--porcelain", "--", heldout.SPLIT_PATH],
                           cwd=REPO, capture_output=True, text=True)
    assert dirty.stdout == "", "the committed split has uncommitted changes"


def test_split_loads_disjoint_dev_and_heldout():
    split = heldout.load_split(REPO / heldout.SPLIT_PATH)
    dev, held = split["dev"], split["heldout"]
    assert len(dev) == 5 and len(held) == 20          # D10 / CONTRACT s4: 5 dev postings, 20 held-out
    assert len(set(dev)) == 5 and len(set(held)) == 20
    assert not set(dev) & set(held)


# H2 (s3; D11)
@pytest.mark.parametrize("changed", ["prompt", "scoring", "split"])
def test_heldout_run_refuses_if_frozen_input_differs(tmp_path, changed):
    inputs = stubs.heldout_inputs(tmp_path, prompt_text="FROZEN PROMPT v1")
    if changed == "prompt":
        inputs["prompt_text"] = "FROZEN PROMPT v1 (tweaked)"
    elif changed == "scoring":
        with open(inputs["scoring_path"], "a") as fh:
            fh.write("# edited after the freeze\n")
    else:
        split = json.loads(inputs["split_path"].read_text())
        split["dev"][0], split["heldout"][0] = split["heldout"][0], split["dev"][0]
        inputs["split_path"].write_text(json.dumps(split))
    cases = [stubs.normal_case("H1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    with pytest.raises(FreezeMismatch):
        stubs.run(cases, judge, tmp_path / "run", run_id="h1", **inputs)
    assert judge.calls == 0


# H3 (s3; D11)
def test_write_freeze_records_three_hashes(tmp_path):
    scoring = tmp_path / "scoring_copy.py"
    scoring.write_text("# stand-in for auditor/scoring.py\n")
    split = tmp_path / "split.json"
    split.write_text('{"dev": ["D0"], "heldout": ["H0"]}')
    prompt = "FROZEN PROMPT v1"
    freeze = tmp_path / "freeze.json"
    heldout.write_freeze(freeze, prompt, scoring, split)
    expected = {_sha_bytes(prompt.encode("utf-8")), _sha_bytes(scoring.read_bytes()), _sha_bytes(split.read_bytes())}
    data = json.loads(freeze.read_text())
    found = {v for v in _walk_values(data) if isinstance(v, str) and len(v) == 64}
    assert expected <= found, f"freeze.json is missing a hash: {expected - found}"


def _walk_values(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _walk_values(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_values(v)
    else:
        yield obj
