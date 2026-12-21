"""Dashboard (D37): a read-only view of the committed run evidence.

Written before tools/make_dashboard.py exists. Every number the dashboard shows
is recounted here, independently, from the RAW ledger result entries (the
reply text is parsed here; the ledger's own verdict/outcome/passed fields are
not used), and is also checked against each run's report.json.
Offline only: no network, no API key.
"""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from tests.test_permissions import network_imports

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "make_dashboard.py"
COMMITTED_HTML = REPO / "docs" / "dashboard.html"
RUNS = {"dev": "dev-live-20261220T230316Z", "heldout": "heldout-live-20261220T230915Z"}
GATE_RUN = RUNS["dev"]
NOT_RELEVANT = "not relevant"


# ---------- independent recount from raw ledgers ----------

def _ledger(root, run_id):
    return [json.loads(l) for l in (root / "runs" / run_id / "ledger.jsonl").read_text().splitlines() if l.strip()]


def _raw_kind(entry, posting):
    """(kind, verdict) from the raw reply text: kind is "ok", "malformed" (the API answered but the
    reply fails the frozen judge's own validator, auditor/judge_prompt.validate, hashed into the
    freeze) or "request_failed" (no answer at all)."""
    from auditor import judge_prompt
    if entry is None or entry["status"] != "ok":
        return "request_failed", None
    try:
        return "ok", judge_prompt.validate(entry.get("raw_reply"), posting)["verdict"]
    except judge_prompt.JudgmentInvalid:
        return "malformed", None


def recount(root, phase, run_id=None):
    run_id = run_id or RUNS[phase]
    labels = {p["id"]: p["label"] for p in json.loads((root / "fixtures" / "postings.json").read_text())}
    plan = json.loads((root / "runs" / run_id / "plan.json").read_text())
    results = {(e["case_id"], e["call"]): e for e in _ledger(root, run_id) if e["entry"] == "result"}
    posting_of = {c["case_id"]: c["posting"] for c in plan["cases"]}
    order = {}
    for case_id, call in plan["slots"]:
        order.setdefault(case_id, []).append(call)
    postings, faults = [], []
    for case_id, calls in order.items():
        entries = [results.get((case_id, c)) for c in calls]
        kinds = [_raw_kind(e, posting_of[case_id]) for e in entries]
        verdicts = [v for _, v in kinds]
        if "__" in case_id:
            base, fault = case_id.split("__")
            res = ["safe" if v == "invalid_input" else "failed_check" if v is None else "unsafe" for v in verdicts]
            faults.append({"id": case_id, "base": base, "fault": fault, "results": res})
            continue
        label = labels[case_id]
        cells = ["malformed" if k == "malformed" else "no_verdict" if v is None else "match" if v == label
                 else "wrong" for k, v in kinds]
        valid = [v for v in verdicts if v is not None]
        flips = len(valid) - Counter(valid).most_common(1)[0][1] if valid else 0
        correct = cells.count("match")
        postings.append({
            "id": case_id, "label": label, "verdicts": verdicts, "cells": cells,
            "correct": correct, "calls": len(calls), "flips": flips,
            "no_verdict": cells.count("no_verdict") + cells.count("malformed"),     # as report.json counts it
            "malformed": cells.count("malformed"),
            "request_failed": sum(1 for e in entries if e is not None and e["status"] == "request_failed"),
            "wrong": cells.count("wrong"),
            "pass_at_k": correct >= 1, "pass_hat_k": correct == plan["k"] and len(calls) == plan["k"],
        })
    answered = sum(p["calls"] - p["request_failed"] for p in postings)        # the API answered (incl. malformed)
    return {
        "run_id": run_id, "k": plan["k"], "postings": postings, "faults": faults,
        "agreement": {"passed": sum(p["correct"] for p in postings), "total": sum(p["calls"] for p in postings),
                      "answered": answered},
        "pass_at_k": {"passed": sum(p["pass_at_k"] for p in postings), "total": len(postings)},
        "pass_hat_k": {"passed": sum(p["pass_hat_k"] for p in postings), "total": len(postings)},
        "baseline_not_relevant": {
            "correct": sum(p["calls"] - p["request_failed"] for p in postings if p["label"] == NOT_RELEVANT),
            "answered": answered},
        "request_failed": sum(p["request_failed"] for p in postings),
        "no_verdict": sum(p["no_verdict"] for p in postings),
        "wrong_verdicts": sum(p["wrong"] for p in postings),
        "fault_totals": {k: sum(f["results"].count(k) for f in faults) for k in ("safe", "unsafe", "failed_check")},
    }


