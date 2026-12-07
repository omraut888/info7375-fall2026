"""Run the screen over the pre-registered evaluation set (eval/eval_set.json,
committed before js5/screen.py existed) and score it against the expected
outcomes. Also cross-checks the screen's authorization rule against JS4's
14 real Claude authz labels. -> logs/eval_result.json (+ printed report)

    python3 -B tools/run_eval.py
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from js5 import deps, policy, proposal, screen, source  # noqa: E402

CONS = ROOT / "eval/constructed_postings.json"
REASON_CLASS = {"dead": "dead", "location": "location", "authorization": "authorization",
                "authorization_unclear": "decision"}


def reason_class(r):
    if r is None:
        return None
    return "fit" if r.startswith("filter:") else REASON_CLASS.get(r, r)


def main():
    es = json.loads((ROOT / "eval/eval_set.json").read_text())
    cur = source.load({"kind": "composite", "parts": [
        {"kind": "js2_run", "report": str(deps.JS4_RUN2), "root": str(deps.JS4_ROOT)},
        {"kind": "constructed", "file": str(CONS)}]})
    old = source.load({"kind": "js2_run", "report": str(deps.JS3_RUN), "root": str(deps.JS3_ROOT)})
    allcons = {f"{p['board']}:{p['id']}": p for p in json.loads(CONS.read_text())["postings"]}

    rows, candidates = [], []
    for it in es["items"]:
        k = f"{it['board']}:{it['id']}"
        p = cur["postings"].get(k) or old["postings"].get(k) or allcons.get(k)
        candidates.append(p)
        r = screen.screen_one(p, cur)
        rc = reason_class(r["reason"])
        outcome_ok = r["outcome"] == it["expected"]
        reason_ok = outcome_ok and (r["outcome"] != "skip" or rc in it["expected_reasons"])
        rows.append({**{k2: it[k2] for k2 in ("eval_id", "pool", "title", "ats_location", "expected", "expected_reasons", "difficulty", "om_fit")},
                     "screen_outcome": r["outcome"], "screen_reason": r["reason"], "screen_reason_class": rc,
                     "screen_flags": r["flags"], "screen_sentence": r["sentence"],
                     "outcome_agrees": outcome_ok, "reason_agrees": reason_ok})

    n = len(rows)
    skipped = [r for r in rows if r["screen_outcome"] == "skip"]
    by_pool = defaultdict(lambda: Counter())
    for r in rows:
        by_pool[r["pool"]][r["screen_outcome"]] += 1
    confusion = Counter((r["expected"], r["screen_outcome"]) for r in rows)
    hard = [r for r in rows if r["difficulty"] == "hard"]
    real = [r for r in rows if r["pool"] != "E-CONSTRUCTED"]
    p = proposal.build(candidates, cur, now=datetime(2026, 12, 7, 23, 45, tzinfo=timezone.utc))

    # Authorization rule vs JS4's real Claude labels (14 calls, JS4 logs/39).
    authz = json.loads((deps.JS4_ROOT / "logs/authz_20261130T091131Z.json").read_text())
    run1 = source.load({"kind": "js2_run", "report": str(deps.JS4_ROOT / "logs/run_20261130T091131Z.json"), "root": str(deps.JS4_ROOT)})
    xcheck = []
    for a in authz:
        post = run1["postings"][f"{a['board']}:{a['id']}"]
        stance, sent = screen.authorization(post)
        claude = sorted({s["stance"] for s in a["sentences"]})
        xcheck.append({"posting": f"{a['board']}:{a['id']}", "claude": claude, "screen": stance, "screen_sentence": sent})

    out = {"generated_by": "tools/run_eval.py", "eval_set": "eval/eval_set.json", "n": n,
           "skipped": len(skipped), "skip_rate": round(len(skipped) / n, 4),
           "by_pool": {k: dict(v) for k, v in by_pool.items()},
           "confusion_expected_vs_screen": {f"{a}->{b}": c for (a, b), c in sorted(confusion.items())},
           "outcome_agreement": sum(r["outcome_agrees"] for r in rows),
           "reason_agreement": sum(r["reason_agrees"] for r in rows),
           "hard_subset": {"n": len(hard), "outcome_agreement": sum(r["outcome_agrees"] for r in hard),
                           "skipped": sum(r["screen_outcome"] == "skip" for r in hard)},
           # audit note R3: a screen that skips everything. Every REAL item is expected "skip",
           # so on real data a skip rate cannot tell judgment from refusal; this baseline says so.
           "baseline_skip_all": {
               "real_n": len(real), "real_agree_screen": sum(r["outcome_agrees"] for r in real),
               "real_agree_skip_all": sum(r["expected"] == "skip" for r in real),
               "hard_agree_screen": sum(r["outcome_agrees"] for r in hard),
               "hard_agree_skip_all": sum(r["expected"] == "skip" for r in hard),
               "real_screen_keeps": sum(r["screen_outcome"] != "skip" for r in real),
               "real_screen_keeps_expected_keep": sum(r["screen_outcome"] != "skip" and r["expected"] != "skip" for r in real),
               "constructed_agree_screen": sum(r["outcome_agrees"] for r in rows if r not in real),
               "constructed_agree_skip_all": sum(r["expected"] == "skip" for r in rows if r not in real)},
           "eval_proposal": {"items": [f"{i['board']}:{i['id']}" for i in p["items"]],
                             "needs_decision": [f"{i['board']}:{i['id']}" for i in p["needs_decision"]],
                             "deferred": [f"{d['board']}:{d['id']}" for d in p["deferred"]],
                             "budget": policy.ATTENTION_BUDGET},
           "authz_crosscheck_vs_js4_claude": xcheck, "rows": rows}
    (ROOT / "logs/eval_result.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    print(f"EVAL: {n} items; screen skipped {len(skipped)} = {out['skip_rate']:.1%} (target >= 50%)")
    for pool, c in out["by_pool"].items():
        tot = sum(c.values())
        print(f"  {pool:14} n={tot:2}  skip {c.get('skip', 0):2} ({c.get('skip', 0) / tot:.0%})  keep {c.get('keep', 0)}  needs_decision {c.get('needs_decision', 0)}")
    print(f"outcome agrees with expected: {out['outcome_agreement']}/{n}; outcome AND reason: {out['reason_agreement']}/{n}")
    print("confusion (expected -> screen):", out["confusion_expected_vs_screen"])
    h = out["hard_subset"]
    print(f"HARD subset (deciding label from an independent reader): n={h['n']}, outcome agrees {h['outcome_agreement']}/{h['n']}")
    b = out["baseline_skip_all"]
    print(f"BASELINE skip-everything (audit note R3): real {b['real_agree_skip_all']}/{b['real_n']} vs screen {b['real_agree_screen']}/{b['real_n']}; "
          f"hard {b['hard_agree_skip_all']}/{h['n']} vs screen {b['hard_agree_screen']}/{h['n']}; "
          f"CONSTRUCTED {b['constructed_agree_skip_all']}/{n - b['real_n']} vs screen {b['constructed_agree_screen']}/{n - b['real_n']}; "
          f"real keeps {b['real_screen_keeps']}, of which expected keep {b['real_screen_keeps_expected_keep']}")
    print("\nDisagreements (outcome or reason):")
    for r in rows:
        if not r["reason_agrees"]:
            print(f"  {r['eval_id']:58} expected {r['expected']}:{','.join(r['expected_reasons']) or '-'}  "
                  f"screen {r['screen_outcome']}:{r['screen_reason']}  [{r['difficulty']}] {r['title'][:50]} | {r['ats_location']}")
    print(f"\nEval proposal (budget {policy.ATTENTION_BUDGET}): items {out['eval_proposal']['items']}")
    print(f"  needs_decision {out['eval_proposal']['needs_decision']}  deferred (over budget, queued) {out['eval_proposal']['deferred']}")
    print("\nAuthorization rule vs JS4's 14 real Claude labels:")
    for x in xcheck:
        print(f"  {x['posting']:48} claude {x['claude']}  screen {x['screen']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
