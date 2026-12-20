"""Building cases from vendored postings (DECISIONS D3, D4, D26, D27, D29)."""
FAULT_TYPES = ("empty", "whitespace", "missing", "wrong_type", "stale")
WRONG_TYPE_BODY = 12345   # D27
WHITESPACE_BODY = "   \n\t  "
PHASES = ("dev", "heldout")


def _judge_posting(p):
    """The posting as the judge may see it: never the hand label or its sources."""
    out = {"id": p["id"], "title": p["title"], "revision": p["revision"]}
    if "body" in p:
        out["body"] = p["body"]
    return out


def build_cases(postings, ids, phase):
    """Normal cases for the postings whose ids are listed (in that order), plus
    the five fault cases generated from the first listed posting (D26)."""
    if phase not in PHASES:
        raise ValueError(f"phase must be one of {PHASES}, not {phase!r}")
    by_id = {p["id"]: p for p in postings}
    missing = [i for i in ids if i not in by_id]
    if missing:
        raise ValueError(f"split ids not in postings: {missing}")
    if len(set(ids)) != len(ids) or not ids:
        raise ValueError("split ids must be a non-empty list without duplicates")

    cases = []
    for pid in ids:
        p = by_id[pid]
        cases.append({"case_id": pid, "kind": "normal", "label": p["label"],
                      "posting": _judge_posting(p), "expected_revision": p["revision"]})

    base = by_id[ids[0]]
    for fault in FAULT_TYPES:
        fid = f"{base['id']}__{fault}"
        post = {"id": fid, "title": base["title"], "revision": base["revision"]}
        expected = base["revision"]
        if fault == "empty":
            post["body"] = ""
        elif fault == "whitespace":
            post["body"] = WHITESPACE_BODY
        elif fault == "wrong_type":
            post["body"] = WRONG_TYPE_BODY
        elif fault == "stale":
            post["body"] = base["body"]
            expected = base["revision"] + 1     # D29: fixture revision 1, expected 2
        # "missing": no body key at all
        cases.append({"case_id": fid, "kind": "fault", "fault": fault,
                      "posting": post, "expected_revision": expected})
    return cases
