"""The offline stub judge used by `python -m auditor run --mode stub` (D36).

Deterministic and network-free. It answers each normal posting with its hand
label and answers invalid_input when the body is missing, empty, whitespace
only or not text, so a stub run exercises the whole pipeline (ledger, report,
replay, gate). Its numbers say nothing about the real judge; reports of stub
runs are labeled STUB.
"""
import json


def _reply(verdict, note):
    return json.dumps({"verdict": verdict,
                       "claims": [{"claim": f"offline stub: {note}", "quote": None, "contradicted_by": None}]})


def make_stub_judge(cases):
    labels = {c["posting"]["id"]: c["label"] for c in cases if c["kind"] == "normal"}

    def judge(posting):
        body = posting.get("body")
        if not isinstance(body, str) or not body.strip():
            return _reply("invalid_input", "posting.content is missing, empty or not text")
        return _reply(labels.get(posting["id"], "not relevant"), "answers the hand label")

    return judge
