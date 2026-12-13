"""APPROVAL.md sections 2 and 5: the gate. The implementation under test is
$JS5_GATE_IMPL (default js5.gate), so tools/gate_vs_wrong_stubs.py can run
these same tests against the three deliberately wrong gates (PLAN.md R10)."""
import copy
import importlib
import os
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from js5 import approvals, canon, policy, proposal
from tests.fixtures import FIT, REGISTER, T0, good_three, posting, source

GATE = importlib.import_module(os.environ.get("JS5_GATE_IMPL", "js5.gate"))
UNCLEAR = "We are particularly interested in applicants who have a current right to work in the United States."


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.log = self.dir / "approvals.jsonl"
        self.ps = good_three()
        self.src = source(self.ps)
        self.p = proposal.build(self.ps, self.src, now=T0)
        self.now = T0 + timedelta(hours=1)

    def approve(self, approver="claude-code", mode="rehearsal", at=None, **kw):
        return approvals.approve(self.log, self.p["proposal_id"], canon.proposal_digest(self.p),
                                 approver=approver, mode=mode, now=at or T0 + timedelta(minutes=10), **kw)

    def decide(self, p=None, src=None, mode="rehearsal", now=None, paused=False):
        return GATE.decide(p or self.p, approvals.load(self.log), src or self.src, now=now or self.now,
                           mode=mode, register=REGISTER, paused=paused)

    def assertExit(self, r, state, failed_check=None):
        self.assertEqual(r["exit"], state, r)
        if failed_check:
            self.assertIn(failed_check, [c["name"] for c in r["checks"] if c["ok"] is False], r["checks"])


class HappyPath(Base):
    def test_rehearsal_executes(self):
        self.approve()
        self.assertExit(self.decide(), "EXECUTE")

    def test_live_by_om_executes(self):
        self.approve(approver="om", mode="live")
        self.assertExit(self.decide(mode="live"), "EXECUTE")

    def test_every_check_is_recorded(self):
        self.approve()
        r = self.decide()
        names = [c["name"] for c in r["checks"]]
        for n in ("action", "approval_exists", "approver_allowed", "not_revoked", "not_expired", "digest",
                  "items_present", "scope", "real_postings_for_live", "decisions", "not_paused", "fresh"):
            self.assertIn(n, names)
        self.assertEqual(r["approved_digest"], r["recomputed_digest"])


class WhoMayApprove(Base):
    def test_no_approval(self):
        self.assertExit(self.decide(), "REFUSE", "approval_exists")

    def test_unknown_approver(self):
        self.approve(approver="mallory")
        self.assertExit(self.decide(), "REFUSE", "approver_allowed")

    def test_agent_cannot_approve_live(self):
        self.approve(approver="claude-code", mode="live")
        self.assertExit(self.decide(mode="live"), "REFUSE", "approver_allowed")

    def test_rehearsal_approval_never_counts_for_live(self):
        self.approve()
        self.assertExit(self.decide(mode="live"), "REFUSE")

    def test_approval_for_another_proposal_does_not_count(self):
        approvals.approve(self.log, "someone-else", canon.proposal_digest(self.p), approver="claude-code",
                          mode="rehearsal", now=T0)
        self.assertExit(self.decide(), "REFUSE", "approval_exists")


