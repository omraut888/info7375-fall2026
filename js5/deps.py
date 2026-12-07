"""Where JS5 finds the earlier layers. All four are READ-ONLY to JS5.

JS4's `js4` package is imported from JS4's folder, unchanged; it in turn
loads JS3's `js3` and JS2's `agent` from their folders (js4/deps.py). JS1 is
never imported; only its resume.json is read.

    $JS1_ROOT  default ~/Desktop/js1-contract-and-watch
    $JS2_ROOT  default ~/Desktop/js2-loop-tools-diff
    $JS3_ROOT  default ~/Desktop/js3-filter-tool-score
    $JS4_ROOT  default ~/Desktop/js4-plan-evidence-memory
"""
import importlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_D = Path.home() / "Desktop"
JS1_ROOT = Path(os.environ.get("JS1_ROOT", _D / "js1-contract-and-watch")).resolve()
JS2_ROOT = Path(os.environ.get("JS2_ROOT", _D / "js2-loop-tools-diff")).resolve()
JS3_ROOT = Path(os.environ.get("JS3_ROOT", _D / "js3-filter-tool-score")).resolve()
JS4_ROOT = Path(os.environ.get("JS4_ROOT", _D / "js4-plan-evidence-memory")).resolve()
SIBLINGS = (JS1_ROOT, JS2_ROOT, JS3_ROOT, JS4_ROOT)
RESUME_PATH = JS1_ROOT / "resume.json"

# JS4's latest committed live run: the newest real evidence (FRICTIONAL.md entry 1).
JS4_RUN2 = JS4_ROOT / "logs" / "run_20261130T121146Z.json"
JS3_RUN = JS3_ROOT / "logs" / "run_20261121T132140Z.json"


def _ensure_path():
    # Never write .pyc caches into the read-only sibling projects.
    sys.dont_write_bytecode = True
    # APPENDED, never prepended: JS5's own packages (js5, tests) must win
    # (PLAN.md R11; JS4 FRICTIONAL.md entry 2).
    if str(JS4_ROOT) not in sys.path:
        sys.path.append(str(JS4_ROOT))


def _import(name, root):
    _ensure_path()
    mod = importlib.import_module(name)
    assert Path(mod.__file__).resolve().is_relative_to(root), f"{name} imported from {mod.__file__}, not {root}"
    return mod


def js4(name):
    """js4("postings") -> JS4's js4.postings module, from JS4's folder."""
    return _import(f"js4.{name}", JS4_ROOT)


def js3(name):
    """js3("filter_v110") -> JS3's module, loaded through JS4's deps (from JS3's folder)."""
    return js4("deps").js3(name)


def resume():
    return json.loads(RESUME_PATH.read_text())
