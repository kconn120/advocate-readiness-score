import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import score  # noqa: E402


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.config = score.load_config()
        self.accounts = score.load_accounts(ROOT / "data" / "accounts.csv")
        self.results = {r["account_id"]: r for r in score.evaluate(self.accounts, self.config)}

    def test_active_advocates_are_skipped(self):
        self.assertNotIn("C103", self.results)
        self.assertNotIn("C105", self.results)

    def test_high_priority_ticket_means_hold(self):
        self.assertEqual(self.results["C104"]["tier"], score.HOLD)

    def test_negative_sentiment_means_hold(self):
        self.assertEqual(self.results["C110"]["tier"], score.HOLD)

    def test_strong_account_is_invited(self):
        self.assertEqual(self.results["C101"]["tier"], score.INVITE)

    def test_promoter_gets_review_ask(self):
        self.assertTrue(self.results["C101"]["suggested_ask"].startswith("Review"))

    def test_score_is_bounded(self):
        for r in self.results.values():
            self.assertGreaterEqual(r["score"], 0)
            self.assertLessEqual(r["score"], 100)

    def test_renewal_hold_is_optional(self):
        self.assertNotEqual(self.results["C113"]["tier"], score.HOLD)
        self.config["gates"]["renewal_hold_days"] = 30
        held = {r["account_id"]: r for r in score.evaluate(self.accounts, self.config)}
        self.assertEqual(held["C113"]["tier"], score.HOLD)


if __name__ == "__main__":
    unittest.main()