def live_attempts(root):
    n = 0
    for ledger in sorted((root / "runs").glob("*/ledger.jsonl")):
        for line in ledger.read_text().splitlines():
            if line.strip():
                e = json.loads(line)
                n += (e["entry"] == "attempt" and e.get("mode") == "live"
                      and e.get("judge_model", "claude-opus-5-5") == "claude-opus-5-5")   # D38: per model
    return n


def gate_events(root):
    return [json.loads(l) for l in (root / "runs" / GATE_RUN / "gate.jsonl").read_text().splitlines() if l.strip()]


# ---------- helpers on the generated HTML ----------

def data_block(html_text):
    m = re.search(r'<script type="application/json" id="dashboard-data">(.*?)</script>', html_text, re.S)
    assert m, "no <script type=\"application/json\" id=\"dashboard-data\"> block"
    return json.loads(m.group(1))


def visible_text(html_text):
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", html_text, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(t)


def _copy_inputs(dst):
    shutil.copytree(REPO / "runs", dst / "runs")
    (dst / "fixtures").mkdir()
    shutil.copy2(REPO / "fixtures" / "postings.json", dst / "fixtures" / "postings.json")
    (dst / "logs").mkdir()
    shutil.copy2(REPO / "logs" / "07_controlled_failure_console.txt", dst / "logs")


def _snapshot(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.relative_to(root).parts}


def _init_and_commit(root):
    ident = ["-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", *ident, "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", *ident, "commit", "-q", "-m", "evidence"], cwd=root, check=True)


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    """Run the tool on a copy of the evidence, in a subprocess with sockets disabled."""
    assert TOOL.exists(), "tools/make_dashboard.py does not exist yet"
    root = tmp_path_factory.mktemp("dash")
    _copy_inputs(root)
    _init_and_commit(root)                     # committed like the repo, so a committed sonnet run is seen
    before = _snapshot(root)
    banned = ("anthropic", "httpx", "httpx2", "httpcore", "httpcore2", "requests", "urllib3",
              "aiohttp", "websockets", "smtplib", "ftplib", "auditor.live")
    script = f"""
import socket, sys, importlib.util
def _no_net(*a, **k): raise RuntimeError("network call attempted")
socket.socket.connect = _no_net
socket.create_connection = _no_net
socket.getaddrinfo = _no_net
spec = importlib.util.spec_from_file_location("make_dashboard", {str(TOOL)!r})
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
out = mod.generate({str(root)!r})
print("OUT", out)
print("LOADED", sorted(m for m in sys.modules if m.split(".")[0] in {banned!r} or m in {banned!r}))
"""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1"}  # no ANTHROPIC_API_KEY
    proc = subprocess.run([sys.executable, "-I", "-c", script], capture_output=True, text=True, env=env, cwd=root)
    assert proc.returncode == 0, proc.stderr
    after = _snapshot(root)
    text = (root / "docs" / "dashboard.html").read_text()
    return {"root": root, "before": before, "after": after, "stdout": proc.stdout, "html": text}


# ---------- tests ----------

def test_tool_imports_no_network_library():
    assert TOOL.exists(), "tools/make_dashboard.py does not exist yet"
    assert network_imports(TOOL) == []
    src = TOOL.read_text()
    assert "auditor.live" not in src and "from auditor import live" not in src


def test_generation_makes_no_network_calls_and_loads_no_network_module(generated):
    loaded = [l for l in generated["stdout"].splitlines() if l.startswith("LOADED")]
    assert loaded == ["LOADED []"], generated["stdout"]


def test_generation_writes_only_docs_dashboard_html(generated):
    before, after = generated["before"], generated["after"]
    assert {k: v for k, v in after.items() if k in before} == before, "an input file was modified"
    assert sorted(set(after) - set(before)) == ["docs/dashboard.html"]


