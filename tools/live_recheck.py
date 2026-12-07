"""[live] The re-check the gate's DEFER asks a person to authorize. NOT RUN by
Claude Code (FRICTIONAL.md entry 1); for Om.

Collects through JS2's loop, unchanged (via JS4's js4.collect, with root =
this project, so JS2's WritePolicy confines writes to this project's
evidence/, state/, logs/; hosts: JS2's allow-list only), then points
state/current_source.json at the new run, recording who authorized it.

    python3 -B tools/live_recheck.py --authorized-by om [--approve-new-boards]

Lives in tools/, not js5/: the gate package itself never imports network code
(tests/test_register.py).
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from js5 import deps  # noqa: E402


def recheck(root, authorized_by, fetch=None, approve_new_boards=False, register=None):
    register = register or json.loads((Path(root) / "register.json").read_text())
    if authorized_by not in register["owners"]:
        raise PermissionError(f"{authorized_by!r} may not authorize a live re-check (register owners: {register['owners']})")
    collect = deps.js4("collect")
    for d in ("evidence", "state", "logs"):
        (Path(root) / d).mkdir(exist_ok=True)
    report = collect.collect(root=Path(root), fetch=fetch, approve_new_boards=approve_new_boards)
    if report["exit"] != "finished":
        return report, None
    ptr = {"kind": "js2_run", "report": str(Path(root) / report["log_file"]), "root": str(root),
           "note": f"live re-check authorized by {authorized_by} at {datetime.now(timezone.utc).isoformat(timespec='seconds')}"}
    (Path(root) / "state/current_source.json").write_text(json.dumps(ptr) + "\n")
    return report, ptr


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--authorized-by", required=True)
    ap.add_argument("--approve-new-boards", action="store_true")
    a = ap.parse_args(argv)
    report, ptr = recheck(ROOT, a.authorized_by, approve_new_boards=a.approve_new_boards)
    print(json.dumps({"exit": report["exit"], "log_file": report.get("log_file"), "pointer": ptr}, indent=1))
    return 0 if ptr else 1


if __name__ == "__main__":
    sys.exit(main())
