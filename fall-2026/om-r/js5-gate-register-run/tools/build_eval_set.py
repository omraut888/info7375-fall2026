"""Build eval/eval_set.json: the pool and EXPECTED outcome of every evaluation
item, fixed BEFORE the screen exists (APPROVAL.md section 6). This file never
imports js5.screen; the labels come from the sources named per axis.

    python3 -B tools/build_eval_set.py
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js5 import deps  # noqa: E402

ROOT = deps.ROOT
P = deps.js4("postings")
F = deps.js3("filter")

# --- location: my hand reading of every distinct ATS location string in the pool.
# Priya: current_location Boston, MA; open_to_remote true; no relocation stated.
# fits = Boston/MA or remote within the US. Same field the screen reads -> EASY.
LOCATION_FITS = {
    "Bangalore, India": False, "Chicago": False, "Chicago, IL, Seattle, WA": False,
    "Dublin": False, "London": False, "New York, NY": False, "Remote - US": True,
    "Remote, Canada; Remote, Poland; Remote, United Kingdom": False,
    "Remote, Canada; Remote, United States": True,
    "Remote, Israel; Remote, Poland; Remote, United Kingdom": False,
    "Remote, United Kingdom": False, "Remote, United States": True, "San Francisco": False,
    "Seattle": False, "Seattle, San Francisco, New York": False, "Seattle, WA, Remote-US": True,
    "Singapore": False, "Toronto": False, "Toronto or Chicago": False, "Toronto, Canada": False,
    "US - Remote": True,
    "United States": True,  # ambiguous: US-wide, Boston not excluded; read as fitting
    "Boston, MA": True, "London, United Kingdom": False, "MX- Mexico City": False, "Washington, D.C.": False,
}

# --- fit where Om never judged the posting: my reading (claude-code-reading).
# Filled after listing which pool items lack an Om verdict (see the build log).
CLAUDE_FIT = {
    ("stripe", 8338845): ("not relevant", "'Minimum requirements 10+ years of experience in technical, customer-facing roles involving SaaS products'; customer-facing SaaS architect role"),
    ("stripe", 8399913): ("not relevant", "'Minimum requirements 8+ years of experience in offensive security, penetration testing, red teaming'; Staff security role"),
    ("stripe", 8417797): ("not relevant", "'This is a Staff Engineer role - that typically means you have 10+ years of professional software engineering experience'"),
}

# --- JS4's real Claude work-authorization labels (JS4 logs/authz_20261130T091131Z.json).
AUTHZ_POOL = [("gitlab", 8859063002), ("stripe", 7981587),
              ("palantir", "61eaa54c-e1b7-4064-afad-f7df3d48d652"),
              ("palantir", "fd952b52-7b9c-4056-a3dd-0bc41fcfe603")]
CONFIRMED_404 = {("gitlab", 8621733002), ("gitlab", 8638232002)}  # JS4 logs/21


def om_verdicts():
    """{(board, id): (verdict, source)} from Om's own worksheets. JS4's (run 2
    text, 2026-11-30) wins over JS3's (run 2026-11-21 text)."""
    out = {}
    for f in sorted((deps.JS3_ROOT / "logs/reject_audit").glob("*_draft.md")):
        text = f.read_text()
        heads = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r"^## ([ABC]\d+)\. \[(\w+)\] id (\S+)", text, re.M)}
        for m in re.finditer(r"^\*\*([ABC]\d+): (relevant|not relevant)\*\*", text, re.M):
            b, i = heads[m.group(1)]
            out[(b, _id(i))] = (m.group(2), f"Om, JS3 {f.relative_to(deps.JS3_ROOT)} {m.group(1)}")
    f = deps.JS4_ROOT / "logs/worker_b_hand_worksheet_judged.md"
    text = f.read_text()
    for m in re.finditer(r"^## (H\d+)\. \[(\w+)\] id (\S+)(.*?)\*\*Hand verdict \(relevant / not relevant\):\*\* (relevant|not relevant)",
                         text, re.M | re.S):
        out[(m.group(2), _id(m.group(3)))] = (m.group(5), f"Om, JS4 logs/worker_b_hand_worksheet_judged.md {m.group(1)}")
    return out


def _id(s):
    return int(s) if s.isdigit() else s