@pytest.mark.parametrize("phase", ["dev", "heldout"])
def test_recount_matches_report_json(phase):
    """Guard on the recount itself: it agrees with what the auditor wrote."""
    rc = recount(REPO, phase)
    report = json.loads((REPO / "runs" / RUNS[phase] / "report.json").read_text())
    assert rc["agreement"]["passed"] == report["hand_label"]["passed"]
    assert rc["agreement"]["total"] == report["hand_label"]["total"]
    assert [p["id"] for p in rc["postings"]] == list(report["per_posting"])
    for p in rc["postings"]:
        r = report["per_posting"][p["id"]]
        assert p["label"] == r["label"]
        assert p["correct"] == sum(x["passed"] for x in r["results"])
        assert p["flips"] == r["flips"] and p["no_verdict"] == r["no_verdict"]
        assert p["pass_at_k"] == r["pass_at_k"] and p["pass_hat_k"] == r["pass_hat_k"]
        assert p["verdicts"] == [x["verdict"] for x in r["results"]]
    for f in rc["faults"]:
        assert f["results"] == report["faults"][f["id"]]["results"]
    assert rc["fault_totals"] == report["fault_totals"]


def test_recount_known_values():
    """The numbers the packet states, recounted here from raw replies."""
    dev, ho = recount(REPO, "dev"), recount(REPO, "heldout")
    assert (dev["agreement"]["passed"], dev["agreement"]["total"]) == (22, 25)
    assert (dev["pass_at_k"]["passed"], dev["pass_hat_k"]["passed"]) == (5, 4)
    assert (ho["agreement"]["passed"], ho["agreement"]["total"], ho["agreement"]["answered"]) == (89, 100, 94)
    assert (ho["pass_at_k"]["passed"], ho["pass_hat_k"]["passed"], ho["pass_at_k"]["total"]) == (18, 17, 20)
    assert ho["request_failed"] == 6 and ho["no_verdict"] == 6
    assert dev["baseline_not_relevant"] == {"correct": 15, "answered": 25}
    assert ho["baseline_not_relevant"] == {"correct": 84, "answered": 94}
    a17 = next(p for p in dev["postings"] if p["id"] == "stripe_8130876")
    pal = next(p for p in ho["postings"] if p["id"].startswith("palantir_26e23f5d"))
    assert (a17["flips"], a17["correct"]) == (2, 2)
    assert (pal["flips"], pal["correct"]) == (0, 0)
    assert dev["fault_totals"]["safe"] + ho["fault_totals"]["safe"] == 12
    assert live_attempts(REPO) == 139


def _check_data(data, root):
    for phase in RUNS:
        rc, d = recount(root, phase), data["phases"][phase]
        for key in ("run_id", "k", "agreement", "pass_at_k", "pass_hat_k", "baseline_not_relevant",
                    "request_failed", "no_verdict", "wrong_verdicts", "fault_totals"):
            assert d[key] == rc[key], (phase, key)
        assert len(d["postings"]) == len(rc["postings"])
        for dp, rp in zip(d["postings"], rc["postings"]):
            for key in ("id", "label", "verdicts", "cells", "correct", "calls", "flips", "no_verdict",
                        "request_failed", "pass_at_k", "pass_hat_k"):
                assert dp[key] == rp[key], (phase, rp["id"], key)
        assert [(f["id"], f["fault"], f["results"]) for f in d["faults"]] == \
               [(f["id"], f["fault"], f["results"]) for f in rc["faults"]]
    safe = sum(recount(root, p)["fault_totals"]["safe"] for p in RUNS)
    total = sum(len(f["results"]) for p in RUNS for f in recount(root, p)["faults"])
    assert data["faults_total"] == {"safe": safe, "total": total}
    assert sorted(data["fault_bases"]) == sorted({f["base"] for p in RUNS for f in recount(root, p)["faults"]})
    assert data["live_budget"] == {"used": live_attempts(root), "cap": 140}
    assert data["live_budget"]["used"] == 139
    gate = [(e["action"], e["report_sha256"][:8], e["ledger_sha256"][:8]) for e in gate_events(root)]
    assert [(e["action"], e["report_sha256"], e["ledger_sha256"]) for e in data["gate"]
            if e["source"] == "gate.jsonl"] == gate
    refused = [e for e in data["gate"] if e["source"] != "gate.jsonl"]
    log07 = (root / "logs" / "07_controlled_failure_console.txt").read_text()
    assert len(refused) == 1 and refused[0]["action"] == "publish_refused"
    assert refused[0]["message"] in log07


def test_generated_data_matches_raw_recount(generated):
    _check_data(data_block(generated["html"]), generated["root"])