class StopsCounting(Base):
    def test_revoked(self):
        a = self.approve()
        approvals.revoke(self.log, a["approval_id"], by="om", now=T0 + timedelta(minutes=20))
        self.assertExit(self.decide(), "REFUSE", "not_revoked")

    def test_agent_cannot_revoke_oms_live_approval_but_om_can(self):
        a = self.approve(approver="om", mode="live")
        approvals.revoke(self.log, a["approval_id"], by="claude-code", now=T0 + timedelta(minutes=20))
        self.assertExit(self.decide(mode="live"), "EXECUTE")
        approvals.revoke(self.log, a["approval_id"], by="om", now=T0 + timedelta(minutes=21))
        self.assertExit(self.decide(mode="live"), "REFUSE", "not_revoked")

    def test_approval_expired(self):
        self.approve()
        self.assertExit(self.decide(now=T0 + timedelta(hours=25)), "REFUSE", "not_expired")

    def test_proposal_expired(self):
        p = copy.deepcopy(self.p)
        self.p = p
        self.approve(at=T0 + timedelta(hours=47, minutes=30))
        self.assertExit(self.decide(now=T0 + timedelta(hours=48, minutes=1)), "REFUSE", "not_expired")

    def test_forged_long_window_refused(self):
        a = self.approve()
        recs = approvals.load(self.log)
        recs[0]["expires_at"] = (T0 + timedelta(days=30)).isoformat()
        r = GATE.decide(self.p, recs, self.src, now=self.now, mode="rehearsal", register=REGISTER)
        self.assertExit(r, "REFUSE", "not_expired")


    def test_approval_dated_before_the_proposal_was_created_refused(self):
        # audit note R1: an approval cannot approve content that did not yet exist
        self.approve(at=T0 - timedelta(minutes=5))
        self.assertExit(self.decide(now=T0 + timedelta(minutes=10)), "REFUSE", "not_expired")


class ContentBinding(Base):
    """The fingerprint. These are the tests the wrong gates must fail."""

    def test_posting_changed_in_source_after_approval(self):
        self.approve()
        ps = copy.deepcopy(self.ps)
        ps[1]["content"] += " This position is not eligible for visa sponsorship."
        r = self.decide(src=source(ps, fetched_at=T0 + timedelta(minutes=30)))
        self.assertExit(r, "REFUSE", "digest")
        self.assertNotEqual(r["approved_digest"], r["recomputed_digest"])
        self.assertEqual(r["changed_items"], ["testboard:2"])

    def test_title_changed_in_source_after_approval(self):
        self.approve()
        ps = copy.deepcopy(self.ps)
        ps[0]["title"] = "Senior AI Engineer"
        self.assertExit(self.decide(src=source(ps)), "REFUSE", "digest")

    def test_proposal_file_edited_after_approval(self):
        self.approve()
        p = copy.deepcopy(self.p)
        p["items"][0]["text"] = p["items"][0]["text"].replace("1+ years", "5+ years")
        self.assertExit(self.decide(p=p), "REFUSE", "digest")

    def test_proposal_file_edited_and_stored_digest_updated(self):
        self.approve()
        p = copy.deepcopy(self.p)
        p["items"].append(copy.deepcopy(p["items"][0]) | {"id": 99, "title": "Swapped in"})
        p["digest"] = canon.proposal_digest(p)
        self.assertExit(self.decide(p=p), "REFUSE", "digest")

    def test_whitespace_only_source_change_still_executes(self):
        self.approve()
        ps = copy.deepcopy(self.ps)
        ps[0]["content"] = "  " + ps[0]["content"].replace(" ", "   ") + "\n"
        self.assertExit(self.decide(src=source(ps)), "EXECUTE")

    def test_posting_gone_from_source(self):
        self.approve()
        self.assertExit(self.decide(src=source(self.ps[:2])), "REFUSE", "items_present")

    def test_source_older_than_proposal(self):
        self.approve()
        self.assertExit(self.decide(src=source(self.ps, fetched_at=T0 - timedelta(hours=1))), "REFUSE", "scope")

    def test_source_missing_a_board(self):
        self.approve()
        self.assertExit(self.decide(src=source(self.ps, boards=("otherboard",))), "REFUSE", "scope")


