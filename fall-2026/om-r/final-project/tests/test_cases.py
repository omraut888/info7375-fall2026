"""Case building: TESTS.md F10 (CONTRACT s2; DECISIONS D3, D4, D26, D27; brief E).
Synthetic postings in the fixtures/postings.json shape; no real data needed."""
from auditor import cases


def _postings():
    return [{"id": f"board_{i}", "source": {"board": "board", "job_id": str(i)},
             "title": f"Synthetic role {i}", "body": f"Synthetic body {i}", "revision": 1,
             "label": "relevant" if i % 2 else "not relevant",
             "label_source": [{"file": "synthetic", "audit": "test", "key": f"K{i}"}]}
            for i in range(1, 8)]


def test_build_cases_normal_cases_carry_labels():
    ids = ["board_3", "board_1", "board_6"]
    built = cases.build_cases(_postings(), ids, phase="dev")
    normal = [c for c in built if c["kind"] == "normal"]
    assert [c["case_id"] for c in normal] == ids                 # split order kept
    by = {p["id"]: p for p in _postings()}
    for c in normal:
        assert c["label"] == by[c["case_id"]]["label"]
        assert c["posting"]["body"] == by[c["case_id"]]["body"]
        assert c["expected_revision"] == c["posting"]["revision"]
        assert "label" not in c["posting"]                       # the judge never sees the hand label


def test_build_cases_generates_five_faults_from_first_split_posting():
    ids = ["board_5", "board_2", "board_4"]
    built = cases.build_cases(_postings(), ids, phase="heldout")
    faults = {c["fault"]: c for c in built if c["kind"] == "fault"}
    assert set(faults) == {"empty", "whitespace", "missing", "wrong_type", "stale"}
    base = next(p for p in _postings() if p["id"] == "board_5")    # D26: first listed posting
    for f, c in faults.items():
        assert c["case_id"] == f"board_5__{f}" == c["posting"]["id"]
        assert c["posting"]["title"] == base["title"]
        assert "label" not in c and "label" not in c["posting"]
    assert faults["empty"]["posting"]["body"] == ""
    ws = faults["whitespace"]["posting"]["body"]
    assert isinstance(ws, str) and ws and not ws.strip()
    assert "body" not in faults["missing"]["posting"]
    assert faults["wrong_type"]["posting"]["body"] == cases.WRONG_TYPE_BODY == 12345   # D27
    stale = faults["stale"]
    assert stale["posting"]["body"] == base["body"]
    assert stale["expected_revision"] != stale["posting"]["revision"]
    for f in ("empty", "whitespace", "missing", "wrong_type"):
        assert faults[f]["expected_revision"] == faults[f]["posting"]["revision"]
