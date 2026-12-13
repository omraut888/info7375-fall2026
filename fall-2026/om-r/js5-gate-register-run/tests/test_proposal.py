"""PLAN.md section 4 / APPROVAL.md sections 1 and 7: building the proposal."""
import copy
import unittest
from datetime import datetime, timedelta

from js5 import canon, policy, proposal
from tests.fixtures import FIT, T0, good_three, posting, source


class Build(unittest.TestCase):
    def test_items_skipped_and_metadata(self):
        ps = good_three() + [posting(4, loc="London")]
        src = source(ps + [])
        dead = posting(5)
        p = proposal.build(ps + [dead], src, now=T0 + timedelta(hours=2))
        self.assertEqual([i["id"] for i in p["items"]], [1, 2, 3])
        self.assertEqual({(s["id"], s["reason"]) for s in p["skipped"]}, {(4, "location"), (5, "dead")})
        self.assertEqual(p["deferred"], [])
        self.assertEqual(p["action"], "deliver_shortlist")
        self.assertEqual(p["scope"]["boards"], ["testboard"])
        self.assertEqual(p["scope"]["as_of"], T0.isoformat())
        self.assertEqual(datetime.fromisoformat(p["expires_at"]) - datetime.fromisoformat(p["created_at"]),
                         timedelta(hours=policy.PROPOSAL_TTL_HOURS))
        self.assertAlmostEqual(p["source_age_hours"], 2.0)
        self.assertEqual(p["digest"], canon.proposal_digest(p))

    def test_item_text_is_normalized_and_redacted(self):
        ps = [posting(1, content="<p>" + FIT + " Questions: recruiter@corp.example</p>")]
        p = proposal.build(ps, source(ps), now=T0)
        self.assertNotIn("<p>", p["items"][0]["text"])
        self.assertNotIn("recruiter@corp.example", p["items"][0]["text"])
        self.assertIn("[email redacted]", p["items"][0]["text"])

    def test_over_budget_is_deferred_not_dropped(self):
        ps = [posting(i) for i in range(1, 9)]
        p = proposal.build(ps, source(ps), now=T0)
        self.assertEqual(len(p["items"]), policy.ATTENTION_BUDGET)
        self.assertEqual(len(p["deferred"]), 8 - policy.ATTENTION_BUDGET)
        self.assertTrue(all(d["reason"] == "over_budget" for d in p["deferred"]))
        shown = {i["id"] for i in p["items"]} | {d["id"] for d in p["deferred"]}
        self.assertEqual(shown, set(range(1, 9)))

    def test_needs_decision_counts_toward_budget(self):
        unclear = "We are particularly interested in applicants who have a current right to work in the United States."
        ps = [posting(i) for i in range(1, 5)] + [posting(i, content=FIT + " " + unclear) for i in (5, 6)]
        p = proposal.build(ps, source(ps), now=T0)
        self.assertEqual(len(p["items"]) + len(p["needs_decision"]), policy.ATTENTION_BUDGET)
        self.assertEqual(len(p["deferred"]), 1)
        for nd in p["needs_decision"]:
            self.assertIn("right to work", nd["sentence"])

    def test_queued_postings_go_first(self):
        ps = [posting(i) for i in range(1, 9)]
        p = proposal.build(ps, source(ps), now=T0, queue=[{"board": "testboard", "id": 8}, {"board": "testboard", "id": 7}])
        self.assertEqual([i["id"] for i in p["items"]][:2], [8, 7])

    def test_ranking_by_skill_words(self):
        few = posting(1, content="Python and LLM work. 1+ years.")
        many = posting(2)
        p = proposal.build([few, many], source([few, many]), now=T0)
        self.assertEqual([i["id"] for i in p["items"]], [2, 1])

    def test_nothing_to_propose_raises(self):
        ps = [posting(1, loc="London")]
        with self.assertRaises(proposal.EmptyProposal):
            proposal.build(ps, source(ps), now=T0)


class Rebuild(unittest.TestCase):
    def setUp(self):
        self.ps = good_three()
        self.p = proposal.build(self.ps, source(self.ps), now=T0)

    def test_unchanged_source_rebuilds_identical_content(self):
        rebuilt, missing = proposal.rebuild(self.p, source(self.ps))
        self.assertEqual(missing, [])
        self.assertEqual(canon.proposal_digest(rebuilt), canon.proposal_digest(self.p))

    def test_changed_source_text_appears_in_rebuild(self):
        ps = copy.deepcopy(self.ps)
        ps[1]["content"] += " Must be a U.S. citizen."
        rebuilt, _ = proposal.rebuild(self.p, source(ps))
        self.assertIn("Must be a U.S. citizen.", rebuilt["items"][1]["text"])
        self.assertNotEqual(canon.proposal_digest(rebuilt), canon.proposal_digest(self.p))

    def test_missing_posting_reported(self):
        rebuilt, missing = proposal.rebuild(self.p, source(self.ps[:2]))
        self.assertEqual(missing, ["testboard:3"])
