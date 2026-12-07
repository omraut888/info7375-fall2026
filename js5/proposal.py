"""PLAN.md section 4 / APPROVAL.md sections 1 and 7: build a proposal from
screened postings, and rebuild its content from a (possibly newer) source.

build() and rebuild() share _item(), so the gate's recomputation is the same
function the approver's digest came from.
"""
from datetime import datetime, timedelta

from js5 import canon, deps, policy, screen

_checks = deps.js4("checks")


class EmptyProposal(ValueError):
    pass


def _item(posting, result):
    text = " ".join(t for f, t in _checks.segments(posting) if f != "title")
    it = {"board": posting["board"], "id": posting["id"], "url": posting.get("url"),
          "title": canon.norm_text(dict(_checks.segments(posting))["title"]),
          "location": (posting.get("meta") or {}).get("location"),
          "text": canon.norm_text(text), "flags": sorted(result["flags"])}
    if result["outcome"] == "needs_decision":
        it["sentence"] = canon.norm_text(result["sentence"])
    return it


def build(candidates, source, now, queue=None):
    seen, results = set(), []
    for p in candidates:
        k = screen.key(p)
        if k not in seen:
            seen.add(k)
            results.append(screen_result := screen.screen_one(p, source))
            screen_result["_posting"] = source["postings"].get(k)
    pool = [r for r in results if r["outcome"] in ("keep", "needs_decision")]
    skipped = [{"board": r["board"], "id": r["id"], "reason": r["reason"]} for r in results if r["outcome"] == "skip"]
    if not pool:
        raise EmptyProposal(f"nothing to propose: {len(skipped)} screened, all skipped")
    qorder = {f"{q['board']}:{q['id']}": i for i, q in enumerate(queue or [])}
    pool.sort(key=lambda r: (0, qorder[screen.key(r)]) if screen.key(r) in qorder
              else (1, -(r["skill_words"] or 0), r["board"], str(r["id"])))
    shown, over = pool[:policy.ATTENTION_BUDGET], pool[policy.ATTENTION_BUDGET:]
    fetched = datetime.fromisoformat(source["fetched_at"])
    p = {
        "action": policy.ACTION,
        "scope": {"boards": list(source["boards"]), "source_run": source["label"], "as_of": source["fetched_at"]},
        "expires_at": (now + timedelta(hours=policy.PROPOSAL_TTL_HOURS)).isoformat(),
        "items": [_item(r["_posting"], r) for r in shown if r["outcome"] == "keep"],
        "needs_decision": [_item(r["_posting"], r) for r in shown if r["outcome"] == "needs_decision"],
        "deferred": [{"board": r["board"], "id": r["id"], "reason": "over_budget"} for r in over],
        "skipped": skipped,
        "created_at": now.isoformat(),
        "source_age_hours": round((now - fetched).total_seconds() / 3600, 2),
    }
    p["digest"] = canon.proposal_digest(p)
    p["proposal_id"] = f"p-{now.strftime('%Y%m%dT%H%M%SZ')}-{p['digest'][:8]}"
    return p


def rebuild(proposal, source):
    """Re-derive every listed posting from `source`. -> (rebuilt copy, [missing keys])."""
    out = {k: v for k, v in proposal.items()}
    missing = []
    for field in ("items", "needs_decision"):
        rebuilt = []
        for it in proposal.get(field) or []:
            k = canon.key(it)
            cur = source["postings"].get(k)
            if cur is None:
                missing.append(k)
                continue
            rebuilt.append(_item(cur, screen.screen_one(cur, source)))
        out[field] = rebuilt
    return out, missing
