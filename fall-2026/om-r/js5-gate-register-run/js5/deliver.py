"""The one permitted action: write the approved shortlist for Priya to read.
Local file only. Exclusive create, so one approval delivers once."""
from pathlib import Path

from js5 import policy


def target(outbox, mode, digest):
    d = Path(outbox) / ("rehearsal" if mode == "rehearsal" else "")
    return d / f"delivery_{digest[:12]}.md"


def write(proposal, result, mode, outbox):
    path = target(outbox, mode, result["approved_digest"])
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    if mode == "rehearsal":
        lines += ["> **REHEARSAL** — approved by `claude-code` for a gate rehearsal, not by Om.",
                  "> Not for Priya. Nothing here was applied to, emailed or sent.", ""]
    lines += [f"# Shortlist for Priya Nair ({policy.ACTION})", "",
              f"- approved digest: `{result['approved_digest']}`",
              f"- approval: `{result['approval_id']}` ({mode}); proposal `{proposal['proposal_id']}`",
              f"- proposal built from: `{proposal['scope']['source_run']}`, fetched {proposal['scope']['as_of']}",
              f"- re-verified against: `{(result.get('source') or {}).get('label')}`, fetched {(result.get('source') or {}).get('fetched_at')}"
              + (" (CONSTRUCTED source)" if (result.get('source') or {}).get('constructed') else ""),
              f"- gate decided at {result['now']}: {result['exit']}", ""]
    decisions = result.get("decisions") or {}
    chosen = list(proposal["items"]) + [nd for nd in proposal.get("needs_decision") or []
                                         if decisions.get(f"{nd['board']}:{nd['id']}") == "include"]
    for i, it in enumerate(chosen, 1):
        lines += [f"## {i}. {it['title']}", "", f"- {it['board']} `{it['id']}` — {it['url']}",
                  f"- location (ATS): {it['location']}", f"- flags: {', '.join(it['flags']) or 'none'}", ""]
    if proposal.get("deferred"):
        lines += [f"{len(proposal['deferred'])} more postings are queued for the next review (over the attention budget).", ""]
    with open(path, "x", encoding="utf-8") as f:   # exclusive: never overwrite a delivery
        f.write("\n".join(lines))
    return path
