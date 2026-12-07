"""The current source: what the gate re-reads (PLAN.md R1). Reads JS4's real
run 2 in place, and the CONSTRUCTED eval postings."""
import json
import tempfile
import unittest
from pathlib import Path

from js5 import deps, source

ROOT = Path(__file__).resolve().parent.parent


class Load(unittest.TestCase):
    def test_js4_run2_in_place(self):
        s = source.load({"kind": "js2_run", "report": str(deps.JS4_RUN2), "root": str(deps.JS4_ROOT)})
        self.assertEqual(s["fetched_at"], "2026-11-30T12:11:46+00:00")
        self.assertEqual(sorted(s["boards"]), ["gitlab", "palantir", "stripe"])
        self.assertEqual(s["label"], "20261130T121146Z")
        p = s["postings"]["gitlab:8556658002"]
        self.assertEqual(p["meta"]["location"], "Remote, United States")
        self.assertEqual(len(s["evidence_sha256"]), 6)

    def test_constructed_excludes_not_live(self):
        s = source.load({"kind": "constructed", "file": str(ROOT / "eval/constructed_postings.json")})
        self.assertEqual(s["boards"], ["CONSTRUCTED"])
        self.assertIn("CONSTRUCTED:CONSTRUCTED-01", s["postings"])
        self.assertNotIn("CONSTRUCTED:CONSTRUCTED-09", s["postings"])

    def test_composite_and_pointer_file(self):
        ptr = {"kind": "composite", "parts": [
            {"kind": "js2_run", "report": str(deps.JS4_RUN2), "root": str(deps.JS4_ROOT)},
            {"kind": "constructed", "file": str(ROOT / "eval/constructed_postings.json")}]}
        f = Path(tempfile.mkdtemp()) / "current_source.json"
        f.write_text(json.dumps(ptr))
        s = source.load_pointer(f)
        self.assertEqual(s["fetched_at"], "2026-11-30T12:11:46+00:00")   # the oldest part
        self.assertIn("CONSTRUCTED", s["boards"])
        self.assertIn("gitlab:8556658002", s["postings"])
        self.assertIn("CONSTRUCTED:CONSTRUCTED-02", s["postings"])

    def test_run_report_constructed_flag_is_honoured_without_pointer_key(self):
        # audit note R2: the pointer is the least trustworthy file; the report says what the data is
        d = Path(tempfile.mkdtemp())
        rep = json.loads(Path(deps.JS4_RUN2).read_text())
        rep["constructed"] = True
        (d / "run_X.json").write_text(json.dumps(rep))
        s = source.load({"kind": "js2_run", "report": str(d / "run_X.json"), "root": str(deps.JS4_ROOT)})
        self.assertTrue(s["constructed"])
        s = source.load({"kind": "js2_run", "report": str(deps.JS4_RUN2), "root": str(deps.JS4_ROOT)})
        self.assertFalse(s["constructed"])

    def test_placeholders(self):
        s = source.load({"kind": "js2_run", "report": "{JS4_ROOT}/logs/run_20261130T121146Z.json", "root": "{JS4_ROOT}"})
        self.assertEqual(s["label"], "20261130T121146Z")

    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            source.load({"kind": "url", "href": "https://example.invalid"})
