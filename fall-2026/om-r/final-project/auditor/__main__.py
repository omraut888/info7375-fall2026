"""Command line: python -m auditor {run,replay,approve,refuse,defer,open-request,publish,status}.

`run` needs --phase dev|heldout and --mode live|stub. Stub mode uses the
offline stub judge and never touches the network; live mode is the only path
to auditor/live.py. --judge-model picks an allowlisted judge model (default
claude-opus-5-5, D38); --plan-only prints the plan and budget and stops before
any call or file.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

from . import cases as cases_mod
from . import gate, heldout, judge_prompt, models, permissions, replay, runner
from .errors import AuditorError

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "fixtures"
K = 5                                   # verdicts per posting (CONTRACT s1)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _fixture_json(name):
    path = permissions.check_input_allowed(FIXTURES / name, FIXTURES)
    return json.loads(path.read_text())


def _new_run_id(runs_dir, phase, mode, judge_model=models.DEFAULT_JUDGE_MODEL):
    tag = models.RUN_ID_TAGS[judge_model]                 # None for the default model: ids unchanged (D36, D38)
    base = "-".join(x for x in (phase, mode, tag, datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')) if x)
    run_id, n = base, 2
    while (runs_dir / run_id).exists():
        run_id, n = f"{base}-{n}", n + 1
    return run_id


def cmd_run(args):
    runs_dir = Path(args.runs_dir)
    split = heldout.load_split(heldout.SPLIT_PATH)
    postings = _fixture_json("postings.json")
    cases = cases_mod.build_cases(postings, split[args.phase], args.phase)
    model = models.check_allowed(args.judge_model)
    if args.mode == "live":
        heldout.require_committed(heldout.SPLIT_PATH)        # D10: split committed before any live call
    if args.plan_only:
        judge = None
        if args.phase == "heldout":                          # D11, D19: report a freeze problem now, offline
            runner._check_heldout(judge_prompt.SYSTEM_PROMPT, None, None, None)
    elif args.mode == "live":
        from . import live
        judge = partial(live.live_judge, mode="live", model=model)
    else:
        from .stub_judge import make_stub_judge
        judge = make_stub_judge(cases)

    run_id = args.run_id or _new_run_id(runs_dir, args.phase, args.mode, model)
    run_dir = runs_dir / run_id
    k = K
    planned = len(runner.plan_slots(cases, k, args.phase))
    cap = runner.default_budget(args.phase)
    done_here = 0
    if (run_dir / runner.LEDGER_NAME).is_file():
        done_here = sum(e.get("entry") == runner.ENTRY_ATTEMPT
                        for e in runner.read_ledger_file(run_dir / runner.LEDGER_NAME))
    project = runner.project_attempts(runs_dir, args.mode, model)
    project_cap = runner.project_cap(model)
    normal = sum(c["kind"] == "normal" for c in cases)
    print(f"{'STUB' if args.mode == 'stub' else 'LIVE'} run {run_id}  phase={args.phase}  mode={args.mode}")
    print(f"judge prompt: {judge_prompt.PROMPT_VERSION}  sha256 {judge_prompt.PROMPT_SHA256}")
    print(f"planned calls: {planned} ({normal} postings x {k} + "
          f"{planned - normal * k} fault calls; stale case blocked before any call)")
    print(f"budget remaining: run {max(cap - done_here, 0)} of {cap}; project {max(project_cap - project, 0)} "
          f"of {project_cap} ({args.mode} attempts so far: {project})")
    if model != models.DEFAULT_JUDGE_MODEL or args.plan_only:
        print(f"judge model: {model}; budget: {project} of {project_cap} used "
              f"({args.mode} attempts with this model, D38)")
    if args.mode == "stub":
        print("stub mode: offline stub judge, zero live calls; live budget untouched (D23)")
    if args.plan_only:
        print("plan only: no call made, no file written")
        return 0
    sys.stdout.flush()

    report = runner.run_audit(cases, judge, run_dir, run_id=run_id, prompt_text=judge_prompt.SYSTEM_PROMPT,
                              k=k, mode=args.mode, phase=args.phase, judge_model=model)
    hl = report["hand_label"]
    print(f"label: {report['label']}")
    print(f"stop reason: {report['stop_reason']}; calls attempted {report['calls_attempted']}, "
          f"planned calls left {report['planned_calls_left']}")
    print(f"hand-label agreement: {hl['passed']}/{hl['total']}")
    print(f"fault results: {report['fault_totals']}; stale checks: "
          f"{ {k: v['passed'] for k, v in report['stale_checks'].items()} }")
    print(f"run folder: {run_dir}")
    print(f"report sha256: {_sha(run_dir / runner.REPORT_NAME)}")
    print(f"ledger sha256: {_sha(run_dir / runner.LEDGER_NAME)}")
    return 0


def cmd_replay(args):
    run_dir = Path(args.runs_dir) / args.run_id
    rep = replay.replay(run_dir)
    print(f"label: {rep['label']}")
    original_path = run_dir / runner.REPORT_NAME
    if original_path.is_file():
        original = json.loads(original_path.read_text())
        keys = ("per_posting", "hand_label", "faults", "stale_checks",
                "calls_attempted", "planned_calls_left", "stop_reason")
        differ = [k for k in keys if rep.get(k) != original.get(k)]
        print("numbers match the original report: " + ("yes" if not differ else f"NO ({', '.join(differ)})"))
    print(f"rescoring disagreements: {rep['rescoring_disagreements'] or 'none'}")
    print(f"hand-label agreement: {rep['hand_label']['passed']}/{rep['hand_label']['total']}; "
          f"stop reason: {rep['stop_reason']}")
    print(f"written: {run_dir / replay.REPLAY_REPORT_NAME}")
    return 0


def _print_status(run_dir, run_id):
    st = gate.status(run_dir, run_id)
    print(json.dumps(st, indent=2))


def cmd_gate(args):
    run_dir = Path(args.runs_dir) / args.run_id
    if not run_dir.is_dir():
        raise AuditorError(f"no run folder {run_dir}")
    if args.command == "approve":
        gate.approve(run_dir, args.run_id, args.report_sha256, args.ledger_sha256)
    elif args.command == "refuse":
        gate.refuse(run_dir, args.run_id, args.reason)
    elif args.command == "defer":
        gate.defer(run_dir, args.run_id)
    elif args.command == "open-request":
        gate.open_request(run_dir, args.run_id)
    elif args.command == "publish":
        gate.publish(run_dir, args.run_id)
        print(f"published: {run_dir / gate.PUBLISHED_DIR}")
    _print_status(run_dir, args.run_id)
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="python -m auditor",
                                description="Auditor for the shortlist-v1+invalid_input judge (see CONTRACT.md).")
    sub = p.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(name, help_text):
        sp = sub.add_parser(name, help=help_text, description=help_text)
        sp.add_argument("--runs-dir", default="runs", help="folder holding run folders (default: runs)")
        return sp

    r = add("run", "run the audit (prints planned calls and budget remaining first)")
    r.add_argument("--phase", required=True, choices=["dev", "heldout"])
    r.add_argument("--mode", required=True, choices=["live", "stub"])
    r.add_argument("--run-id", help="resume this run id (default: a new <phase>-<mode>-<UTC time> id; "
                                    "a non-default model adds its name, e.g. heldout-live-sonnet-<UTC time>)")
    r.add_argument("--judge-model", default=models.DEFAULT_JUDGE_MODEL, choices=models.ALLOWED_JUDGE_MODELS,
                   help="judge model to call (default: claude-opus-5-5); each model has its own project "
                        "budget: claude-opus-5-5 140, claude-sonnet-5-5 115 (D38)")
    r.add_argument("--plan-only", action="store_true",
                   help="print the planned calls and budget, then stop: no call, no run folder")
    r.set_defaults(func=cmd_run)

    rp = add("replay", "rebuild a run's report from its ledger with zero live calls")
    rp.add_argument("run_id")
    rp.set_defaults(func=cmd_replay)

    a = add("approve", "approve a run's report + ledger by pasting both sha256 hashes")
    a.add_argument("run_id")
    a.add_argument("--report-sha256", required=True)
    a.add_argument("--ledger-sha256", required=True)
    a.set_defaults(func=cmd_gate)

    rf = add("refuse", "refuse publication of a run and record the reason")
    rf.add_argument("run_id")
    rf.add_argument("--reason", required=True)
    rf.set_defaults(func=cmd_gate)

    for name, text in (("defer", "leave a run's publication request pending"),
                       ("open-request", "open a new publication request (after a refusal)"),
                       ("publish", "copy an approved report + ledger into <run>/published/"),
                       ("status", "show a run's gate status")):
        s = add(name, text)
        s.add_argument("run_id")
        s.set_defaults(func=cmd_gate)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except AuditorError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