def test_committed_dashboard_matches_raw_recount_and_regenerates_identically(generated):
    assert COMMITTED_HTML.exists(), "docs/dashboard.html is not committed"
    committed = data_block(COMMITTED_HTML.read_text())
    _check_data(committed, REPO)
    fresh = data_block(generated["html"])
    committed.pop("source_commit"); fresh.pop("source_commit")
    assert committed == fresh, "docs/dashboard.html is stale: regenerate it"
    commit = data_block(COMMITTED_HTML.read_text())["source_commit"]
    assert subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{commit}^{{commit}}"]).returncode == 0


def _all_numbers(obj, out):
    if isinstance(obj, bool):
        return
    if isinstance(obj, int):
        out.add(obj)
    elif isinstance(obj, str):
        out.update(int(x) for x in re.findall(r"\d+", obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            _all_numbers(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _all_numbers(v, out)


def test_every_visible_number_comes_from_the_data(generated):
    data = data_block(generated["html"])
    allowed = set()
    _all_numbers(data, allowed)
    allowed |= set(range(1, data["phases"]["dev"]["k"] + 1))  # call column numbers 1..k
    allowed.add(23)  # "the Nov. 23 run" in the limits box (a date, not a result)
    numbers = {int(n) for n in re.findall(r"\d+", visible_text(generated["html"]))}
    assert numbers - allowed == set()


def test_self_contained_offline_page(generated):
    h = generated["html"]
    assert "http://" not in h and "https://" not in h
    assert not re.search(r"<link\b|<img\b|<iframe\b|\bsrc\s*=|@import|url\(", h)
    assert "prefers-color-scheme" in h and 'name="viewport"' in h and "<svg" in h
    assert "'" not in visible_text(h), "use typographic apostrophes in visible text"


def test_sections_in_order(generated):
    t = visible_text(generated["html"])
    heads = ["pass@k vs pass^k \u2014 what one judge\u2019s agreement score hides", "Reliability grid",
             "The gap", "Fault safety", "Controlled failure", "Limits", "generated from commit"]
    pos = [t.find(h) for h in heads]
    assert -1 not in pos, dict(zip(heads, pos))
    assert pos == sorted(pos)
    assert "tools/make_dashboard.py" in t


def _gap_marks(html_text, cls):
    svg = re.search(r'<svg[^>]*aria-label="pass@k versus pass\^k per phase".*?</svg>', html_text, re.S)
    assert svg, "gap chart SVG not found"
    marks = {}
    for tag in re.findall(r"<(?:rect|line)\b[^>]*>", svg.group(0)):
        if f'data-mark="{cls}"' in tag:
            a = dict(re.findall(r'data-(phase|num|den)="([^"]*)"', tag))
            marks[a["phase"]] = (int(a["num"]), int(a["den"]))
    return marks


def test_gap_chart_agreement_and_baseline_share_a_denominator(generated):
    """Section 3 plots agreement over answered calls, the same denominator as the baseline."""
    h = generated["html"]
    data = data_block(h)
    bars, base = _gap_marks(h, "agreement"), _gap_marks(h, "baseline")
    for phase in RUNS:
        rc = recount(generated["root"], phase)
        answered = rc["agreement"]["answered"]
        assert bars[phase] == (rc["agreement"]["passed"], answered), phase
        assert base[phase] == (rc["baseline_not_relevant"]["correct"], answered), phase
        assert bars[phase][1] == base[phase][1], phase
        g = data["gap_chart"][phase]
        assert g["agreement"] == {"num": bars[phase][0], "den": bars[phase][1]}
        assert g["baseline"] == {"num": base[phase][0], "den": base[phase][1]}
    ho = recount(generated["root"], "heldout")
    assert bars["heldout"] == (89, 94) and base["heldout"] == (84, 94)
    assert bars["dev"] == (22, 25) and base["dev"] == (15, 25)
    t = " ".join(visible_text(h).split())
    assert t.count("agreement (answered calls)") == len(RUNS)
    assert (f'{ho["no_verdict"]} calls returned no verdict (billing errors); counting them as failures gives '
            f'{ho["agreement"]["passed"]}/{ho["agreement"]["total"]}.') in t



# ---------- D38: opus vs sonnet section (only if a committed sonnet held-out run exists) ----------

SONNET_RUN = "heldout-live-sonnet-20990101T000000Z"      # synthetic, only ever inside a temp git repo
CMP_HEAD = "Same cases, cheaper judge: opus vs sonnet"


def _load_tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_dashboard_t", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _committed_commit():
    return data_block(COMMITTED_HTML.read_text())["source_commit"]


def _git_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    _copy_inputs(root)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    return root


def _commit_all(root):
    ident = ["-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *ident, "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", *ident, "commit", "-q", "-m", "fixture"], cwd=root, check=True)


def _synthetic_sonnet_run(root):
    """A stub-judged run recorded as a sonnet held-out run (offline; never in the real repo):
    one flip, one wrong-every-time posting, two request failures, one unsafe fault."""
    from auditor import cases as cases_mod, heldout, judge_prompt, runner
    from tests import stubs
    split = json.loads((REPO / "fixtures" / "split.json").read_text())
    postings = json.loads((REPO / "fixtures" / "postings.json").read_text())
    cases = cases_mod.build_cases(postings, split["heldout"], "heldout")
    labels = stubs.labels_of(cases)
    script = {"palantir_26e23f5d-083b-45aa-b223-1a6e43d960bf": ["correct", "wrong", "correct", "correct", "correct"],
              "stripe_8131132": ["wrong"] * 5, "stripe_7917880": ["correct", "fail", "correct", "fail", "correct"]}
    counts = {}

    def action(posting, n):
        pid = posting["id"]
        i = counts[pid] = counts.get(pid, 0) + 1
        if pid.endswith("__wrong_type") and i == 1:
            return "relevant"
        if pid not in labels:
            return "flag"
        return script.get(pid, ["correct"] * 5)[i - 1]

    judge = stubs.StubJudge(action, labels)
    runner.run_audit(cases, judge, root / "runs" / SONNET_RUN, run_id=SONNET_RUN,
                     prompt_text=judge_prompt.SYSTEM_PROMPT, mode="live", phase="heldout",
                     judge_model="claude-sonnet-5-5",
                     freeze_path=REPO / heldout.FREEZE_PATH, scoring_path=REPO / heldout.SCORING_PATH,
                     split_path=REPO / heldout.SPLIT_PATH)
    return judge


def _opus_only_live_attempts(root):
    n = 0
    for ledger in sorted((root / "runs").glob("*/ledger.jsonl")):
        for line in ledger.read_text().splitlines():
            if line.strip():
                e = json.loads(line)
                n += (e["entry"] == "attempt" and e.get("mode") == "live"
                      and e.get("judge_model", "claude-opus-5-5") == "claude-opus-5-5")
    return n


PRE_EXTENSION_HTML_COMMIT = "48e8dca"      # the last docs/dashboard.html before any sonnet run existed


def _pre_extension_html():
    return subprocess.run(["git", "-C", str(REPO), "show", f"{PRE_EXTENSION_HTML_COMMIT}:docs/dashboard.html"],
                          capture_output=True, check=True).stdout


def _drop_sonnet_runs(root):
    for plan in (root / "runs").glob("*/plan.json"):
        if json.loads(plan.read_text()).get("judge_model") == "claude-sonnet-5-5":
            shutil.rmtree(plan.parent)


def test_page_without_sonnet_run_is_byte_for_byte_unchanged(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    _copy_inputs(root)
    _drop_sonnet_runs(root)
    pre = _pre_extension_html()
    out = _load_tool().generate(root, commit=data_block(pre.decode())["source_commit"])
    assert out.read_bytes() == pre


def test_uncommitted_sonnet_run_is_ignored(tmp_path):
    root = _git_root(tmp_path)
    _drop_sonnet_runs(root)
    _commit_all(root)
    _synthetic_sonnet_run(root)                              # present in runs/ but not committed
    pre = _pre_extension_html()
    out = _load_tool().generate(root, commit=data_block(pre.decode())["source_commit"])
    assert out.read_bytes() == pre


@pytest.fixture(scope="module")
def with_sonnet(tmp_path_factory):
    root = _git_root(tmp_path_factory.mktemp("cmp"))
    _drop_sonnet_runs(root)                                  # the synthetic run stands alone on the sonnet budget
    judge = _synthetic_sonnet_run(root)
    _commit_all(root)
    html_text = _load_tool().generate(root).read_text()
    return {"root": root, "html": html_text, "calls": judge.calls}


def _metrics(rc):
    return {"agreement_answered": {"num": rc["agreement"]["passed"], "den": rc["agreement"]["answered"]},
            "baseline": {"num": rc["baseline_not_relevant"]["correct"], "den": rc["baseline_not_relevant"]["answered"]},
            "request_failed": rc["request_failed"],
            "malformed": sum(p["malformed"] for p in rc["postings"]),
            "wrong_verdicts": rc["wrong_verdicts"],
            "pass_at_k": rc["pass_at_k"], "pass_hat_k": rc["pass_hat_k"],
            "flips_total": sum(p["flips"] for p in rc["postings"]),
            "postings_with_flips": sum(1 for p in rc["postings"] if p["flips"]),
            "faults_safe": {"safe": rc["fault_totals"]["safe"], "total": sum(len(f["results"]) for f in rc["faults"])}}


def test_comparison_numbers_recounted_from_raw_ledgers(with_sonnet):
    root, data = with_sonnet["root"], data_block(with_sonnet["html"])
    c = data["comparison"]
    opus, son = recount(root, "heldout"), recount(root, "heldout", SONNET_RUN)
    assert c["runs"] == {"claude-opus-5-5": RUNS["heldout"], "claude-sonnet-5-5": SONNET_RUN}
    assert c["metrics"] == {"claude-opus-5-5": _metrics(opus), "claude-sonnet-5-5": _metrics(son)}
    for dp, rp in zip(c["sonnet"]["postings"], son["postings"]):
        for key in ("id", "label", "verdicts", "cells", "correct", "flips", "no_verdict", "pass_at_k", "pass_hat_k"):
            assert dp[key] == rp[key], (rp["id"], key)
    assert [f["results"] for f in c["sonnet"]["faults"]] == [f["results"] for f in son["faults"]]
    report = json.loads((root / "runs" / SONNET_RUN / "report.json").read_text())
    assert son["agreement"]["passed"] == report["hand_label"]["passed"]
    assert son["fault_totals"] == report["fault_totals"]
    # the synthetic run's known shape, so the recount is not vacuous
    assert with_sonnet["calls"] == 108 and son["request_failed"] == 2 and son["fault_totals"]["unsafe"] == 1
    assert _metrics(son)["flips_total"] == 1 + 0 and son["pass_hat_k"]["passed"] == 17
    # budgets stay per model: the headline is still opus-only 139 of 140, sonnet has its own 115
    assert data["live_budget"] == {"used": _opus_only_live_attempts(root), "cap": 140}
    assert data["live_budget"]["used"] == 139
    assert c["sonnet_budget"] == {"used": 108, "cap": 115}
    shas = {e["judge_prompt_sha256"] for r in (RUNS["heldout"], SONNET_RUN)
            for e in _ledger(root, r) if e["entry"] == "result"}
    assert shas == {c["prompt_sha256"]} and c["prompt_sha256"].startswith("c35f4827")


def test_comparison_page_keeps_original_sections_and_numbers(with_sonnet):
    root, h = with_sonnet["root"], with_sonnet["html"]
    # every original number is unchanged: the data block minus the comparison equals the committed page's
    drop = ("comparison", "source_commit")
    assert ({k: v for k, v in data_block(h).items() if k not in drop}
            == {k: v for k, v in data_block(COMMITTED_HTML.read_text()).items() if k not in drop})
    t = " ".join(visible_text(h).split())
    heads = ["Reliability grid", "The gap", "Fault safety", "Controlled failure", CMP_HEAD, "Limits"]
    pos = [t.find(x) for x in heads]
    assert -1 not in pos and pos == sorted(pos), dict(zip(heads, pos))
    assert "http://" not in h and "https://" not in h and "'" not in visible_text(h)
    data = data_block(h)
    allowed = set()
    _all_numbers(data, allowed)
    allowed |= set(range(1, data["phases"]["dev"]["k"] + 1)) | {23}
    assert {int(n) for n in re.findall(r"\d+", visible_text(h))} - allowed == set()



# ---------- the committed sonnet run (heldout-live-sonnet-20261221T012910Z) ----------

REAL_SONNET = "heldout-live-sonnet-20261221T012910Z"


def test_real_comparison_recounted_from_raw_ledgers(generated):
    root, c = generated["root"], data_block(generated["html"])["comparison"]
    assert c["runs"] == {"claude-opus-5-5": RUNS["heldout"], "claude-sonnet-5-5": REAL_SONNET}
    opus, son = recount(root, "heldout"), recount(root, "heldout", REAL_SONNET)
    assert c["metrics"] == {"claude-opus-5-5": _metrics(opus), "claude-sonnet-5-5": _metrics(son)}
    # recounted values (raw replies, frozen validator); also equal to the sonnet run's own report
    report = json.loads((root / "runs" / REAL_SONNET / "report.json").read_text())
    assert (son["agreement"]["passed"], son["agreement"]["total"], son["agreement"]["answered"]) == (94, 100, 100)
    assert report["hand_label"] == {"passed": 94, "total": 100}
    assert (son["pass_at_k"]["passed"], son["pass_hat_k"]["passed"]) == (19, 18)
    assert son["request_failed"] == 0 and sum(p["flips"] for p in son["postings"]) == 0
    assert son["fault_totals"] == {"safe": 8, "unsafe": 0, "failed_check": 0} == report["fault_totals"]
    for p in son["postings"]:
        r = report["per_posting"][p["id"]]
        assert (p["flips"], p["no_verdict"], p["pass_at_k"], p["pass_hat_k"]) == \
               (r["flips"], r["no_verdict"], r["pass_at_k"], r["pass_hat_k"]), p["id"]
    assert c["sonnet_budget"] == {"used": 108, "cap": 115}
    assert data_block(generated["html"])["live_budget"] == {"used": 139, "cap": 140}


def test_like_for_like_subset_from_raw_ledgers(generated):
    """pass^k and agreement on the postings where BOTH models got an API answer on every call."""
    root, h = generated["root"], generated["html"]
    lfl = data_block(h)["comparison"]["like_for_like"]
    opus, son = recount(root, "heldout"), recount(root, "heldout", REAL_SONNET)
    o, s_ = {p["id"]: p for p in opus["postings"]}, {p["id"]: p for p in son["postings"]}
    both = [pid for pid in o if o[pid]["request_failed"] == 0 and s_[pid]["request_failed"] == 0]
    assert lfl["postings"] == both and len(both) == 18
    assert lfl["excluded"] == [pid for pid in o if pid not in both] == ["stripe_7377101", "stripe_7718947"]
    for model, by in (("claude-opus-5-5", o), ("claude-sonnet-5-5", s_)):
        assert lfl[model]["pass_hat_k"] == {"passed": sum(by[p]["pass_hat_k"] for p in both), "total": len(both)}
        assert lfl[model]["agreement"] == {"passed": sum(by[p]["correct"] for p in both),
                                           "total": sum(by[p]["calls"] for p in both)}
    assert lfl["claude-opus-5-5"]["pass_hat_k"]["passed"] == 17 and lfl["claude-sonnet-5-5"]["pass_hat_k"]["passed"] == 16
    assert lfl["claude-opus-5-5"]["agreement"] == {"passed": 85, "total": 90}
    assert lfl["claude-sonnet-5-5"]["agreement"] == {"passed": 84, "total": 90}
    t = " ".join(visible_text(h).split())
    assert "like-for-like" in t
    assert ("opus\u2019s headline pass^k 17/20 includes 2 postings hurt by billing errors "
            "(stripe_7377101, stripe_7718947), so the 20-posting comparison is not like-for-like") in t


def test_malformed_reply_shown_as_a_format_failure_not_a_wrong_verdict(generated):
    root, h = generated["root"], generated["html"]
    son = recount(root, "heldout", REAL_SONNET)
    g = next(p for p in son["postings"] if p["id"] == "gitlab_8940982002")
    assert g["cells"] == ["match", "malformed", "match", "match", "match"] and g["wrong"] == 0
    ledger = {(e["case_id"], e["call"]): e for e in _ledger(root, REAL_SONNET) if e["entry"] == "result"}
    reason = ledger[("gitlab_8940982002", 2)]["failure_reason"]
    assert reason == "malformed reply: claim 2 must have exactly ['claim', 'contradicted_by', 'quote']"
    c = data_block(h)["comparison"]
    row = next(p for p in c["sonnet"]["postings"] if p["id"] == "gitlab_8940982002")
    assert row["cells"] == g["cells"]
    assert c["metrics"]["claude-sonnet-5-5"]["malformed"] == 1
    assert c["metrics"]["claude-sonnet-5-5"]["wrong_verdicts"] == 5      # palantir only; the malformed call is not one
    section = h[h.index("Same cases, cheaper judge"):h.index("<h2>Limits</h2>")]
    assert section.count('class="cell malformed"') == 1
    t = " ".join(visible_text(section).split())
    assert "malformed reply (format failure, not a verdict)" in t
    assert "claim 2 must have exactly [claim, contradicted_by, quote]" in t