def main():
    _, ps4, _, _ = P.load_run(str(deps.JS4_RUN2), str(deps.JS4_ROOT))
    _, ps3, _, _ = P.load_run(str(deps.JS3_RUN), str(deps.JS3_ROOT))
    mem = json.loads((deps.JS4_ROOT / "state/memory.json").read_text())["postings"]
    authz = {(r["board"], r["id"]): [s["stance"] for s in r["sentences"]]
             for r in json.loads((deps.JS4_ROOT / "logs/authz_20261130T091131Z.json").read_text())}
    om = om_verdicts()
    by4 = {(p["board"], p["id"]): p for p in ps4}
    nskills = lambda p: len(F.classify(p)["matched_skills"])  # noqa: E731

    items = []
    def add(pool, p, status):
        key = (p["board"], p["id"])
        # hard = at least one of the labels that decide the expected outcome came
        # from a reader independent of the screen (Om, a 404, JS4's Claude authz).
        labels, sources, hard = [], [], False
        if status == "gone":
            labels.append("dead")
            sources.append("JS4 state/memory.json v3 status gone" + (" + JS4 logs/21 single-job 404" if key in CONFIRMED_404 else ""))
            hard |= key in CONFIRMED_404
        fit = None
        if key in om:
            fit, src = om[key]
            sources.append(f"fit: {src}")
            hard |= fit == "not relevant"
        elif key in CLAUDE_FIT:
            fit, why = CLAUDE_FIT[key]
            sources.append(f"fit: claude-code-reading ({why})")
        if fit == "not relevant":
            labels.append("fit")
        loc = p["meta"]["location"]
        if loc not in LOCATION_FITS:
            raise SystemExit(f"no hand location label for {loc!r} ({key})")
        if not LOCATION_FITS[loc]:
            labels.append("location")
        sources.append(f"location: ATS field {loc!r} (hand table, easy)")
        st = authz.get(key, [])
        if "requires_existing_authorization" in st:
            labels.append("authorization")
            sources.append("authorization: JS4 Claude authz label requires_existing_authorization")
            hard = True
        elif "unclear" in st:
            labels.append("decision")
            sources.append("authorization: JS4 Claude authz label unclear")
        skip = [l for l in labels if l != "decision"]
        expected = ("skip" if skip else "needs_decision" if "decision" in labels else
                    "keep" if fit == "relevant" else "unlabeled")
        items.append({"eval_id": f"{pool}:{p['board']}:{p['id']}", "pool": pool, "board": p["board"], "id": p["id"],
                      "title": p["title"].strip(), "ats_location": loc, "skill_words": nskills(p),
                      "expected": expected, "expected_reasons": skip or (["decision"] if "decision" in labels else []),
                      "label_sources": sources, "difficulty": "hard" if hard else "easy",
                      "om_fit": fit if key in om else None})

    for p in ps4:
        if nskills(p) >= 2:
            add("E-REAL-KW", p, mem[f"{p['board']}:{p['id']}"]["status"])
    for p in ps3:
        if nskills(p) >= 2 and mem.get(f"{p['board']}:{p['id']}", {}).get("status") == "gone":
            add("E-REAL-DEAD", p, "gone")
    for key in AUTHZ_POOL:
        add("E-REAL-AUTHZ", by4[key], mem[f"{key[0]}:{key[1]}"]["status"])
    cons = json.loads((ROOT / "eval/constructed_postings.json").read_text())
    for p in cons["postings"]:
        exp = p["expected"]
        items.append({"eval_id": f"E-CONSTRUCTED:{p['id']}", "pool": "E-CONSTRUCTED", "board": p["board"], "id": p["id"],
                      "title": p["title"], "ats_location": p["meta"]["location"], "skill_words": nskills(p),
                      "expected": exp.split(":")[0], "expected_reasons": [exp.split(":")[1]] if ":" in exp else
                      (["decision"] if exp == "needs_decision" else []),
                      "label_sources": [f"designed: {p['constructed_purpose']}"], "difficulty": "designed", "om_fit": None})

    unl = [i for i in items if i["expected"] == "unlabeled"]
    out = {"_comment": "Expected outcomes fixed before js5/screen.py existed (APPROVAL.md section 6). Built by tools/build_eval_set.py.",
           "real_source": str(deps.JS4_RUN2.relative_to(deps.JS4_ROOT.parent)),
           "n": len(items), "unlabeled": len(unl), "items": items}
    (ROOT / "eval/eval_set.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    from collections import Counter
    print(f"eval items: {len(items)}  by pool: {dict(Counter(i['pool'] for i in items))}")
    print(f"expected: {dict(Counter(i['expected'] for i in items))}  difficulty: {dict(Counter(i['difficulty'] for i in items))}")
    for i in items:
        print(f"  {i['expected']:14} {','.join(i['expected_reasons']):22} {i['difficulty']:8} {i['eval_id']:58} | {i['title'][:48]} | {i['ats_location']}")
    for i in unl:
        print(f"UNLABELED (no Om verdict, no claude-code reading yet): {i['eval_id']} {i['title']}")
    return 1 if unl else 0


if __name__ == "__main__":
    sys.exit(main())
