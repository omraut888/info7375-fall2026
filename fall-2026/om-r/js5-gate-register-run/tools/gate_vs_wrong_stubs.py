"""Run tests/test_gate.py against the real gate and the 3 deliberately wrong
gates (PLAN.md section 10, W1-W3). A wrong gate is CAUGHT only by assertion
FAILURES; any test ERROR or a short run is a HARNESS ERROR (exit 2), because
"the test never ran" must not count as "the test caught it" (PLAN.md R10;
JS4 FRICTIONAL.md entry 2).

    python3 -B tools/gate_vs_wrong_stubs.py
"""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMPLS = ["js5.gate", "js5.wrong_gate_w1_timestamp", "js5.wrong_gate_w2_stored_digest", "js5.wrong_gate_w3_proposal_file"]
MIN_TESTS = 30


def run(impl):
    env = {**os.environ, "JS5_GATE_IMPL": impl, "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", "tests.test_gate"], cwd=ROOT, env=env,
                       capture_output=True, text=True)
    out = p.stderr
    ran = int(re.search(r"^Ran (\d+) test", out, re.M).group(1))
    failed = re.findall(r"^FAIL: (\w+) \(tests\.test_gate\.(\w+)", out, re.M)
    errored = re.findall(r"^ERROR: (\w+)", out, re.M)
    return ran, failed, errored


def main():
    bad = False
    for impl in IMPLS:
        ran, failed, errored = run(impl)
        real = impl == "js5.gate"
        if errored or ran < MIN_TESTS:
            print(f"HARNESS ERROR {impl}: ran {ran}, errors {errored}")
            bad = True
            continue
        verdict = ("PASS (0 failures expected)" if not failed else "UNEXPECTED FAILURES") if real else \
                  (f"CAUGHT by {len(failed)} of {ran} tests" if failed else "NOT CAUGHT")
        print(f"{impl:38} ran {ran:2}, failures {len(failed):2}, errors 0  -> {verdict}")
        for name, cls in failed:
            print(f"    FAIL {cls}.{name}")
        bad |= (real and bool(failed)) or (not real and not failed)
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
