"""Held-out discipline: TESTS.md H1-H5 (CONTRACT s3, s4; DECISIONS D10, D11, D18, D19, D28). Offline stubs only."""
import hashlib
import json
import subprocess
from pathlib import Path

import importlib.util

import pytest

from auditor import heldout
from auditor.errors import FreezeMismatch, FreezeNotCommitted
from tests import stubs

REPO = Path(__file__).resolve().parents[1]


def _sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


SPLIT_SCRIPT = "tools/make_split.py"


def _tracked_and_clean(rel):
    res = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=REPO, capture_output=True, text=True)
    assert res.returncode == 0, f"{rel} is not tracked by git: {res.stderr.strip()}"
    dirty = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=REPO, capture_output=True, text=True)
    assert dirty.stdout == "", f"{rel} has uncommitted changes"


# H1 (s3, s4; D10, D18)
def test_split_file_is_committed():
    assert heldout.SPLIT_PATH == "fixtures/split.json"     # D10 location
    _tracked_and_clean(heldout.SPLIT_PATH)
    _tracked_and_clean(SPLIT_SCRIPT)                        # D18: the selection script is committed
    split = json.loads((REPO / heldout.SPLIT_PATH).read_text())
    assert isinstance(split.get("seed"), int)               # D18: the seed is inside split.json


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


# H4 (s3; D19)
@pytest.mark.parametrize("state", ["untracked", "modified"])
def test_heldout_run_requires_committed_clean_freeze(tmp_path, state):
    assert heldout.FREEZE_PATH == "fixtures/freeze.json"    # D19 location
    inputs = stubs.heldout_inputs(tmp_path, commit=(state == "modified"))
    if state == "modified":
        with open(inputs["freeze_path"], "a") as fh:
            fh.write("\n")                                   # uncommitted change to the committed freeze
    cases = [stubs.normal_case("H1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    with pytest.raises(FreezeNotCommitted):
        stubs.run(cases, judge, tmp_path / "run", run_id="h1", **inputs)
    assert judge.calls == 0


def test_heldout_run_proceeds_with_committed_clean_freeze(tmp_path):
    inputs = stubs.heldout_inputs(tmp_path)                 # committed and clean
    cases = [stubs.normal_case("H1", stubs.RELEVANT)]
    judge = stubs.always("correct", labels=stubs.labels_of(cases))
    report = stubs.run(cases, judge, tmp_path / "run", run_id="h1", **inputs)
    assert judge.calls == 5
    assert report["hand_label"] == {"passed": 5, "total": 5}


# H5 (s3; D10, D18, D28)
A17, H07 = "stripe_8130876", "stripe_8175656"


def _fixture(rel):
    path = REPO / rel
    assert path.exists(), f"{rel} is missing"
    return json.loads(path.read_text())


def test_split_composition_follows_d10():
    split = _fixture(heldout.SPLIT_PATH)
    labels = {p["id"]: p["label"] for p in _fixture("fixtures/postings.json")}
    dev, held = split["dev"], split["heldout"]
    assert set(dev) | set(held) <= set(labels), "split names a posting that is not in postings.json"
    assert A17 in dev and H07 in dev
    rel = {i for i, lab in labels.items() if lab == "relevant"}
    assert len(rel) == 4
    assert len(set(dev) & rel) == 2 and len(set(held) & rel) == 2      # all 4 relevant used, 2 each
    assert len([i for i in dev if labels[i] == "not relevant"]) == 3     # A17 + H07 + 1 random
    assert len([i for i in held if labels[i] == "not relevant"]) == 18
    assert not set(dev) & set(held)


def test_make_split_reproduces_committed_split():
    split = _fixture(heldout.SPLIT_PATH)
    script = REPO / SPLIT_SCRIPT
    assert script.exists(), f"{SPLIT_SCRIPT} is missing"
    spec = importlib.util.spec_from_file_location("make_split", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    again = mod.make_split(_fixture("fixtures/postings.json"), split["seed"])
    assert (again["dev"], again["heldout"]) == (split["dev"], split["heldout"])
    other = mod.make_split(_fixture("fixtures/postings.json"), split["seed"] + 1)
    assert set(other["dev"]) >= {A17, H07}                  # A17 and H07 are fixed in dev for any seed
