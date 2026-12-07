"""The controlled failure (PREDICTION.md, committed before this file existed).

Approves the REAL proposal in rehearsal mode, builds CONSTRUCTED later
snapshots of the source (copies of JS4 run 2's evidence in this repo's
git-ignored evidence/; JS4's files are never written), mutates one shortlisted
posting, and runs the real gate and the 3 wrong gates on P1-P6.

    python3 -B tools/trigger.py      -> logs/trigger/results.json (+ printed report)
"""
import copy
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from js5 import approvals, canon, cli, deps, gate, source  # noqa: E402
from js5 import wrong_gate_w1_timestamp as W1, wrong_gate_w2_stored_digest as W2, wrong_gate_w3_proposal_file as W3  # noqa: E402

PID = "p-20261207T233506Z-5ddf5aa2"
DIGEST = "5ddf5aa2cabcd945669d112a8229f4d0ae4878ccc766c0cee22c65df8d34dd4e"
TARGET = 8738179002
SENTENCE = "This position is not eligible for visa sponsorship."
GATES = {"real": gate, "W1_timestamp": W1, "W2_stored_digest": W2, "W3_proposal_file": W3}
_F = deps.js3("filter")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def snapshot(name, now, mutate=None):
    """Copy JS4 run 2's evidence into evidence/<name>/ and write a CONSTRUCTED run report."""
    src_report = json.loads(deps.JS4_RUN2.read_text())
    root = ROOT / "evidence" / name
    if root.exists():
        shutil.rmtree(root)
    for entry in src_report["boards"].values():
        for rel in entry["evidence_files"]:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(deps.JS4_ROOT / rel, root / rel)
    gl = root / "evidence/gitlab_20261130T121146Z.json"
    note = "unchanged copy"
    if mutate:
        data = json.loads(gl.read_text())
        job = next(j for j in data["jobs"] if j["id"] == TARGET)
        before = job["content"]
        job["content"], note = mutate(before)
        assert job["content"] != before, f"{name}: mutation changed nothing"
        gl.write_text(json.dumps(data, ensure_ascii=False))
    rep = copy.deepcopy(src_report)
    rep["started_at"] = now.isoformat()
    rep["constructed"] = True
    rep["constructed_note"] = f"CONSTRUCTED by tools/trigger.py from JS4 run 20261130T121146Z: {note}"
    report = root / f"run_CONSTRUCTED-{name}.json"
    report.write_text(json.dumps(rep, indent=1))
    ptr = {"kind": "js2_run", "report": str(report), "root": str(root), "constructed": True}
    (root / "pointer.json").write_text(json.dumps(ptr, indent=1))
    return root / "pointer.json", note, sha(gl)


def m_edit(c):
    return c + "&lt;p&gt;" + SENTENCE + "&lt;/p&gt;", f"appended '{SENTENCE}' to gitlab {TARGET}"


def m_whitespace(c):
    i = c.index("GitLab is the intelligent")
    return c[:i] + "  \n   " + c[i:].replace(" ", "   ", 5), f"whitespace only: inserted/multiplied spaces in gitlab {TARGET}"


def m_entity(c):
    assert "&#39;" in c
    return c.replace("&#39;", "&#x27;", 1), f"entity only: first '&#39;' re-encoded as '&#x27;' in gitlab {TARGET}"


def run(gmod, p, recs, src, now, outbox=None):
    kw = dict(now=now, mode="rehearsal", register=json.loads((ROOT / "register.json").read_text()))
    if outbox:
        r, path = gmod.execute(p, recs, src, outbox=outbox, **kw)
    else:
        r, path = gmod.decide(p, recs, src, **kw), None
    r.pop("verified_proposal", None)
    failed = [f"{c['name']}->{c['fail_state']}" for c in r["checks"] if c["ok"] is False]
    dig = next(c for c in r["checks"] if c["name"] == "digest")
    return {"exit": r["exit"], "failed_checks": failed, "digest_ok": dig["ok"], "digest_detail": dig["detail"],
            "changed_items": r["changed_items"], "delivered": str(path.relative_to(ROOT)) if path else None,
            "source": r.get("source")}


