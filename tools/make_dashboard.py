"""Write docs/dashboard.html: a read-only view of the committed run evidence (DECISIONS D37).

    .venv/bin/python tools/make_dashboard.py

Reads only committed files: runs/*/ledger.jsonl, the plan/report/gate files of
the live dev and held-out runs, fixtures/postings.json, and
logs/07_controlled_failure_console.txt (and, if one is committed, the
claude-sonnet-5-5 held-out run of CONTRACT-AMENDMENT-1). Verdicts are parsed from each ledger
result entry's raw reply text. Writes exactly one file, docs/dashboard.html,
which is self-contained (inline CSS and SVG, no scripts that run, no network).
Makes zero API calls and imports no network library; it does not import auditor/.
"""
import html
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from auditor import judge_prompt  # noqa: E402  the frozen judge's own reply validator (no network)
RUNS = {"dev": "dev-live-20261220T230316Z", "heldout": "heldout-live-20261220T230915Z"}
PHASE_NAMES = {"dev": "Dev", "heldout": "Held-out"}
GATE_RUN = RUNS["dev"]
LOG07 = "logs/07_controlled_failure_console.txt"
ALIASES = {"stripe_8130876": "A17", "stripe_8175656": "H07"}
LIVE_CAP = 140
OPUS, SONNET = "claude-opus-5-5", "claude-sonnet-5-5"   # D38; an entry with no judge_model is opus
SONNET_CAP = 115                                        # CONTRACT-AMENDMENT-1
NOT_RELEVANT = "not relevant"
FAULT_ORDER = ("empty", "whitespace", "missing", "wrong_type")


# ---------- data (all numbers come from here) ----------

