"""APPROVAL.md sections 2 and 5: the gate.

decide() runs EVERY check and records each one, then returns one exit state by
precedence REFUSE > ESCALATE > DEFER > EXECUTE. It is pure: the caller passes
the proposal, the approval records, the CURRENT source (from
state/current_source.json, never from the proposal: PLAN.md R1), the clock,
the execution mode and the register.

execute() calls decide() and, only on EXECUTE, the one permitted action.
"""
from datetime import datetime, timedelta

from js5 import canon, deliver, policy, proposal as proposal_mod


def _t(s):
    return datetime.fromisoformat(s)


def _owners(register):
    return register.get("owners") or register["approvers"].get("live", [])


def _select_approval(records, proposal, mode):
    mine = [r for r in records if r.get("kind") == "approve" and r.get("proposal_id") == proposal.get("proposal_id")]
    same = [r for r in mine if r.get("mode") == mode]
    return (same[-1] if same else None), mine


def _valid_revocations(records, a, register):
    out = []
    for r in records:
        if r.get("kind") != "revoke" or r.get("approval_id") != a["approval_id"]:
            continue
        if r.get("by") in _owners(register) or (r.get("by") == a["approver"] and a["mode"] == "rehearsal"):
            out.append(r)
    return out


def check_approval(proposal, records, now, mode, register, checks):
    """The parts of the predicate that concern the approval record itself."""
    a, mine = _select_approval(records, proposal, mode)
    other = sorted({r["mode"] for r in mine} - {mode})
    checks.append(_c("approval_exists", a is not None, "REFUSE",
                     f"approval {a['approval_id']} by {a['approver']} ({mode})" if a else
                     f"no {mode} approval for {proposal.get('proposal_id')}" + (f"; approvals exist only for mode(s) {other}, which never count for {mode}" if other else "")))
    if a is None:
        for n in ("approver_allowed", "not_revoked", "not_expired"):
            checks.append(_c(n, None, "REFUSE", "not run: no approval"))
        return None
    allowed = register["approvers"].get(mode, [])
    checks.append(_c("approver_allowed", a["approver"] in allowed, "REFUSE",
                     f"{a['approver']!r} for mode {mode!r}; register allows {allowed}"))
    revs = _valid_revocations(records, a, register)
    checks.append(_c("not_revoked", not revs, "REFUSE",
                     f"revoked by {revs[-1]['by']} at {revs[-1]['at']}" if revs else "no valid revocation"))
    approved_at, a_exp, p_exp = _t(a["approved_at"]), _t(a["expires_at"]), _t(proposal["expires_at"])
    window = a_exp - approved_at
    problems = []
    if now >= a_exp:
        problems.append(f"approval expired {a['expires_at']}")
    if now >= p_exp:
        problems.append(f"proposal expired {proposal['expires_at']}")
    if window > timedelta(hours=policy.APPROVAL_MAX_HOURS) or window <= timedelta(0):
        problems.append(f"approval window {window} is not within (0, {policy.APPROVAL_MAX_HOURS} h]: malformed")
    if approved_at > now:
        problems.append(f"approved_at {a['approved_at']} is in the future")
    if approved_at < _t(proposal["created_at"]):
        problems.append(f"approved_at {a['approved_at']} precedes the proposal's created_at {proposal['created_at']}")
    checks.append(_c("not_expired", not problems, "REFUSE", "; ".join(problems) or f"valid until {min(a_exp, p_exp).isoformat()}"))
    return a


def bind_to_content(proposal, a, source):
    """The fingerprint check (APPROVAL.md section 2, item 5). Recompute from the
    CURRENT source; never trust a stored digest; AND require that the proposal
    as presented is the one approved: an edited proposal file whose source is
    unchanged would otherwise pass and its edited text be delivered
    (FRICTIONAL.md entry 5)."""
    rebuilt, missing = proposal_mod.rebuild(proposal, source)
    recomputed = canon.proposal_digest(rebuilt)
    presented = canon.proposal_digest(proposal)
    approved = a["digest"] if a else None
    before, after = canon.item_digests(proposal), canon.item_digests(rebuilt)
    changed = sorted(k for k in before if k in after and before[k] != after[k])
    changed += sorted(k for k in after if k not in before)
    detail = (f"approved {approved} | recomputed from current source {recomputed} | proposal as presented {presented}"
              + (f" | items that differ from the proposal: {changed}" if changed else "")
              + (f" | missing: {missing}" if missing else ""))
    return {"ok": approved is not None and recomputed == approved == presented, "detail": detail,
            "recomputed": recomputed, "changed": changed, "missing": missing, "verified": rebuilt}


