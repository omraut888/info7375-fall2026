"""APPROVAL.md section 3's table and js5/policy.py must agree (one source of truth for the numbers)."""
import re
import unittest
from pathlib import Path

from js5 import policy

ROOT = Path(__file__).resolve().parent.parent


class PolicyMatchesApprovalDoc(unittest.TestCase):
    def test_numbers(self):
        doc = (ROOT / "APPROVAL.md").read_text()
        for name in ("ATTENTION_BUDGET", "FRESHNESS_HOURS", "APPROVAL_MAX_HOURS", "PROPOSAL_TTL_HOURS"):
            m = re.search(rf"^\| `{name}` \| \*\*(\d+)\*\*", doc, re.M)
            self.assertIsNotNone(m, f"{name} missing from APPROVAL.md section 3")
            self.assertEqual(int(m.group(1)), getattr(policy, name), name)

    def test_exit_states_and_precedence(self):
        self.assertEqual(policy.PRECEDENCE, ("REFUSE", "ESCALATE", "DEFER", "EXECUTE"))
        self.assertEqual(policy.ACTION, "deliver_shortlist")
        for a in ("apply", "email", "message", "scrape"):
            self.assertIn(a, policy.NEVER_LIST)
