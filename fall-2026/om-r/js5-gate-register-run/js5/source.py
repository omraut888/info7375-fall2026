"""The CURRENT source the screen and the gate read (PLAN.md R1).

state/current_source.json is a pointer, written only by collection or by the
snapshot tool, never by a proposal:
    {"kind": "js2_run", "report": <run_*.json>, "root": <project root>}
    {"kind": "constructed", "file": <constructed postings json>}
    {"kind": "composite", "parts": [<pointer>, ...]}
A loaded source: {label, fetched_at, boards, postings{"board:id": posting}, evidence_sha256}.
"""
import json
from pathlib import Path

from js5 import deps

_P = deps.js4("postings")


def _expand(v):
    """Pointers may name {ROOT}, {JS3_ROOT} or {JS4_ROOT} instead of absolute paths."""
    if isinstance(v, str):
        for name in ("JS3_ROOT", "JS4_ROOT"):
            v = v.replace("{" + name + "}", str(getattr(deps, name)))
        return v.replace("{ROOT}", str(deps.ROOT))
    if isinstance(v, list):
        return [_expand(x) for x in v]
    if isinstance(v, dict):
        return {k: _expand(x) for k, x in v.items()}
    return v


def load(ptr):
    ptr = _expand(ptr)
    kind = ptr.get("kind")
    if kind == "js2_run":
        report, ps, per_board, hashes = _P.load_run(ptr["report"], ptr["root"])
        return {"label": Path(ptr["report"]).stem.removeprefix("run_"), "fetched_at": report["started_at"],
                "boards": [b for b, e in per_board.items() if e["status"] == "ok"],
                "postings": {f"{p['board']}:{p['id']}": p for p in ps}, "evidence_sha256": hashes,
                # either file may say CONSTRUCTED; neither may un-say it (audit note R2)
                "constructed": bool(ptr.get("constructed") or report.get("constructed"))}
    if kind == "constructed":
        raw = Path(ptr["file"]).read_bytes()
        d = json.loads(raw)
        ps = [p for p in d["postings"] if p.get("live_in_constructed_source", True)]
        import hashlib
        return {"label": d.get("label", "CONSTRUCTED"), "fetched_at": d["fetched_at"], "boards": ["CONSTRUCTED"],
                "postings": {f"{p['board']}:{p['id']}": p for p in ps},
                "evidence_sha256": {ptr["file"]: hashlib.sha256(raw).hexdigest()}, "constructed": True}
    if kind == "composite":
        parts = [load(p) for p in ptr["parts"]]
        out = {"label": "+".join(p["label"] for p in parts), "fetched_at": min(p["fetched_at"] for p in parts),
               "boards": [b for p in parts for b in p["boards"]], "postings": {}, "evidence_sha256": {},
               "constructed": any(p["constructed"] for p in parts)}
        for p in parts:
            out["postings"].update(p["postings"])
            out["evidence_sha256"].update(p["evidence_sha256"])
        return out
    raise ValueError(f"unknown source kind {kind!r}")


def load_pointer(path):
    return load(json.loads(Path(path).read_text()))
