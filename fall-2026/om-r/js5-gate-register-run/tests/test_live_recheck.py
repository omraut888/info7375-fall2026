"""tools/live_recheck.py, OFFLINE only: JS2's own FakeFetch double, a temp root.
The real [live] run is Om's (FRICTIONAL.md entry 1)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from js5 import deps, source

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("live_recheck", ROOT / "tools/live_recheck.py")
LR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LR)
REG = {"owners": ["om"], "approvers": {"live": ["om"], "rehearsal": ["claude-code"]}, "may_pause": ["om"]}


class Recheck(unittest.TestCase):
    def fake(self):
        f = deps.js4("deps").js2_fakes()
        return f.FakeFetch({"/boards/gitlab/": f.greenhouse_body(1, 2), "/boards/stripe/": f.greenhouse_body(3),
                            "/postings/palantir": f.lever_body("a")})

    def test_only_an_owner_may_authorize(self):
        with tempfile.TemporaryDirectory() as t:
            fetch = self.fake()
            with self.assertRaises(PermissionError):
                LR.recheck(t, "claude-code", fetch=fetch, register=REG)
            self.assertEqual(fetch.calls, [])

    def test_recheck_points_current_source_at_new_run(self):
        with tempfile.TemporaryDirectory() as t:
            fetch = self.fake()
            report, ptr = LR.recheck(t, "om", fetch=fetch, approve_new_boards=True, register=REG)
            self.assertEqual(report["exit"], "finished")
            self.assertEqual(len(fetch.calls), 3)
            s = source.load_pointer(Path(t) / "state/current_source.json")
            self.assertEqual(sorted(s["boards"]), ["gitlab", "palantir", "stripe"])
            self.assertIn("authorized by om", json.loads((Path(t) / "state/current_source.json").read_text())["note"])
            written = {str(f.relative_to(t)).split("/")[0] for f in Path(t).rglob("*") if f.is_file()}
            self.assertLessEqual(written, {"evidence", "state", "logs"})
