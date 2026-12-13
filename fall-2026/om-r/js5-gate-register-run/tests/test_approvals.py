"""APPROVAL.md section 2: approval and revocation records (append-only)."""
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from js5 import approvals
from tests.fixtures import T0


class Records(unittest.TestCase):
    def setUp(self):
        self.log = Path(tempfile.mkdtemp()) / "approvals.jsonl"

    def test_approve_then_revoke_is_append_only(self):
        a = approvals.approve(self.log, "p1", "d" * 64, approver="om", mode="live", now=T0)
        self.assertEqual(a["kind"], "approve")
        self.assertEqual(a["expires_at"], (T0 + timedelta(hours=24)).isoformat())
        before = self.log.read_text()
        r = approvals.revoke(self.log, a["approval_id"], by="om", now=T0 + timedelta(hours=1))
        self.assertEqual(r["kind"], "revoke")
        self.assertTrue(self.log.read_text().startswith(before))
        self.assertEqual([x["kind"] for x in approvals.load(self.log)], ["approve", "revoke"])

    def test_window_longer_than_max_is_rejected_not_truncated(self):
        with self.assertRaises(ValueError):
            approvals.approve(self.log, "p1", "d" * 64, approver="om", mode="live", now=T0, hours=25)

    def test_decisions_recorded(self):
        a = approvals.approve(self.log, "p1", "d" * 64, approver="om", mode="live", now=T0,
                              decisions={"testboard:5": "exclude"})
        self.assertEqual(approvals.load(self.log)[0]["decisions"], {"testboard:5": "exclude"})

    def test_bad_decision_value_rejected(self):
        with self.assertRaises(ValueError):
            approvals.approve(self.log, "p1", "d" * 64, approver="om", mode="live", now=T0, decisions={"x:1": "maybe"})

    def test_missing_log_is_empty(self):
        self.assertEqual(approvals.load(self.log), [])