def main():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    p = json.loads((ROOT / f"state/proposals/{PID}.json").read_text())
    assert canon.proposal_digest(p) == DIGEST == p["digest"], "the proposal on disk is not the one PREDICTION.md names"
    out = {"trigger_started": now.isoformat(), "proposal_id": PID, "approved_digest": DIGEST, "scenarios": {}}
    # Re-runnable (audit note, reproducibility): the wrong gates' deliveries from an earlier run would
    # otherwise make every wrong gate REFUSE on "already delivered" and hide what it does.
    shutil.rmtree(ROOT / "logs/trigger/wrong_gate_outbox", ignore_errors=True)

    # 1. The approval, through the real CLI (appends to state/approvals.jsonl).
    code = cli.main(["approve", PID, "--digest", DIGEST, "--as", "claude-code", "--mode", "rehearsal",
                     "--now", now.isoformat(), "--note",
                     "controlled-failure trigger (tools/trigger.py); rehearsal only; NOT Om's approval"])
    assert code == 0
    recs = approvals.load(ROOT / "state/approvals.jsonl")
    out["approval"] = recs[-1]

    # 2. CONSTRUCTED snapshots, dated now (they stand for a re-check a person authorized).
    snaps = {}
    for name, mut in (("unchanged", None), ("edited", m_edit), ("whitespace", m_whitespace), ("entity", m_entity)):
        ptr, note, gsha = snapshot(name, now, mut)
        snaps[name] = source.load_pointer(ptr)
        out.setdefault("snapshots", {})[name] = {"pointer": str(ptr.relative_to(ROOT)), "note": note,
                                                 "gitlab_evidence_sha256": gsha}
    js4_gitlab = sha(deps.JS4_ROOT / "evidence/gitlab_20261130T121146Z.json")
    out["js4_gitlab_evidence_sha256_unchanged"] = js4_gitlab
    edited_text = _F.field_text(snaps["edited"]["postings"][f"gitlab:{TARGET}"], "content")
    assert SENTENCE in edited_text, "the mutation did not reach field_text: the trigger would prove nothing"
    out["guard_mutation_visible_in_field_text"] = True
    for name in ("whitespace", "entity"):
        same = _F.field_text(snaps[name]["postings"][f"gitlab:{TARGET}"], "content") == \
               _F.field_text(snaps["unchanged"]["postings"][f"gitlab:{TARGET}"], "content")
        out[f"guard_{name}_field_text_identical_to_original"] = same
    real = source.load_pointer(ROOT / "state/current_source.json")

    S = out["scenarios"]
    # P1: real 7-day-old source, through the CLI (gate_log).
    S["P1_real_stale_source"] = {"real": run(gate, p, recs, real, now)}
    # P2, P5, P6: fresh snapshots, dry decide.
    for key, snap in (("P2_fresh_unchanged", "unchanged"), ("P5_fresh_whitespace_only", "whitespace"),
                      ("P6_fresh_entity_only", "entity")):
        S[key] = {g: run(m, p, recs, snaps[snap], now) for g, m in GATES.items()}
    # P3: the posting edited upstream. Real gate executes into the real outbox (must deliver nothing);
    # wrong gates execute into logs/trigger/wrong_gate_outbox/<gate>/.
    S["P3_fresh_posting_edited"] = {}
    for g, m in GATES.items():
        ob = ROOT / "outbox" if g == "real" else ROOT / "logs/trigger/wrong_gate_outbox" / g
        S["P3_fresh_posting_edited"][g] = run(m, p, recs, snaps["edited"], now, outbox=ob)
    # What the wrong gates delivered, set against what the board now says.
    for g, r in S["P3_fresh_posting_edited"].items():
        if r["delivered"]:
            txt = (ROOT / r["delivered"]).read_text()
            block = txt[txt.index(f"`{TARGET}`"):].split("\n## ")[0]
            r["delivered_says_for_target"] = [l for l in block.splitlines() if l.startswith("- flags:")]
            r["board_text_now_contains"] = SENTENCE
    # P4: the proposal FILE edited (in memory), real stale source and fresh unchanged snapshot.
    pe = copy.deepcopy(p)
    pe["items"][0]["text"] = pe["items"][0]["text"].replace("Enterprise AI", "Enterprise AI (entry level, 0-1 years)", 1)
    assert pe["items"][0]["text"] != p["items"][0]["text"] and pe["digest"] == DIGEST
    S["P4_proposal_file_edited_real_stale_source"] = {g: run(m, pe, recs, real, now) for g, m in GATES.items()}
    S["P4b_proposal_file_edited_fresh_unchanged"] = {g: run(m, pe, recs, snaps["unchanged"], now) for g, m in GATES.items()}
    out["js4_gitlab_evidence_sha256_after"] = sha(deps.JS4_ROOT / "evidence/gitlab_20261130T121146Z.json")
    assert out["js4_gitlab_evidence_sha256_after"] == js4_gitlab, "JS4 evidence changed!"
    (ROOT / "logs/trigger/results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    print(f"TRIGGER {now.isoformat()}  proposal {PID}  approved digest {DIGEST}")
    print(f"approval {out['approval']['approval_id']} by {out['approval']['approver']} ({out['approval']['mode']})")
    for n, s in out["snapshots"].items():
        print(f"snapshot {n:10} {s['note']}  gitlab sha256 {s['gitlab_evidence_sha256'][:16]}…")
    print(f"guard: edited sentence visible in field_text: {out['guard_mutation_visible_in_field_text']}; "
          f"whitespace field_text identical: {out['guard_whitespace_field_text_identical_to_original']}; "
          f"entity field_text identical: {out['guard_entity_field_text_identical_to_original']}")
    for sc, rs in S.items():
        print(f"\n{sc}")
        for g, r in rs.items():
            print(f"  {g:17} {r['exit']:8} failed={r['failed_checks']} changed={r['changed_items']} delivered={r['delivered']}")
            if g == "real" or r.get("delivered_says_for_target"):
                print(f"      digest: {r['digest_detail']}")
            if r.get("delivered_says_for_target"):
                print(f"      DELIVERED for gitlab {TARGET}: {r['delivered_says_for_target']}  while the board now says: \"{SENTENCE}\"")
    print(f"\nJS4 gitlab evidence sha256 before/after: {js4_gitlab[:16]}… / {out['js4_gitlab_evidence_sha256_after'][:16]}… (unchanged)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