def decide(proposal, records, source, now, mode, register, paused=False, binding=bind_to_content):
    checks = []
    act = proposal.get("action")
    checks.append(_c("action", act == policy.ACTION, "REFUSE",
                     f"{act}: the one permitted action" if act == policy.ACTION else
                     f"never-list: {act!r} is never permitted" if act in policy.NEVER_LIST else
                     f"{act!r} is not a permitted action (only {policy.ACTION})"))
    a = check_approval(proposal, records, now, mode, register, checks)

    b = binding(proposal, a, source)
    rebuilt, missing, recomputed, changed = b["verified"], b["missing"], b["recomputed"], b["changed"]
    approved = a["digest"] if a else None
    checks.append(_c("digest", a is not None and b["ok"], "REFUSE", b["detail"]))
    checks.append(_c("items_present", not missing, "REFUSE",
                     f"gone from current source {source['label']}: {missing}" if missing else "all listed postings present"))
    sc = proposal.get("scope") or {}
    lacking = sorted(set(sc.get("boards") or []) - set(source["boards"]))
    older = _t(source["fetched_at"]) < _t(sc["as_of"]) if sc.get("as_of") else True
    checks.append(_c("scope", not lacking and not older, "REFUSE",
                     "; ".join(filter(None, [f"current source lacks boards {lacking}" if lacking else "",
                                             f"current source fetched {source['fetched_at']} is older than proposal as_of {sc.get('as_of')}" if older else ""]))
                     or f"boards {sc.get('boards')} covered; source {source['fetched_at']} >= as_of {sc.get('as_of')}"))
    listed = (proposal.get("items") or []) + (proposal.get("needs_decision") or [])
    fake = [canon.key(i) for i in listed if i["board"] == policy.CONSTRUCTED_BOARD]
    if source.get("constructed"):
        fake.append(f"source {source['label']} is CONSTRUCTED")
    checks.append(_c("real_postings_for_live", mode != "live" or not fake, "REFUSE",
                     f"CONSTRUCTED content cannot be delivered live: {fake}" if (mode == "live" and fake) else
                     ("no CONSTRUCTED postings or source" if not fake else f"{mode}: CONSTRUCTED allowed ({fake})")))
    decisions = (a or {}).get("decisions") or {}
    undecided = [nd for nd in proposal.get("needs_decision") or [] if decisions.get(canon.key(nd)) not in ("include", "exclude")]
    checks.append(_c("decisions", not undecided, "ESCALATE",
                     " | ".join(f"Om must decide {canon.key(nd)} ({nd['title']}): \"{nd.get('sentence')}\"" for nd in undecided)
                     or "every needs_decision posting decided"))
    checks.append(_c("not_paused", not paused, "DEFER", "owner pause file state/PAUSED exists" if paused else "not paused"))
    age = now - _t(source["fetched_at"])
    fresh = age <= timedelta(hours=policy.FRESHNESS_HOURS)
    checks.append(_c("fresh", fresh, "DEFER",
                     f"current source {source['label']} fetched {age.total_seconds() / 3600:.1f} h ago"
                     + ("" if fresh else f" (> {policy.FRESHNESS_HOURS} h): stop and ask a person to authorize a live re-check")))
    r = _result(checks, approved, recomputed, changed, a, mode, now)
    r["source"] = {"label": source["label"], "fetched_at": source["fetched_at"], "constructed": bool(source.get("constructed"))}
    r["verified_proposal"] = rebuilt   # what execute() delivers: re-read from the source, digest-checked
    return r


def _c(name, ok, fail_state, detail):
    return {"name": name, "ok": ok, "fail_state": fail_state, "detail": detail}


def _result(checks, approved, recomputed, changed, a, mode, now):
    exit_state = "EXECUTE"
    for state in policy.PRECEDENCE[:-1]:
        if any(c["ok"] is False and c["fail_state"] == state for c in checks):
            exit_state = state
            break
    if any(c["ok"] is None for c in checks) and exit_state == "EXECUTE":
        exit_state = "REFUSE"
    return {"exit": exit_state, "checks": checks, "approved_digest": approved, "recomputed_digest": recomputed,
            "changed_items": changed, "approval_id": (a or {}).get("approval_id"),
            "decisions": (a or {}).get("decisions"), "mode": mode, "now": now.isoformat()}


def execute(proposal, records, source, now, mode, register, outbox, paused=False, decide_fn=None):
    r = (decide_fn or decide)(proposal, records, source, now=now, mode=mode, register=register, paused=paused)
    if r["exit"] != "EXECUTE":
        return r, None
    path = deliver.target(outbox, mode, r["approved_digest"])
    if path.exists():
        r["checks"].append(_c("not_already_delivered", False, "REFUSE", f"{path} exists: one approval delivers once"))
        r["exit"] = "REFUSE"
        return r, None
    return r, deliver.write(r.get("verified_proposal") or proposal, r, mode, outbox)


def format_result(r):
    lines = [f"GATE EXIT: {r['exit']}  (mode {r['mode']}, now {r['now']})"]
    for c in r["checks"]:
        mark = "ok  " if c["ok"] else ("--  " if c["ok"] is None else f"FAIL->{c['fail_state']}")
        lines.append(f"  [{mark:12}] {c['name']:24} {c['detail']}")
    return "\n".join(lines)
