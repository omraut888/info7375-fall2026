"""Vendored inputs: TESTS.md V1-V4 (CONTRACT s2, s4; DECISIONS D1, D28; brief C). Reads only files inside this repo."""
import difflib
import hashlib
import importlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
POSTINGS = REPO / "fixtures" / "postings.json"
CANDIDATE = REPO / "fixtures" / "candidate_priya_nair.json"
PROMPT_PY = REPO / "auditor" / "judge_prompt.py"
ORIGINAL = REPO / "fixtures" / "provenance" / "shortlist_v1_original.txt"
DIFF = REPO / "fixtures" / "provenance" / "shortlist_v1_to_v1_invalid.diff"
SOURCES = REPO / "SOURCES.md"
VENDORED = (CANDIDATE, POSTINGS, ORIGINAL, DIFF, PROMPT_PY)
FIELDS = {"id", "source", "title", "body", "revision", "label", "label_source"}


def _need(path):
    assert path.exists(), f"{path.relative_to(REPO)} is missing"
    return path


# V1 (brief C3)
def test_postings_fixture_counts_and_fields():
    postings = json.loads(_need(POSTINGS).read_text())
    assert isinstance(postings, list)
    assert len(postings) == 91
    assert len({p["id"] for p in postings}) == 91
    assert sum(p["label"] == "relevant" for p in postings) == 4
    assert sum(p["label"] == "not relevant" for p in postings) == 87
    for p in postings:
        assert set(p) == FIELDS, p.get("id")
        assert isinstance(p["body"], str) and p["body"].strip(), p["id"]
        assert p["id"] == f'{p["source"]["board"]}_{p["source"]["job_id"]}'      # D28
        assert p["label_source"] and all(ls.get("file") and ls.get("audit") for ls in p["label_source"])


def test_a17_and_h07_present_and_not_relevant():
    by = {p["id"]: p for p in json.loads(_need(POSTINGS).read_text())}
    for pid in ("stripe_8130876", "stripe_8175656"):                           # A17, H07
        assert pid in by, pid
        assert by[pid]["label"] == "not relevant"


# V2 (s4; brief C2)
def test_candidate_profile_is_fictional():
    text = _need(CANDIDATE).read_text()
    data = json.loads(text)
    assert data["name"] == "Priya Nair"
    assert data.get("fictional") is True
    low = text.lower()
    for marker in ("raut", "northeastern", "gmail", "linkedin"):
        assert marker not in low, f"candidate profile contains {marker!r}"
    assert data["email"].endswith("@example.com")
    assert re.search(r"555-01\d\d", data["phone"]), "phone is not in the reserved fictional 555-01xx range"


# V3 (s2 "Judge version"; D1; brief C1)
def test_judge_prompt_differs_from_original_only_by_invalid_input():
    _need(PROMPT_PY)
    original = _need(ORIGINAL).read_text()
    judge_prompt = importlib.import_module("auditor.judge_prompt")
    assert judge_prompt.ALLOWED_VERDICTS == ("relevant", "not relevant", "invalid_input")
    changed = [l for l in difflib.unified_diff(original.splitlines(), judge_prompt.SYSTEM_PROMPT.splitlines(),
                                               lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    assert any(l.startswith("+") for l in changed), "the vendored prompt adds nothing"
    assert all("invalid_input" in l for l in changed), [l for l in changed if "invalid_input" not in l]
    diff_lines = [l for l in _need(DIFF).read_text().splitlines()
                  if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    assert diff_lines and all("invalid_input" in l for l in diff_lines)


# V4 (brief C4)
def test_sources_md_lists_vendored_hashes_and_packages():
    text = _need(SOURCES).read_text()
    for path in VENDORED:
        sha = hashlib.sha256(_need(path).read_bytes()).hexdigest()
        assert sha in text, f"SOURCES.md lacks the current sha256 of {path.relative_to(REPO)}"
    pkgs = [l.split("==")[0] for l in (REPO / "requirements.txt").read_text().splitlines()
            if l.strip() and not l.startswith("#")]
    assert pkgs
    for name in pkgs:
        assert name in text, f"SOURCES.md does not list package {name}"
    assert "License" in text or "license" in text
