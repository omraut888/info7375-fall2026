"""APPROVAL.md section 4: the fingerprint."""
import copy
import unittest

from js5 import canon

PROPOSAL = {
    "proposal_id": "p1", "created_at": "2026-12-07T12:00:00+00:00", "digest": "stored",
    "action": "deliver_shortlist", "expires_at": "2026-12-09T12:00:00+00:00",
    "scope": {"boards": ["gitlab"], "source_run": "r1", "as_of": "2026-12-07T11:00:00+00:00"},
    "items": [{"board": "gitlab", "id": 1, "url": "u1", "title": "AI Engineer", "location": "Boston, MA",
               "text": "Build RAG in Python. 1+ years.", "flags": ["sponsorship_not_mentioned"]},
              {"board": "gitlab", "id": 2, "url": "u2", "title": "ML Engineer", "location": "Remote, United States",
               "text": "Train PyTorch models.", "flags": []}],
    "needs_decision": [], "deferred": [{"board": "gitlab", "id": 9, "reason": "over_budget"}],
    "skipped": [{"board": "gitlab", "id": 5, "reason": "location"}], "source_age_hours": 1.0,
}


class Digest(unittest.TestCase):
    def d(self, p):
        return canon.proposal_digest(p)

    def test_is_sha256_hex(self):
        h = self.d(PROPOSAL)
        self.assertEqual(len(h), 64)
        int(h, 16)

    def test_one_word_of_one_posting_changes_it(self):
        p = copy.deepcopy(PROPOSAL)
        p["items"][1]["text"] = "Train TensorFlow models."
        self.assertNotEqual(self.d(PROPOSAL), self.d(p))

    def test_title_url_location_flags_each_change_it(self):
        for field, val in (("title", "Senior ML Engineer"), ("url", "u3"), ("location", "London"), ("flags", ["x"])):
            p = copy.deepcopy(PROPOSAL)
            p["items"][1][field] = val
            self.assertNotEqual(self.d(PROPOSAL), self.d(p), field)

    def test_scope_action_expiry_deferred_needs_decision_change_it(self):
        muts = [lambda p: p["scope"].__setitem__("boards", ["gitlab", "stripe"]),
                lambda p: p["scope"].__setitem__("as_of", "2026-12-01T00:00:00+00:00"),
                lambda p: p.__setitem__("action", "apply"),
                lambda p: p.__setitem__("expires_at", "2026-12-19T12:00:00+00:00"),
                lambda p: p["deferred"].append({"board": "gitlab", "id": 10, "reason": "over_budget"}),
                lambda p: p["needs_decision"].append({**p["items"][0], "id": 11, "sentence": "s"})]
        for i, m in enumerate(muts):
            p = copy.deepcopy(PROPOSAL)
            m(p)
            self.assertNotEqual(self.d(PROPOSAL), self.d(p), i)

    def test_whitespace_only_change_does_not(self):
        p = copy.deepcopy(PROPOSAL)
        p["items"][0]["text"] = "Build   RAG in\nPython.\t 1+ years.  "
        self.assertEqual(self.d(PROPOSAL), self.d(p))

    def test_unicode_nfc(self):
        a, b = copy.deepcopy(PROPOSAL), copy.deepcopy(PROPOSAL)
        a["items"][0]["title"] = "Café AI"
        b["items"][0]["title"] = "Café AI"
        self.assertEqual(self.d(a), self.d(b))

    def test_metadata_outside_digest(self):
        p = copy.deepcopy(PROPOSAL)
        p["created_at"] = "2030-01-01T00:00:00+00:00"
        p["digest"] = "forged"
        p["skipped"] = []
        p["source_age_hours"] = 999
        p["proposal_id"] = "other"
        self.assertEqual(self.d(PROPOSAL), self.d(p))

    def test_key_order_irrelevant_item_order_relevant(self):
        p = copy.deepcopy(PROPOSAL)
        p["items"][0] = dict(reversed(list(p["items"][0].items())))
        self.assertEqual(self.d(PROPOSAL), self.d(p))
        p["items"].reverse()
        self.assertNotEqual(self.d(PROPOSAL), self.d(p))

    def test_item_digests_name_the_changed_item(self):
        p = copy.deepcopy(PROPOSAL)
        p["items"][1]["text"] += " Must be a U.S. citizen."
        a, b = canon.item_digests(PROPOSAL), canon.item_digests(p)
        self.assertEqual(a["gitlab:1"], b["gitlab:1"])
        self.assertNotEqual(a["gitlab:2"], b["gitlab:2"])


class Redaction(unittest.TestCase):
    def test_emails_and_phones_redacted(self):
        t = canon.norm_text("Contact jane.doe@corp.example or (617) 555-0199 / +1 617-555-0100.")
        self.assertNotIn("jane.doe", t)
        self.assertNotIn("555-0199", t)
        self.assertNotIn("555-0100", t)
        self.assertIn("[email redacted]", t)
        self.assertIn("[phone redacted]", t)

    def test_salary_and_years_not_redacted(self):
        t = canon.norm_text("$59,000 - $84,000 per year. 2+ years. Req 8704363002.")
        self.assertEqual(t, "$59,000 - $84,000 per year. 2+ years. Req 8704363002.")

    def test_redaction_is_stable_for_the_digest(self):
        a = copy.deepcopy(PROPOSAL)
        a["items"][0]["text"] = "Email a@b.example now."
        b = copy.deepcopy(PROPOSAL)
        b["items"][0]["text"] = canon.norm_text("Email a@b.example now.")
        self.assertEqual(canon.proposal_digest(a), canon.proposal_digest(b))
