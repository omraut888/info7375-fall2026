"""PLAN.md section 3: the screen, in order live -> filter -> location -> authorization."""
import unittest

from js5 import screen
from tests.fixtures import FIT, posting, source


def run(p, live=True):
    src = source([p] if live else [])
    return screen.screen_one(p, src)


class Order(unittest.TestCase):
    def test_dead_first(self):
        r = run(posting(1, loc="London"), live=False)
        self.assertEqual((r["outcome"], r["reason"]), ("skip", "dead"))

    def test_good_is_kept(self):
        r = run(posting(1))
        self.assertEqual(r["outcome"], "keep")
        self.assertIn("sponsorship_not_mentioned", r["flags"])
        self.assertGreaterEqual(r["skill_words"], 2)


class Filter(unittest.TestCase):
    def test_one_skill_word_is_skipped(self):
        r = run(posting(1, content="Write Python services. 1+ years."))
        self.assertEqual(r["outcome"], "skip")
        self.assertTrue(r["reason"].startswith("filter: rule 1"), r["reason"])

    def test_sales_title_skipped_by_rule2(self):
        r = run(posting(1, title="Account Executive, AI", content="Sell our LLM and RAG platform; Python SDKs."))
        self.assertTrue(r["reason"].startswith("filter: rule 2"), r["reason"])

    def test_years_minimum_skipped_by_rule4(self):
        r = run(posting(1, content=FIT + " Minimum requirements: 5+ years of experience."))
        self.assertTrue(r["reason"].startswith("filter: rule 4"), r["reason"])


class Location(unittest.TestCase):
    def test_fits(self):
        for loc in ("Boston, MA", "Remote, United States", "Remote - US", "US - Remote", "Seattle, WA, Remote-US",
                    "Remote, Canada; Remote, United States", "United States", "Boston"):
            self.assertEqual(run(posting(1, loc=loc))["outcome"], "keep", loc)

    def test_does_not_fit(self):
        for loc in ("London", "Bangalore, India", "Remote, Canada; Remote, Poland; Remote, United Kingdom",
                    "San Francisco", "Toronto or Chicago", "Dublin", "MX- Mexico City", "New York, NY"):
            r = run(posting(1, loc=loc))
            self.assertEqual((r["outcome"], r["reason"]), ("skip", "location"), loc)

    def test_missing_location_is_kept_but_flagged(self):
        r = run(posting(1, loc=None))
        self.assertEqual(r["outcome"], "keep")
        self.assertIn("location_unverified", r["flags"])


class Authorization(unittest.TestCase):
    def outcome(self, sentence):
        return run(posting(1, content=FIT + " " + sentence))

    def test_explicit_mismatch_skipped(self):
        for s in ("Applicants must be U.S. citizens; this position is not eligible for visa sponsorship.",
                  "Due to government security requirements, you must be a United States Citizen.",
                  "We are unable to sponsor visas for this role.",
                  "Candidates must be authorized to work in the US without sponsorship."):
            r = self.outcome(s)
            self.assertEqual((r["outcome"], r["reason"]), ("skip", "authorization"), s)

    def test_existing_eligibility_or_preference_needs_decision(self):
        for s in ("We are particularly interested in applicants who have a current right to work in the United States.",
                  "What We Require Eligibility to work in the United States."):
            r = self.outcome(s)
            self.assertEqual(r["outcome"], "needs_decision", s)
            self.assertEqual(r["reason"], "authorization_unclear")
            self.assertIn("right to work" if "right" in s else "Eligibility to work", r["sentence"])

    def test_travel_visa_is_not_about_her_authorization(self):
        r = self.outcome("Coordinate domestic and international travel, including flights, hotels, and visas where applicable.")
        self.assertEqual(r["outcome"], "keep")
        self.assertIn("sponsorship_not_mentioned", r["flags"])

    def test_sponsorship_offered_is_kept(self):
        r = self.outcome("We sponsor visas for this role, including H-1B transfers.")
        self.assertEqual(r["outcome"], "keep")
        self.assertIn("sponsorship_offered", r["flags"])


class ExpiredTextIsNotRead(unittest.TestCase):
    """PLAN.md froze the screen: 'live' means present in the source. A posting
    still listed whose text says it is closed is KEPT. This test pins that
    known limit so it is visible, not fixed silently (CONSTRUCTED-10)."""
    def test_closed_text_still_kept(self):
        r = run(posting(1, content=FIT + " This requisition closed on November 15, 2026."))
        self.assertEqual(r["outcome"], "keep")