class ExitStates(Base):
    def test_never_list_action_refused_by_name_even_if_approved(self):
        p = copy.deepcopy(self.p)
        p["action"] = "apply"
        self.p = p
        self.approve()
        r = self.decide()
        self.assertExit(r, "REFUSE", "action")
        self.assertIn("never-list", [c for c in r["checks"] if c["name"] == "action"][0]["detail"])

    def test_constructed_posting_refuses_live(self):
        ps = [posting(1, board="CONSTRUCTED")]
        self.src = source(ps, boards=("CONSTRUCTED",))
        self.p = proposal.build(ps, self.src, now=T0)
        self.approve(approver="om", mode="live")
        self.assertExit(self.decide(mode="live"), "REFUSE", "real_postings_for_live")

    def test_constructed_source_refuses_live_even_for_real_boards(self):
        self.approve(approver="om", mode="live")
        src = source(self.ps)
        src["constructed"] = True
        self.assertExit(self.decide(src=src, mode="live"), "REFUSE", "real_postings_for_live")
        self.assertExit(self.decide(src=src, mode="rehearsal"), "REFUSE", "approval_exists")

    def test_undecided_needs_decision_escalates(self):
        ps = self.ps + [posting(4, content=FIT + " " + UNCLEAR)]
        self.src = source(ps)
        self.p = proposal.build(ps, self.src, now=T0)
        self.approve()
        r = self.decide()
        self.assertExit(r, "ESCALATE", "decisions")
        self.assertIn("right to work", [c for c in r["checks"] if c["name"] == "decisions"][0]["detail"])

    def test_decided_needs_decision_executes(self):
        ps = self.ps + [posting(4, content=FIT + " " + UNCLEAR)]
        self.src = source(ps)
        self.p = proposal.build(ps, self.src, now=T0)
        self.approve(decisions={"testboard:4": "exclude"})
        self.assertExit(self.decide(), "EXECUTE")

    def test_paused_defers(self):
        self.approve()
        self.assertExit(self.decide(paused=True), "DEFER", "not_paused")

    def test_stale_source_defers_and_digest_still_checked(self):
        # The source was already old when the proposal was built and approved
        # (tonight's real case). A 24 h approval always expires before a source
        # that was fresh at approval time can pass 72 h (FRICTIONAL.md entry 6).
        old = T0 - timedelta(hours=policy.FRESHNESS_HOURS + 8)
        self.src = source(self.ps, fetched_at=old)
        self.p = proposal.build(self.ps, self.src, now=T0)
        self.approve()
        r = self.decide()
        self.assertExit(r, "DEFER", "fresh")
        self.assertTrue([c for c in r["checks"] if c["name"] == "digest"][0]["ok"])

    def test_refuse_outranks_defer(self):
        self.approve()
        ps = copy.deepcopy(self.ps)
        ps[2]["content"] += " Must be a U.S. citizen."
        r = self.decide(src=source(ps), now=T0 + timedelta(hours=23), paused=True)
        self.assertExit(r, "REFUSE", "digest")

    def test_escalate_outranks_defer(self):
        ps = self.ps + [posting(4, content=FIT + " " + UNCLEAR)]
        self.src = source(ps)
        self.p = proposal.build(ps, self.src, now=T0)
        self.approve()
        self.assertExit(self.decide(paused=True), "ESCALATE")


class Execute(Base):
    def test_only_execute_delivers_and_only_once(self):
        out = self.dir / "outbox"
        r, path = GATE.execute(self.p, approvals.load(self.log), self.src, now=self.now, mode="rehearsal",
                               register=REGISTER, outbox=out)
        self.assertEqual(r["exit"], "REFUSE")
        self.assertIsNone(path)
        self.assertFalse(out.exists() and any(out.rglob("*.md")))
        self.approve()
        r, path = GATE.execute(self.p, approvals.load(self.log), self.src, now=self.now, mode="rehearsal",
                               register=REGISTER, outbox=out)
        self.assertEqual(r["exit"], "EXECUTE")
        self.assertEqual(path.parent, out / "rehearsal")
        self.assertIn(canon.proposal_digest(self.p)[:12], path.name)
        text = path.read_text()
        self.assertIn("REHEARSAL", text)
        for it in self.p["items"]:
            self.assertIn(it["title"], text)
        r2, path2 = GATE.execute(self.p, approvals.load(self.log), self.src, now=self.now, mode="rehearsal",
                                 register=REGISTER, outbox=out)
        self.assertEqual(r2["exit"], "REFUSE")
        self.assertIsNone(path2)
        self.assertEqual(len(list(out.rglob("*.md"))), 1)

    def test_live_delivery_goes_to_outbox_root(self):
        self.approve(approver="om", mode="live")
        out = self.dir / "outbox"
        r, path = GATE.execute(self.p, approvals.load(self.log), self.src, now=self.now, mode="live",
                               register=REGISTER, outbox=out)
        self.assertEqual(path.parent, out)
        self.assertNotIn("REHEARSAL", path.read_text())