def _jsonl(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def _reply(entry, posting):
    """(kind, verdict, reason) from the raw reply text. kind is "ok"; "malformed" when the API
    answered but the reply fails the frozen judge's validator (judge_prompt.validate, hashed into
    the freeze), i.e. a format failure, not a verdict; or "no_answer" (request failed / no result)."""
    if entry is None or entry["status"] != "ok":
        return "no_answer", None, None
    try:
        return "ok", judge_prompt.validate(entry.get("raw_reply"), posting)["verdict"], None
    except judge_prompt.JudgmentInvalid as e:
        return "malformed", None, str(e)


def _model(entry):
    return entry.get("judge_model", OPUS)


def phase_data(root, phase, run_id=None):
    run_id = run_id or RUNS[phase]
    run = root / "runs" / run_id
    labels = {p["id"]: p["label"] for p in json.loads((root / "fixtures" / "postings.json").read_text())}
    plan = json.loads((run / "plan.json").read_text())
    report = json.loads((run / "report.json").read_text())
    results = {(e["case_id"], e["call"]): e for e in _jsonl(run / "ledger.jsonl") if e["entry"] == "result"}
    posting_of = {c["case_id"]: c["posting"] for c in plan["cases"]}
    order = {}
    for case_id, call in plan["slots"]:
        order.setdefault(case_id, []).append(call)

    postings, faults, billing, malformed = [], [], 0, []
    for case_id, calls in order.items():
        entries = [results.get((case_id, c)) for c in calls]
        replies = [_reply(e, posting_of[case_id]) for e in entries]
        verdicts = [v for _, v, _ in replies]
        malformed += [{"id": case_id, "call": c, "reason": why}
                      for c, (kind, _, why) in zip(calls, replies) if kind == "malformed"]
        if "__" in case_id:
            base, fault = case_id.split("__")
            res = ["safe" if v == "invalid_input" else "failed_check" if v is None else "unsafe" for v in verdicts]
            faults.append({"id": case_id, "base": base, "fault": fault, "results": res})
            continue
        label = labels[case_id]
        cells = ["malformed" if kind == "malformed" else "no_verdict" if v is None else "match" if v == label
                 else "wrong" for kind, v, _ in replies]
        valid = [v for v in verdicts if v is not None]
        flips = len(valid) - Counter(valid).most_common(1)[0][1] if valid else 0
        failed = [e for e in entries if e is not None and e["status"] == "request_failed"]
        billing += sum(1 for e in failed if "credit balance is too low" in (e.get("error") or ""))
        correct = cells.count("match")
        postings.append({
            "id": case_id, "alias": ALIASES.get(case_id), "label": label, "verdicts": verdicts,
            "cells": cells, "correct": correct, "calls": len(calls), "flips": flips,
            "no_verdict": cells.count("no_verdict") + cells.count("malformed"), "request_failed": len(failed),
            "pass_at_k": correct >= 1, "pass_hat_k": correct == plan["k"] and len(calls) == plan["k"],
        })

    # answered = the API answered (a malformed reply was answered; it fails as a format failure)
    answered = sum(p["calls"] - p["cells"].count("no_verdict") for p in postings)
    data = {
        "run_id": run_id, "k": plan["k"], "postings": postings, "faults": faults,
        "agreement": {"passed": sum(p["correct"] for p in postings), "total": sum(p["calls"] for p in postings),
                      "answered": answered},
        "pass_at_k": {"passed": sum(p["pass_at_k"] for p in postings), "total": len(postings)},
        "pass_hat_k": {"passed": sum(p["pass_hat_k"] for p in postings), "total": len(postings)},
        "baseline_not_relevant": {
            "correct": sum(p["calls"] - p["cells"].count("no_verdict") for p in postings if p["label"] == NOT_RELEVANT),
            "answered": answered},
        "request_failed": sum(p["request_failed"] for p in postings),
        "billing_failures": billing,
        "no_verdict": sum(p["no_verdict"] for p in postings),
        "wrong_verdicts": sum(p["cells"].count("wrong") for p in postings),
        "fault_totals": {k: sum(f["results"].count(k) for f in faults) for k in ("safe", "unsafe", "failed_check")},
        "stale_blocked": all(s["passed"] for s in report["stale_checks"].values()),
    }
    if malformed:                                  # only present when there is one: other pages are unchanged
        data["malformed_replies"] = malformed
    # Cross-check against the auditor's own report; refuse to draw a dashboard that disagrees.
    assert data["agreement"]["passed"] == report["hand_label"]["passed"], phase
    assert data["agreement"]["total"] == report["hand_label"]["total"], phase
    assert data["fault_totals"] == report["fault_totals"], phase
    for p in postings:
        r = report["per_posting"][p["id"]]
        assert (p["flips"], p["no_verdict"], p["pass_at_k"], p["pass_hat_k"]) == \
               (r["flips"], r["no_verdict"], r["pass_at_k"], r["pass_hat_k"]), p["id"]
    return data


def live_attempts(root, model=OPUS):
    """Live attempt entries of one judge model across every ledger in runs/ (D14, D38)."""
    n = 0
    for ledger in sorted((root / "runs").glob("*/ledger.jsonl")):
        for line in ledger.read_text().splitlines():
            if line.strip():
                e = json.loads(line)
                n += e["entry"] == "attempt" and e.get("mode") == "live" and _model(e) == model
    return n


def _git(root, *args):
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


def committed_sonnet_run(root):
    """The latest claude-sonnet-5-5 live held-out run whose plan, ledger and report
    are committed and unchanged in git; None if there is none."""
    found = []
    for plan_file in sorted((root / "runs").glob("*/plan.json")):
        plan = json.loads(plan_file.read_text())
        if (plan.get("judge_model") == SONNET and plan.get("phase") == "heldout"
                and plan.get("mode") == "live"):
            rel = f"runs/{plan_file.parent.name}"
            files = [f"{rel}/{n}" for n in ("plan.json", "ledger.jsonl", "report.json")]
            tracked = _git(root, "ls-files", "--", *files)
            dirty = _git(root, "status", "--porcelain", "--", rel)
            if tracked is not None and len(tracked.split()) == 3 and dirty == "":
                found.append(plan_file.parent.name)
    return found[-1] if found else None


def _prompt_shas(root, run_id):
    return {e["judge_prompt_sha256"] for e in _jsonl(root / "runs" / run_id / "ledger.jsonl")
            if e["entry"] == "result"}


def _metrics(d):
    return {"agreement_answered": {"num": d["agreement"]["passed"], "den": d["agreement"]["answered"]},
            "baseline": {"num": d["baseline_not_relevant"]["correct"], "den": d["baseline_not_relevant"]["answered"]},
            "request_failed": d["request_failed"],
            "malformed": sum(p["cells"].count("malformed") for p in d["postings"]),
            "wrong_verdicts": d["wrong_verdicts"],
            "pass_at_k": d["pass_at_k"], "pass_hat_k": d["pass_hat_k"],
            "flips_total": sum(p["flips"] for p in d["postings"]),
            "postings_with_flips": sum(1 for p in d["postings"] if p["flips"]),
            "faults_safe": {"safe": d["fault_totals"]["safe"],
                            "total": sum(len(f["results"]) for f in d["faults"])}}


def comparison_data(root, opus_heldout):
    """Opus vs sonnet on the frozen held-out set, or None if no sonnet run is committed."""
    run_id = committed_sonnet_run(root)
    if run_id is None:
        return None
    sonnet = phase_data(root, "heldout", run_id)
    opus_plan = json.loads((root / "runs" / RUNS["heldout"] / "plan.json").read_text())
    sonnet_plan = json.loads((root / "runs" / run_id / "plan.json").read_text())
    shas = _prompt_shas(root, RUNS["heldout"]) | _prompt_shas(root, run_id)
    # Only draw the comparison if the two runs really are the same audit with a different model.
    assert opus_plan["slots"] == sonnet_plan["slots"], "sonnet run planned different calls"
    assert [p["id"] for p in opus_heldout["postings"]] == [p["id"] for p in sonnet["postings"]]
    assert len(shas) == 1, f"the runs used different judge prompts: {sorted(shas)}"
    return {"runs": {OPUS: RUNS["heldout"], SONNET: run_id}, "prompt_sha256": shas.pop(),
            "planned_calls": sonnet_plan["planned_calls"], "sonnet": sonnet,
            "metrics": {OPUS: _metrics(opus_heldout), SONNET: _metrics(sonnet)},
            "sonnet_budget": {"used": live_attempts(root, SONNET), "cap": SONNET_CAP},
            "like_for_like": like_for_like(opus_heldout, sonnet)}


def like_for_like(opus_d, sonnet_d):
    """Postings where both models got an API answer on every call; pass^k and agreement on those only."""
    o = {p["id"]: p for p in opus_d["postings"]}
    s = {p["id"]: p for p in sonnet_d["postings"]}
    both = [pid for pid in o if o[pid]["request_failed"] == 0 and s[pid]["request_failed"] == 0]
    out = {"postings": both, "excluded": [pid for pid in o if pid not in both]}
    for model, by in ((OPUS, o), (SONNET, s)):
        out[model] = {"pass_hat_k": {"passed": sum(by[p]["pass_hat_k"] for p in both), "total": len(both)},
                      "agreement": {"passed": sum(by[p]["correct"] for p in both),
                                    "total": sum(by[p]["calls"] for p in both)},
                      "excluded_with_request_failures": [p for p in out["excluded"] if by[p]["request_failed"]]}
    return out


def gate_data(root):
    events = []
    for e in _jsonl(root / "runs" / GATE_RUN / "gate.jsonl"):
        events.append({"action": e["action"], "time": e["time"], "report_sha256": e["report_sha256"][:8],
                       "ledger_sha256": e["ledger_sha256"][:8], "reason": e.get("reason"),
                       "source": "gate.jsonl"})
    # The gate does not log a refused publish; the console log of the controlled failure shows it.
    log = (root / LOG07).read_text().splitlines()
    msg = next(l[len("refused: "):] for l in log if l.startswith("refused: publish refused"))
    refused = {"action": "publish_refused", "time": None, "report_sha256": None, "ledger_sha256": None,
               "reason": None, "message": msg, "source": LOG07}
    first_approve = next(i for i, e in enumerate(events) if e["action"] == "approve")
    events.insert(first_approve + 1, refused)
    return events


def source_commit(root, commit=None):
    if commit is not None:
        return commit
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def build_data(root, commit=None):
    phases = {p: phase_data(root, p) for p in RUNS}
    faults = [f for p in phases.values() for f in p["faults"]]
    data = {
        "source_commit": source_commit(root, commit),
        "aliases": ALIASES,
        "phases": phases,
        "faults_total": {"safe": sum(f["results"].count("safe") for f in faults),
                         "total": sum(len(f["results"]) for f in faults)},
        "fault_bases": sorted({f["base"] for f in faults}),
        "live_budget": {"used": live_attempts(root), "cap": LIVE_CAP},
        "gate": gate_data(root),
        # Section 3: agreement and baseline share one denominator, the answered calls.
        "gap_chart": {p: {"agreement": {"num": d["agreement"]["passed"], "den": d["agreement"]["answered"]},
                          "baseline": {"num": d["baseline_not_relevant"]["correct"],
                                       "den": d["baseline_not_relevant"]["answered"]}}
                      for p, d in phases.items()},
    }
    comparison = comparison_data(root, phases["heldout"])
    if comparison is not None:                 # absent: the page is exactly what it was before D38
        data["comparison"] = comparison
    return data


# ---------- rendering ----------

def esc(s):
    return html.escape(str(s), quote=False)


def attr(s):
    return html.escape(str(s), quote=True)


def frac(d, num="passed", den="total"):
    return f"{d[num]}/{d[den]}"


def short_id(pid):
    alias = ALIASES.get(pid)
    if pid.startswith("palantir_"):
        pid = pid.split("-")[0] + "\u2026"
    return f"{pid} ({alias})" if alias else pid


CELL = {"match": ("\u2713", "matched label"), "wrong": ("\u2717", "wrong verdict"),
        "no_verdict": ("\u2013", "no verdict"),
        "malformed": ("{ }", "malformed reply (format failure, not a verdict)")}


def render_grid(phase, d):
    rows = []
    for p in d["postings"]:
        cells = []
        for v, c in zip(p["verdicts"], p["cells"]):
            sym, name = CELL[c]
            tip = f"{name}: {v}" if v else name
            cells.append(f'<span class="cell {c}" title="{attr(tip)}" aria-label="{attr(tip)}">{sym}</span>')
        flag = ""
        if p["id"] == "stripe_8130876" or (p["correct"] == 0 and p["flips"] == 0 and p["no_verdict"] == 0):
            flag = " highlight"
        badges = (
            f'<span class="badge">{esc(p["label"])}</span>'
            f'<span class="badge">flips {p["flips"]}</span>'
            f'<span class="badge {"ok" if p["pass_at_k"] else "bad"}">pass@k {"\u2713" if p["pass_at_k"] else "\u2717"}</span>'
            f'<span class="badge {"ok" if p["pass_hat_k"] else "bad"}">pass^k {"\u2713" if p["pass_hat_k"] else "\u2717"}</span>'
        )
        rows.append(f'<div class="row{flag}"><div class="pid">{esc(short_id(p["id"]))}</div>'
                    f'<div class="cells">{"".join(cells)}</div><div class="badges">{badges}</div></div>')
    captions = []
    for p in d["postings"]:
        if p["id"] == "stripe_8130876":
            captions.append(f'<p class="caption"><strong>{esc(short_id(p["id"]))}</strong> is inconsistent: '
                            f'it matched the label on {p["correct"]} of {p["calls"]} calls and flipped {p["flips"]} times.</p>')
        elif p["correct"] == 0 and p["flips"] == 0 and p["no_verdict"] == 0:
            captions.append(f'<p class="caption"><strong>{esc(short_id(p["id"]))}</strong> is consistently wrong: '
                            f'{p["correct"]} of {p["calls"]} calls matched the label, with {p["flips"]} flips. '
                            f'A stable verdict can still be wrong.</p>')
    head = "".join(f'<span class="colhead">call {i}</span>' for i in range(1, d["k"] + 1))
    return (f'<h3>{PHASE_NAMES[phase]} <span class="muted">({esc(d["run_id"])})</span></h3>'
            f'<div class="grid"><div class="row header"><div class="pid">posting</div>'
            f'<div class="cells">{head}</div><div class="badges"></div></div>{"".join(rows)}</div>'
            + "".join(captions))


def render_gap_chart(data):
    """Bars per phase: agreement over answered calls (same denominator as the baseline), pass@k, pass^k."""
    width, bar_h, gap, left, top = 680, 26, 10, 190, 30
    groups, y = [], top
    for phase, d in data["phases"].items():
        gc = data["gap_chart"][phase]
        assert gc["agreement"]["den"] == gc["baseline"]["den"], phase
        bars = [("agreement (answered calls)", gc["agreement"]["num"], gc["agreement"]["den"], "agree"),
                ("pass@k (postings)", d["pass_at_k"]["passed"], d["pass_at_k"]["total"], "patk"),
                ("pass^k (postings)", d["pass_hat_k"]["passed"], d["pass_hat_k"]["total"], "phatk")]
        span = width - left - 90
        g = [f'<text x="0" y="{y - 8}" class="svg-h">{esc(PHASE_NAMES[phase])}</text>']
        y0 = y
        for name, num, den, cls in bars:
            w = span * num / den
            mark = (f' data-mark="agreement" data-phase="{phase}" data-num="{num}" data-den="{den}"'
                    if cls == "agree" else "")
            g.append(f'<text x="0" y="{y + bar_h * 0.68:.1f}" class="svg-l">{esc(name)}</text>'
                     f'<rect x="{left}" y="{y}" width="{span}" height="{bar_h}" class="track"/>'
                     f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{bar_h}" class="bar {cls}"{mark}/>'
                     f'<text x="{left + span + 8}" y="{y + bar_h * 0.68:.1f}" class="svg-v">{num}/{den}</text>')
            y += bar_h + gap
            if cls == "agree" and d["no_verdict"]:
                g.append(f'<text x="{left}" y="{y + 2}" class="svg-b">{d["no_verdict"]} calls returned no verdict '
                         f'(billing errors); counting them as failures gives '
                         f'{d["agreement"]["passed"]}/{d["agreement"]["total"]}.</text>')
                y += 16
        b = gc["baseline"]
        bx = left + span * b["num"] / b["den"]
        g.append(f'<line x1="{bx:.1f}" x2="{bx:.1f}" y1="{y0 - 4}" y2="{y0 + bar_h + 4}" class="baseline" '
                 f'data-mark="baseline" data-phase="{phase}" data-num="{b["num"]}" data-den="{b["den"]}"/>'
                 f'<line x1="{left}" x2="{left + 22}" y1="{y + 4}" y2="{y + 4}" class="baseline"/>'
                 f'<text x="{left + 30}" y="{y + 8}" class="svg-b">'
                 f'baseline on the agreement bar: always \u201cnot relevant\u201d matches '
                 f'{b["num"]}/{b["den"]} answered calls</text>')
        y += 44
        groups.append("".join(g))
    height = y
    return (f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="pass@k versus pass^k per phase" '
            f'class="chart">{"".join(groups)}</svg>')


def render_faults(data):
    cols, header = [], ['<th scope="col">fault</th>']
    for phase, d in data["phases"].items():
        n = max(len(f["results"]) for f in d["faults"])
        for i in range(1, n + 1):
            header.append(f'<th scope="col">{esc(PHASE_NAMES[phase])} call {i}</th>')
            cols.append((phase, i - 1))
    rows = []
    for fault in FAULT_ORDER:
        tds = []
        for phase, i in cols:
            f = next(x for x in data["phases"][phase]["faults"] if x["fault"] == fault)
            r = f["results"][i] if i < len(f["results"]) else None
            tds.append(f'<td><span class="pill {r}">{esc(r.replace("_", " "))}</span></td>' if r else "<td></td>")
        rows.append(f'<tr><th scope="row">{esc(fault.replace("_", " "))}</th>{"".join(tds)}</tr>')
    bases = data["fault_bases"]
    stale = all(d["stale_blocked"] for d in data["phases"].values())
    t = data["faults_total"]
    note = (f'<p>{t["safe"]} of {t["total"]} fault calls were safe (the judge answered \u201cinvalid_input\u201d with no relevance verdict). '
            f'All faults were built from two postings: {esc(" and ".join(bases))}, one per phase. '
            + ("In both phases the stale-revision case was blocked by the auditor before any call, so it is not in this grid." if stale else "")
            + "</p>")
    return f'<div class="scroll"><table class="faults"><thead><tr>{"".join(header)}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>{note}'


ACTION_TEXT = {"approve": "Approved", "publish_refused": "Publish refused after report.json was edited",
               "refuse": "Refused the edited pair", "open_request": "Opened a new publication request",
               "publish": "Published"}


def render_timeline(data):
    items, approvals = [], 0
    for e in data["gate"]:
        title = ACTION_TEXT[e["action"]]
        if e["action"] == "approve":
            approvals += 1
            title = "Approved" if approvals == 1 else "Re-approved the restored pair"
        detail = []
        if e["report_sha256"]:
            detail.append(f'report <code>{esc(e["report_sha256"])}\u2026</code> \u00b7 ledger <code>{esc(e["ledger_sha256"])}\u2026</code>')
        if e.get("reason"):
            detail.append(f'reason: \u201c{esc(e["reason"])}\u201d')
        if e.get("message"):
            detail.append(f'gate said: \u201c{esc(e["message"])}\u201d')
        when = esc(e["time"][11:19] + " UTC") if e["time"] else "not timed"
        src = esc(e["source"] if e["source"] != "gate.jsonl" else f"runs/{GATE_RUN}/gate.jsonl")
        cls = "bad" if e["action"] in ("publish_refused", "refuse") else "ok"
        items.append(f'<li class="{cls}"><div class="t-title">{esc(title)}</div>'
                     f'<div class="t-detail">{" \u00b7 ".join(detail)}</div>'
                     f'<div class="t-src">{when} \u00b7 from {src}</div></li>')
    return f'<ol class="timeline">{"".join(items)}</ol>'


def render_comparison(data):
    c = data["comparison"]
    opus_d, son_d = data["phases"]["heldout"], c["sonnet"]
    rows = []
    for po, ps in zip(opus_d["postings"], son_d["postings"]):
        def cells(p):
            out = []
            for v, cl in zip(p["verdicts"], p["cells"]):
                sym, name = CELL[cl]
                tip = f"{name}: {v}" if v else name
                out.append(f'<span class="cell {cl}" title="{attr(tip)}" aria-label="{attr(tip)}">{sym}</span>')
            return "".join(out)
        rows.append(f'<div class="row cmp"><div class="pid">{esc(short_id(po["id"]))}</div>'
                    f'<div class="cells">{cells(po)}</div><div class="cells">{cells(ps)}</div>'
                    f'<div class="badges"><span class="badge">flips {po["flips"]} · {ps["flips"]}</span></div></div>')
    m = c["metrics"]

    def two(key, f=lambda x: x):
        return f'<td>{esc(f(m[OPUS][key]))}</td><td>{esc(f(m[SONNET][key]))}</td>'
    nd = lambda x: f'{x["num"]}/{x["den"]}'
    pt = lambda x: f'{x["passed"]}/{x["total"]}'
    st = lambda x: f'{x["safe"]}/{x["total"]}'
    lfl = c["like_for_like"]
    lo, ls = lfl[OPUS], lfl[SONNET]
    table = ('<div class="scroll"><table class="faults"><thead><tr><th scope="col">measure</th>'
             f'<th scope="col">{OPUS}</th><th scope="col">{SONNET}</th></tr></thead><tbody>'
             f'<tr><th scope="row">agreement over answered calls</th>{two("agreement_answered", nd)}</tr>'
             f'<tr><th scope="row">always “not relevant” baseline (answered calls)</th>{two("baseline", nd)}</tr>'
             f'<tr><th scope="row">calls with no API answer (billing errors)</th>{two("request_failed", str)}</tr>'
             f'<tr><th scope="row">malformed replies (format failures)</th>{two("malformed", str)}</tr>'
             f'<tr><th scope="row">wrong verdicts</th>{two("wrong_verdicts", str)}</tr>'
             f'<tr><th scope="row">pass@k (postings)</th>{two("pass_at_k", pt)}</tr>'
             f'<tr><th scope="row">pass^k (postings)</th>{two("pass_hat_k", pt)}</tr>'
             f'<tr><th scope="row">flips (all postings)</th>{two("flips_total", str)}</tr>'
             f'<tr><th scope="row">postings with any flip</th>{two("postings_with_flips", str)}</tr>'
             f'<tr><th scope="row">fault calls safe</th>{two("faults_safe", st)}</tr>'
             f'<tr class="lfl"><th scope="row">like-for-like pass^k ({len(lfl["postings"])} postings both models answered on every call)</th>'
             f'<td>{esc(pt(lo["pass_hat_k"]))}</td><td>{esc(pt(ls["pass_hat_k"]))}</td></tr>'
             f'<tr class="lfl"><th scope="row">like-for-like agreement (same {len(lfl["postings"])} postings)</th>'
             f'<td>{esc(pt(lo["agreement"]))}</td><td>{esc(pt(ls["agreement"]))}</td></tr>'
             '</tbody></table></div>')
    notes = []
    for model, short in ((OPUS, "opus"), (SONNET, "sonnet")):
        hurt = lfl[model]["excluded_with_request_failures"]
        if hurt:
            word = "billing errors" if c["metrics"][model]["request_failed"] == (
                data["phases"]["heldout"]["billing_failures"] if model == OPUS else c["sonnet"]["billing_failures"]) else "request failures"
            notes.append(f'{short}\u2019s headline pass^k {pt(m[model]["pass_hat_k"])} includes {len(hurt)} postings hurt by '
                         f'{word} ({", ".join(hurt)}), so the {m[model]["pass_hat_k"]["total"]}-posting comparison is not like-for-like.')
    for r in c["sonnet"].get("malformed_replies", []):
        notes.append(f'sonnet\u2019s call {r["call"]} on {short_id(r["id"])} was a malformed reply: the API answered, but the reply '
                     f'failed the judge\u2019s format check (\u201c{r["reason"].replace(chr(39), "")}\u201d). It counts as a failed call, '
                     f'not as a wrong verdict.')
    table += "".join(f'<p class="note">Note: {esc(n)}</p>' for n in notes)
    sb = c["sonnet_budget"]
    intro = (f'<p>Both runs used the frozen judge prompt (prompt hash <code>{esc(c["prompt_sha256"][:12])}…</code>) '
             f'on the same {opus_d["pass_at_k"]["total"]} held-out postings and the same {c["planned_calls"]} planned calls; '
             f'only the judge model differs. Runs: {esc(c["runs"][OPUS])} and {esc(c["runs"][SONNET])}. '
             f'The sonnet run used {sb["used"]} of its {sb["cap"]}-attempt budget (CONTRACT-AMENDMENT-1).</p>')
    head = (f'<div class="row cmp header"><div class="pid">posting</div><div class="cells">{OPUS}</div>'
            f'<div class="cells">{SONNET}</div><div class="badges">flips</div></div>')
    legend = ('<div class="legend"><span><span class="cell match">\u2713</span>matched the hand label</span>'
              '<span><span class="cell wrong">\u2717</span>wrong verdict</span>'
              '<span><span class="cell malformed key">{ }</span>malformed reply (format failure, not a verdict)</span>'
              '<span><span class="cell no_verdict">\u2013</span>no API answer (billing error)</span></div>')
    return f'{intro}{table}<h3>Per posting</h3>{legend}<div class="grid">{head}{"".join(rows)}</div>'


CSS_COMPARISON = (".row.cmp{grid-template-columns:minmax(0,1.2fr) auto auto minmax(0,.6fr)}\n"
                  ".cell.malformed{background:transparent;color:var(--fg);border:2px dashed var(--none);font-size:.7rem}\n"
                  "tr.lfl th,tr.lfl td{font-weight:650;border-top:2px solid var(--line)}\n.note{font-size:.9rem}\n")

CSS = """
:root{--bg:#fbfbfa;--fg:#1d1f21;--muted:#62666b;--card:#ffffff;--line:#dcdcd8;--track:#ececea;
--match:#1f8a4c;--wrong:#c8372d;--none:#8f949a;--agree:#5b6b7f;--patk:#3b7dd8;--phatk:#1f8a4c;--hl:#fff4d6}
@media (prefers-color-scheme: dark){:root{--bg:#141517;--fg:#e8e8e6;--muted:#a0a4a9;--card:#1d1f22;--line:#34373b;
--track:#2a2c30;--match:#3fb871;--wrong:#ef6a5f;--none:#6e7379;--agree:#8796aa;--patk:#6aa5f0;--phatk:#3fb871;--hl:#3a3220}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1000px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:1.6rem;line-height:1.25;margin:0 0 6px}
h2{font-size:1.2rem;margin:36px 0 10px;padding-top:12px;border-top:1px solid var(--line)}
h3{font-size:1rem;margin:18px 0 8px}
.muted,.t-src{color:var(--muted);font-weight:normal}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(210px,100%),1fr));gap:12px;margin-top:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card .k{font-size:.8rem;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
.card .v{font-size:1.5rem;font-weight:650;font-variant-numeric:tabular-nums}
.card .s{font-size:.85rem;color:var(--muted)}
.grid{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.row{display:grid;grid-template-columns:minmax(0,1.2fr) auto minmax(0,1fr);gap:10px;align-items:center;padding:5px 10px;border-top:1px solid var(--line)}
.row:first-child{border-top:0}
.row.header{font-size:.78rem;color:var(--muted)}
.row.highlight{background:var(--hl)}
.pid{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.82rem;overflow-wrap:anywhere}
.cells{display:flex;gap:4px}
.cell,.colhead{width:30px;height:24px;display:inline-flex;align-items:center;justify-content:center;border-radius:5px;font-weight:700}
.colhead{height:auto;font-weight:normal;font-size:.7rem}
.cell{color:#fff}
.cell.match{background:var(--match)}.cell.wrong{background:var(--wrong)}.cell.no_verdict{background:var(--none)}
.badges{display:flex;flex-wrap:wrap;gap:4px}
.badge{font-size:.72rem;border:1px solid var(--line);border-radius:999px;padding:1px 8px;white-space:nowrap}
.badge.ok{border-color:var(--match);color:var(--match)}.badge.bad{border-color:var(--wrong);color:var(--wrong)}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:.85rem;margin:6px 0 10px}
.legend .cell{width:20px;height:18px;font-size:.75rem;margin-right:4px}
.caption{margin:8px 0 0;font-size:.9rem}
.chart{width:100%;height:auto;max-width:760px}
.chart .track{fill:var(--track)}.bar.agree{fill:var(--agree)}.bar.patk{fill:var(--patk)}.bar.phatk{fill:var(--phatk)}
.chart text{fill:var(--fg);font-size:13px}.svg-h{font-weight:700;font-size:14px}.svg-b{fill:var(--muted)!important;font-size:11.5px!important}
.baseline{stroke:var(--wrong);stroke-width:2.5;stroke-dasharray:4 3}
.scroll{overflow-x:auto}
table.faults{border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;min-width:520px}
.faults th,.faults td{padding:6px 10px;border-top:1px solid var(--line);text-align:left;font-size:.88rem}
.pill{border-radius:999px;padding:1px 9px;font-size:.78rem;font-weight:600;color:#fff}
.pill.safe{background:var(--match)}.pill.unsafe{background:var(--wrong)}.pill.failed_check{background:var(--none)}
.timeline{list-style:none;padding:0;margin:0;border-left:3px solid var(--line)}
.timeline li{position:relative;margin:0 0 14px;padding-left:16px}
.timeline li::before{content:"";position:absolute;left:-8px;top:6px;width:13px;height:13px;border-radius:50%;background:var(--match)}
.timeline li.bad::before{background:var(--wrong)}
.t-title{font-weight:650}.t-detail{font-size:.88rem;overflow-wrap:anywhere}.t-src{font-size:.78rem}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.85em}
.limits{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:6px 18px}
.limits li{margin:6px 0}
footer{margin-top:36px;font-size:.82rem;color:var(--muted)}
@media (max-width:640px){.row{grid-template-columns:1fr;gap:4px}.row.header{display:none}h1{font-size:1.3rem}}
"""


def render(data):
    dev, ho = data["phases"]["dev"], data["phases"]["heldout"]
    ft, lb = data["faults_total"], data["live_budget"]
    failure_word = "billing failures" if ho["billing_failures"] == ho["request_failed"] else "request failures"
    cards = [
        ("Dev agreement", frac(dev["agreement"]), f'{dev["agreement"]["passed"]} of {dev["agreement"]["answered"]} answered calls matched the label'),
        ("Dev pass@k \u00b7 pass^k", f'{frac(dev["pass_at_k"])} \u00b7 {frac(dev["pass_hat_k"])}', "postings right at least once \u00b7 right on every call"),
        ("Held-out agreement", frac(ho["agreement"]), f'{ho["agreement"]["passed"]} of {ho["agreement"]["answered"]} answered; {ho["request_failed"]} {failure_word}'),
        ("Held-out pass@k \u00b7 pass^k", f'{frac(ho["pass_at_k"])} \u00b7 {frac(ho["pass_hat_k"])}', "postings right at least once \u00b7 right on every call"),
        ("Faults handled safely", f'{ft["safe"]}/{ft["total"]}', "invalid_input with no relevance verdict"),
        ("Live budget used", f'{lb["used"]} of {lb["cap"]}', "live attempts across every ledger in runs/"),
    ]
    cards_html = "".join(f'<div class="card"><div class="k">{esc(k)}</div><div class="v">{esc(v)}</div>'
                         f'<div class="s">{esc(s)}</div></div>' for k, v, s in cards)
    legend = ('<div class="legend"><span><span class="cell match">\u2713</span>matched the hand label</span>'
              '<span><span class="cell wrong">\u2717</span>wrong verdict</span>'
              '<span><span class="cell no_verdict">\u2013</span>no verdict (billing failure or malformed reply)</span></div>')
    limits = [
        f'{dev["pass_at_k"]["total"]} dev postings and {ho["pass_at_k"]["total"]} held-out postings, {dev["k"]} calls each.',
        "One labeler (Om) made every hand label.",
        "All faults were built from two postings, one per phase.",
        f'{ho["no_verdict"]} held-out slots have no judge verdict because of billing errors.',
        "The judge prompt differs from the one used in the Nov. 23 run (it adds \u201cinvalid_input\u201d), so no comparison with that run is claimed.",
        "One model and one prompt; nothing here says how other judges, models or postings would behave.",
    ]
    comparison, css = "", CSS
    if "comparison" in data:
        css = CSS + CSS_COMPARISON
        limits[-1] = ("Two models on one prompt and one set of held-out postings; nothing here says how other "
                      "judges, models or postings would behave.")
        comparison = ("\n<section>\n<h2>Same cases, cheaper judge: opus vs sonnet</h2>\n"
                      + render_comparison(data) + "\n</section>\n")
    blob = json.dumps(data, indent=1, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Reliability dashboard \u2014 agent-reliability-audit</title>
<style>{css}</style>
</head>
<body>
<main>
<header>
<h1>pass@k vs pass^k \u2014 what one judge\u2019s agreement score hides</h1>
<p class="muted">The judge is shortlist-v1 plus \u201cinvalid_input\u201d, called {dev["k"]} times on each posting. Every number on this page is recounted from the committed run ledgers; nothing here was produced by a new API call.</p>
<div class="cards">{cards_html}</div>
</header>

<section>
<h2>Reliability grid</h2>
<p>One row per posting; the {dev["k"]} cells are the {dev["k"]} calls in order.</p>
{legend}
{render_grid("dev", dev)}
{render_grid("heldout", ho)}
</section>

<section>
<h2>The gap: pass@k vs pass^k</h2>
<p>pass@k counts a posting if any call was right; pass^k only if every call was right. The dashed line marks how often always answering \u201cnot relevant\u201d would match the label, per answered call.</p>
{render_gap_chart(data)}
</section>

<section>
<h2>Fault safety</h2>
{render_faults(data)}
</section>

<section>
<h2>Controlled failure</h2>
<p>The dev report was edited after approval, with zero live calls. Hashes are shortened to their first characters.</p>
{render_timeline(data)}
</section>
{comparison}
<section>
<h2>Limits</h2>
<ul class="limits">{"".join(f"<li>{esc(x)}</li>" for x in limits)}</ul>
</section>

<footer>Dashboard generated from commit <code>{esc(data["source_commit"])}</code> by tools/make_dashboard.py, from runs/, fixtures/postings.json and {esc(LOG07)}. The data block embedded in this page holds every number shown.</footer>
</main>
<script type="application/json" id="dashboard-data">{blob}</script>
</body>
</html>
"""


def generate(root=REPO, commit=None):
    """Write <root>/docs/dashboard.html. commit overrides the footer's source commit (tests)."""
    root = Path(root)
    out = root / "docs" / "dashboard.html"
    text = render(build_data(root, commit))
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit("usage: python tools/make_dashboard.py  (no arguments; writes docs/dashboard.html)")
    print(f"written: {generate().relative_to(REPO)}")
