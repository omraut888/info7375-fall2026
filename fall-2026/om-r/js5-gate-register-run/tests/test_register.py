"""REGISTER.md and register.json must agree, and the never-list must be enforced in code."""
import ast
import json
import re
import unittest
from pathlib import Path

from js5 import policy

ROOT = Path(__file__).resolve().parent.parent
REG = json.loads((ROOT / "register.json").read_text())
DOC = (ROOT / "REGISTER.md").read_text()


class OwnersTable(unittest.TestCase):
    def rows(self):
        return {m.group(1): [c.strip() for c in m.group(2).split("|")]
                for m in re.finditer(r"^\| `([\w-]+)` \|(.+)\|$", DOC, re.M)}

    def test_table_matches_register_json(self):
        rows = self.rows()
        self.assertEqual(set(rows), {"om", "claude-code"})
        for who, (live, rehearsal, pause, _revoke) in rows.items():
            self.assertEqual(live == "yes", who in REG["approvers"]["live"], who)
            self.assertEqual(rehearsal == "yes", who in REG["approvers"]["rehearsal"], who)
            self.assertEqual(pause == "yes", who in REG["may_pause"], who)
        self.assertEqual(REG["owners"], ["om"])
        self.assertIn("**Owner: Om Raut.**", DOC)


class NeverList(unittest.TestCase):
    def test_never_list_matches_policy_and_doc(self):
        self.assertEqual(tuple(REG["never_list"]), policy.NEVER_LIST)
        for item in policy.NEVER_LIST:
            self.assertIn(f"| `{item}`", DOC)

    def test_no_network_or_mail_modules(self):
        banned = {"socket", "smtplib", "urllib", "http", "requests", "ssl", "ftplib", "imaplib", "poplib", "email",
                  "subprocess", "anthropic"}
        for f in sorted((ROOT / "js5").glob("*.py")):
            for node in ast.walk(ast.parse(f.read_text())):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                        [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                for n in names:
                    self.assertNotIn(n.split(".")[0], banned, f"{f.name} imports {n}")


    def test_no_network_module_is_loaded_transitively(self):
        """Importing every js5 module (which loads JS3/JS4 code) in a clean
        interpreter must not load a module that can open a connection."""
        import subprocess
        import sys
        code = ("import sys, js5.cli, js5.gate, js5.source, js5.screen, js5.proposal; "
                "bad = [m for m in ('socket', 'ssl', 'http.client', 'urllib.request', 'smtplib', 'anthropic', 'agent.loop') "
                "if m in sys.modules]; print(bad)")
        out = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "[]", out.stderr)


class DataInventory(unittest.TestCase):
    def test_every_data_directory_is_registered(self):
        code = {"js5", "tests", "tools", "packet", ".git", "__pycache__", ".claude", ".pytest_cache"}
        for d in sorted(p.name for p in ROOT.iterdir() if p.is_dir() and p.name not in code):
            self.assertIn(f"`{d}/", DOC, f"{d}/ is not in REGISTER.md section 4")
