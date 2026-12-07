"""The command line, end to end on a temporary root with a CONSTRUCTED source."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from js5 import cli

REG = {"approvers": {"live": ["om"], "rehearsal": ["claude-code"]}, "owners": ["om"], "may_pause": ["om"]}
FIT = ("Build retrieval-augmented generation (RAG) services in Python, evaluate LLM outputs, "
       "and maintain LangChain pipelines backed by vector databases. 1+ years of Python experience.")


def run(root, *argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = cli.main(["--root", str(root), *argv])
    return code, buf.getvalue()


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "register.json").write_text(json.dumps(REG))
        src = {"label": "CLI-TEST", "fetched_at": "2026-12-07T23:00:00+00:00", "postings": [
            {"board": "CONSTRUCTED", "id": f"T{i}", "title": "AI Engineer", "content": FIT, "url": None,
             "meta": {"location": "Boston, MA"}} for i in range(1, 4)]}
        self.srcfile = self.root / "src.json"
        self.srcfile.write_text(json.dumps(src))
        (self.root / "state").mkdir()
        (self.root / "state/current_source.json").write_text(json.dumps({"kind": "constructed", "file": str(self.srcfile)}))

    def propose(self):
        code, out = run(self.root, "propose", "--now", "2026-12-07T23:30:00+00:00")
        self.assertEqual(code, 0, out)
        pid = json.loads((self.root / "state/last_proposal.json").read_text())["proposal_id"]
        digest = json.loads((self.root / f"state/proposals/{pid}.json").read_text())["digest"]
        self.assertIn(digest, out)
        return pid, digest

    def test_propose_approve_execute_once(self):
        pid, digest = self.propose()
        code, out = run(self.root, "approve", pid, "--digest", digest, "--as", "claude-code", "--mode", "rehearsal",
                        "--now", "2026-12-07T23:35:00+00:00")
        self.assertEqual(code, 0, out)
        code, out = run(self.root, "execute", pid, "--mode", "rehearsal", "--now", "2026-12-07T23:40:00+00:00")
        self.assertIn("GATE EXIT: EXECUTE", out)
        self.assertEqual(len(list((self.root / "outbox/rehearsal").glob("*.md"))), 1)
        code, out = run(self.root, "execute", pid, "--mode", "rehearsal", "--now", "2026-12-07T23:41:00+00:00")
        self.assertIn("GATE EXIT: REFUSE", out)
        log = [json.loads(l) for l in (self.root / "state/gate_log.jsonl").read_text().splitlines()]
        self.assertEqual([r["exit"] for r in log], ["EXECUTE", "REFUSE"])

    def test_approve_requires_the_shown_digest(self):
        pid, digest = self.propose()
        code, out = run(self.root, "approve", pid, "--digest", "0" * 64, "--as", "om", "--mode", "live")
        self.assertNotEqual(code, 0)
        self.assertIn("does not match", out)

    def test_pause_defers_and_only_owner_may_pause(self):
        pid, digest = self.propose()
        run(self.root, "approve", pid, "--digest", digest, "--as", "claude-code", "--mode", "rehearsal",
            "--now", "2026-12-07T23:35:00+00:00")
        code, out = run(self.root, "pause", "--by", "claude-code")
        self.assertNotEqual(code, 0)
        code, out = run(self.root, "pause", "--by", "om")
        self.assertEqual(code, 0)
        code, out = run(self.root, "gate", pid, "--mode", "rehearsal", "--now", "2026-12-07T23:40:00+00:00")
        self.assertIn("GATE EXIT: DEFER", out)
        run(self.root, "unpause", "--by", "om")
        code, out = run(self.root, "gate", pid, "--mode", "rehearsal", "--now", "2026-12-07T23:40:00+00:00")
        self.assertIn("GATE EXIT: EXECUTE", out)
        self.assertEqual(list((self.root / "outbox").rglob("*.md")) if (self.root / "outbox").exists() else [], [])
