"""JS5 command line. Every gate decision is appended to state/gate_log.jsonl.

    python3 -B -m js5.cli propose                                   # screen the current source, write a proposal
    python3 -B -m js5.cli show <proposal_id>                        # print it for review
    python3 -B -m js5.cli approve <proposal_id> --digest <sha256> --as om --mode live [--decide board:id=include]
    python3 -B -m js5.cli revoke <approval_id> --by om
    python3 -B -m js5.cli gate <proposal_id> --mode live            # decide only (dry run)
    python3 -B -m js5.cli execute <proposal_id> --mode live         # decide, and deliver only on EXECUTE
        (gate/execute --source <pointer.json> re-verifies against another source, e.g. a re-check)
    python3 -B -m js5.cli pause --by om | unpause --by om

--now <iso> overrides the clock on propose, rehearsal approve, revoke, gate (dry run) and pause, for tests
and the recorded trigger. `execute` and `approve --mode live` have no --now: the path that acts, and Om's
approval, use the real clock (audit note R1: a backdated clock let a live EXECUTE through on stale data).
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from js5 import approvals, canon, gate, proposal, source

DEFAULT_ROOT = Path(__file__).resolve().parent.parent


class Paths:
    def __init__(self, root):
        self.root = Path(root)
        self.state = self.root / "state"
        self.proposals = self.state / "proposals"
        self.approvals = self.state / "approvals.jsonl"
        self.gate_log = self.state / "gate_log.jsonl"
        self.queue = self.state / "queue.json"
        self.paused = self.state / "PAUSED"
        self.current = self.state / "current_source.json"
        self.outbox = self.root / "outbox"
        self.register = self.root / "register.json"


def _now(s):
    if not s:
        return datetime.now(timezone.utc).replace(microsecond=0)
    t = datetime.fromisoformat(s)
    if t.tzinfo is None:
        raise SystemExit(f"--now {s!r} has no timezone offset; give one, e.g. +00:00")
    return t


def _register(P):
    return json.loads(P.register.read_text())


def _load_proposal(P, pid):
    return json.loads((P.proposals / f"{pid}.json").read_text())


def cmd_propose(P, a):
    src = source.load_pointer(P.current)
    queue = json.loads(P.queue.read_text()) if P.queue.exists() else []
    now = _now(a.now)
    p = proposal.build(list(src["postings"].values()), src, now=now, queue=queue)
    P.proposals.mkdir(parents=True, exist_ok=True)
    (P.proposals / f"{p['proposal_id']}.json").write_text(json.dumps(p, indent=1, ensure_ascii=False) + "\n")
    P.queue.write_text(json.dumps(p["deferred"], indent=1) + "\n")
    (P.state / "last_proposal.json").write_text(json.dumps({"proposal_id": p["proposal_id"]}) + "\n")
    from collections import Counter
    print(f"proposal {p['proposal_id']}  ({len(src['postings'])} postings screened from {src['label']})")
    print(f"  digest (approve THIS): {p['digest']}")
    print(f"  items {len(p['items'])}, needs_decision {len(p['needs_decision'])}, deferred {len(p['deferred'])}, skipped {len(p['skipped'])}")
    print(f"  skipped by reason: {dict(Counter(s['reason'].split(':')[0] if s['reason'].startswith('filter') else s['reason'] for s in p['skipped']))}")
    print(f"  source fetched {src['fetched_at']}  -> {p['source_age_hours']} h old at proposal time; expires {p['expires_at']}")
    for it in p["items"] + p["needs_decision"]:
        print(f"  - {it['board']}:{it['id']}  {it['title']}  | {it['location']} | {', '.join(it['flags'])}"
              + (f"\n      NEEDS DECISION: \"{it['sentence']}\"" if "sentence" in it else ""))
    return 0


def cmd_show(P, a):
    p = _load_proposal(P, a.proposal_id)
    print(json.dumps(p, indent=1, ensure_ascii=False))
    return 0


def cmd_approve(P, a):
    p = _load_proposal(P, a.proposal_id)
    shown = canon.proposal_digest(p)
    if a.digest != shown:
        print(f"REFUSED TO RECORD: --digest {a.digest} does not match this proposal's content ({shown}). "
              f"Approve only the digest you were shown.")
        return 2
    if a.now and a.mode == "live":
        print("REFUSED TO RECORD: --now is not accepted for a live approval; it is dated by the real clock.")
        return 2
    decisions = dict(d.split("=", 1) for d in a.decide or [])
    rec = approvals.approve(P.approvals, a.proposal_id, a.digest, approver=getattr(a, "as"), mode=a.mode,
                            now=_now(a.now), hours=a.hours, decisions=decisions, note=a.note)
    print(json.dumps(rec, indent=1))
    return 0


def cmd_revoke(P, a):
    print(json.dumps(approvals.revoke(P.approvals, a.approval_id, by=a.by, now=_now(a.now), note=a.note), indent=1))
    return 0


def _decide_or_execute(P, a, do_execute):
    p = _load_proposal(P, a.proposal_id)
    src = source.load_pointer(Path(a.source) if a.source else P.current)
    kw = dict(now=_now(getattr(a, "now", None)), mode=a.mode, register=_register(P), paused=P.paused.exists())
    recs = approvals.load(P.approvals)
    if do_execute:
        r, path = gate.execute(p, recs, src, outbox=P.outbox, **kw)
    else:
        r, path = gate.decide(p, recs, src, **kw), None
    r.pop("verified_proposal", None)
    print(gate.format_result(r))
    print(f"  delivered: {path}" if path else "  delivered: nothing")
    P.state.mkdir(parents=True, exist_ok=True)
    with open(P.gate_log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"command": "execute" if do_execute else "gate", "proposal_id": a.proposal_id,
                            "source": src["label"], "delivered": str(path) if path else None, **r},
                           ensure_ascii=False, sort_keys=True) + "\n")
    return {"EXECUTE": 0, "REFUSE": 3, "ESCALATE": 4, "DEFER": 5}[r["exit"]]


def cmd_pause(P, a, on):
    if a.by not in _register(P).get("may_pause", []):
        print(f"REFUSED: {a.by!r} may not {'pause' if on else 'unpause'} (register may_pause)")
        return 2
    if on:
        P.state.mkdir(parents=True, exist_ok=True)
        P.paused.write_text(json.dumps({"by": a.by, "at": _now(a.now).isoformat()}) + "\n")
    elif P.paused.exists():
        P.paused.unlink()
    print(("paused" if on else "unpaused") + f" by {a.by}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("propose"); s.add_argument("--now")
    s = sub.add_parser("show"); s.add_argument("proposal_id")
    s = sub.add_parser("approve"); s.add_argument("proposal_id"); s.add_argument("--digest", required=True)
    s.add_argument("--as", required=True); s.add_argument("--mode", required=True, choices=["live", "rehearsal"])
    s.add_argument("--decide", action="append"); s.add_argument("--hours", type=float, default=24)
    s.add_argument("--note"); s.add_argument("--now")
    s = sub.add_parser("revoke"); s.add_argument("approval_id"); s.add_argument("--by", required=True)
    s.add_argument("--note"); s.add_argument("--now")
    for name in ("gate", "execute"):
        s = sub.add_parser(name); s.add_argument("proposal_id"); s.add_argument("--mode", required=True, choices=["live", "rehearsal"])
        if name == "gate":
            s.add_argument("--now")
        s.add_argument("--source", help="a source pointer file other than state/current_source.json")
    for name in ("pause", "unpause"):
        s = sub.add_parser(name); s.add_argument("--by", required=True); s.add_argument("--now")
    a = ap.parse_args(argv)
    P = Paths(a.root)
    return {"propose": cmd_propose, "show": cmd_show, "approve": cmd_approve, "revoke": cmd_revoke,
            "gate": lambda P, a: _decide_or_execute(P, a, False), "execute": lambda P, a: _decide_or_execute(P, a, True),
            "pause": lambda P, a: cmd_pause(P, a, True), "unpause": lambda P, a: cmd_pause(P, a, False)}[a.cmd](P, a)


if __name__ == "__main__":
    sys.exit(main())
