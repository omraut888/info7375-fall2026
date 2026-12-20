"""Build fixtures/postings.json from the committed JS3/JS4 evidence and hand labels.

READ-ONLY on the source repos; run once at vendoring time (it needs the sibling
repos, the auditor and its tests do not):

    python tools/vendor_postings.py [--desktop ~/Desktop]

Labels: JS3 reject audit (logs/reject_audit/{A,B,C}_*_draft.md, lines
"**<KEY>: relevant|not relevant**") and JS4 hand verdicts
(logs/worker_b_hand_worksheet_judged.md, "**Hand verdict ...:** <label>").
Body/title: js3.filter.field_text of the committed evidence (DECISIONS D29),
loaded for JS3 via js3.postings.load_run exactly as the Nov 23 audit did.
Ids: "<board>_<job id>" (D28). Revision: 1 (D29).
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True   # never write __pycache__ into a source repo

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "fixtures" / "postings.json"

JS3 = "js3-filter-tool-score"
JS4 = "js4-plan-evidence-memory"
JS3_DRAFTS = [("A", "logs/reject_audit/A_random_rejected_draft.md", "JS3 reject audit, group A (random sample of rejected)"),
              ("B", "logs/reject_audit/B_near_threshold_draft.md", "JS3 reject audit, group B (near threshold)"),
              ("C", "logs/reject_audit/C_relevant_draft.md", "JS3 reject audit, group C (filter-relevant)")]
JS4_SHEET = ("logs/worker_b_hand_worksheet_judged.md", "JS4 hand verdicts H01-H07 (Worker B worksheet)")
JS4_EVIDENCE = {"gitlab": "evidence/gitlab_20261130T091131Z.json", "stripe": "evidence/stripe_20261130T091131Z.json"}


def js3_labels(js3_root):
    out = []
    for letter, rel, audit in JS3_DRAFTS:
        text = (js3_root / rel).read_text()
        heads = {}
        for sec in re.split(r"\n(?=## [A-C]\d+\. )", text)[1:]:
            m = re.match(r"## ([A-C]\d+)\. \[(\w+)\] id (\S+)", sec)
            heads[m.group(1)] = (m.group(2), m.group(3))
        for m in re.finditer(r"^\*\*([A-C]\d+): (relevant|not relevant)\*\*", text, re.M):
            board, job = heads[m.group(1)]
            out.append({"board": board, "job_id": job, "label": m.group(2),
                        "label_source": {"file": f"{JS3}/{rel}", "audit": audit, "key": m.group(1)}})
    return out


def js4_labels(js4_root):
    rel, audit = JS4_SHEET
    text = (js4_root / rel).read_text()
    out = []
    for sec in re.split(r"\n(?=## H\d+\. )", text)[1:]:
        m = re.match(r"## (H\d+)\. \[(\w+)\] id (\S+)", sec)
        v = re.search(r"^\*\*Hand verdict \(relevant / not relevant\):\*\* (relevant|not relevant)\s*$", sec, re.M)
        out.append({"board": m.group(2), "job_id": m.group(3), "label": v.group(1),
                    "label_source": {"file": f"{JS4}/{rel}", "audit": audit, "key": m.group(1)}})
    return out


def _evidence_file_for(root, rel_files, job_id):
    """The evidence file whose parsed records include this job id (Greenhouse
    {"jobs": [...]} or Lever [...])."""
    for rel in rel_files:
        data = json.loads((root / rel).read_text())
        records = data["jobs"] if isinstance(data, dict) and "jobs" in data else data
        if any(str(r.get("id")) == str(job_id) for r in records):
            return rel
    raise SystemExit(f"job {job_id} not found in {rel_files}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desktop", default=str(Path.home() / "Desktop"))
    args = ap.parse_args()
    desk = Path(args.desktop).expanduser()
    js3_root, js4_root = desk / JS3, desk / JS4

    sys.path.insert(0, str(js3_root))
    from js3.filter import field_text          # noqa: E402  (read-only use of the JS3 code)
    from js3.postings import load_run           # noqa: E402

    report, js3_posts, _ = load_run(js3_root / "logs" / "run_20261121T132140Z.json", js3_root)
    js3_by = {(p["board"], str(p["id"])): p for p in js3_posts}
    js3_files = {b: e["evidence_files"] for b, e in report["boards"].items() if e.get("board_status") == "ok"}
    js4_by = {}
    for board, rel in JS4_EVIDENCE.items():
        for job in json.loads((js4_root / rel).read_text())["jobs"]:
            js4_by[(board, str(job["id"]))] = (job, rel)

    merged = {}
    for lab in js3_labels(js3_root) + js4_labels(js4_root):
        key = (lab["board"], lab["job_id"])
        entry = merged.setdefault(key, {"labels": set(), "sources": []})
        entry["labels"].add(lab["label"])
        entry["sources"].append(lab["label_source"])

    postings = []
    for (board, job), entry in sorted(merged.items()):
        if len(entry["labels"]) != 1:
            raise SystemExit(f"conflicting labels for {board} {job}: {entry['labels']}")
        if (board, job) in js3_by:
            p = js3_by[(board, job)]
            ev_root, ev_files, repo_name = js3_root, js3_files[board], JS3
            title, body = field_text(p, "title"), field_text(p, "content")
            labeled_in_js4 = any(src["file"].startswith(JS4) for src in entry["sources"])
            if labeled_in_js4:             # labeled in both audits: the texts must agree
                j4 = js4_by[(board, job)][0]
                if field_text(j4, "content") != body:
                    raise SystemExit(f"JS3/JS4 text differs for {board} {job}")
        else:
            j4, rel = js4_by[(board, job)]
            ev_root, ev_files, repo_name = js4_root, [rel], JS4
            title, body = field_text(j4, "title"), field_text(j4, "content")
        ev = _evidence_file_for(ev_root, ev_files, job)
        if not body.strip():
            raise SystemExit(f"empty body for {board} {job}")
        postings.append({
            "id": f"{board}_{job}",
            "source": {"board": board, "job_id": job, "evidence_file": f"{repo_name}/{ev}"},
            "title": title,
            "body": body,
            "revision": 1,
            "label": next(iter(entry["labels"])),
            "label_source": entry["sources"],
        })

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(postings, indent=2, ensure_ascii=False) + "\n")
    n_rel = sum(p["label"] == "relevant" for p in postings)
    print(f"wrote {OUT.relative_to(REPO)}: {len(postings)} postings, {n_rel} relevant, {len(postings) - n_rel} not relevant")


if __name__ == "__main__":
    main()
