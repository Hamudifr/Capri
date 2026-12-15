"""Tests for S104 — security awareness & human factors."""

from __future__ import annotations

import unittest

from capri_runtime.security_awareness import (
    AwarenessError,
    CohortMetrics,
    HumanRiskAssessment,
    HumanRiskScorer,
    ReinforcementSchedule,
    TrainingAssignment,
    TrainingCampaign,
    TrainingModule,
    UserSusceptibility,
    cohort_metrics,
)


class TestSusceptibility(unittest.TestCase):
    def test_invalid_rates(self) -> None:
        with self.assertRaises(AwarenessError):
            UserSusceptibility("alice", click_rate=1.5)
        with self.assertRaises(AwarenessError):
            UserSusceptibility("alice", report_rate=-0.1)


class TestTrainingCampaign(unittest.TestCase):
    def _campaign(self) -> TrainingCampaign:
        campaign = TrainingCampaign("q4")
        campaign.assign(TrainingAssignment("alice", "phishing-1", 30))
        campaign.assign(TrainingAssignment("bob", "phishing-1", 30))
        return campaign

    def test_completion(self) -> None:
        campaign = self._campaign()
        self.assertEqual(campaign.completion_rate(), 0.0)
        campaign.complete("alice", "phishing-1", 10)
        self.assertEqual(campaign.completion_rate(), 0.5)

    def test_overdue(self) -> None:
        campaign = self._campaign()
        self.assertEqual(len(campaign.overdue(60)), 2)
        campaign.complete("alice", "phishing-1", 10)
        self.assertEqual(len(campaign.overdue(60)), 1)

    def test_complete_unknown(self) -> None:
        campaign = self._campaign()
        self.assertFalse(campaign.complete("mallory", "x", 1))


class TestReinforcement(unittest.TestCase):
    def test_schedule(self) -> None:
        schedule = ReinforcementSchedule("alice", interval_days=14)
        self.assertTrue(schedule.due(0))
        next_due = schedule.reinforce(0)
        self.assertEqual(next_due, 14)
        self.assertFalse(schedule.due(10))
        self.assertTrue(schedule.due(14))


class TestHumanRisk(unittest.TestCase):
    def test_high_risk(self) -> None:
        scorer = HumanRiskScorer()
        susceptibility = UserSusceptibility("alice", click_rate=0.8)
        assessment: HumanRiskAssessment = scorer.score(
            susceptibility, completed_training=False,
            days_since_training=120)
        self.assertEqual(assessment.level, "high")
        self.assertGreaterEqual(assessment.score, 60.0)

    def test_low_risk(self) -> None:
        scorer = HumanRiskScorer()
        susceptibility = UserSusceptibility(
            "bob", click_rate=0.0, report_rate=1.0)
        assessment = scorer.score(susceptibility, completed_training=True,
                                  days_since_training=1)
        self.assertEqual(assessment.level, "low")
        self.assertLess(assessment.score, 30.0)

    def test_stale_training(self) -> None:
        scorer = HumanRiskScorer()
        susceptibility = UserSusceptibility("bob", click_rate=0.0)
        fresh = scorer.score(susceptibility, True, 10)
        stale = scorer.score(susceptibility, True, 200)
        self.assertGreater(stale.score, fresh.score)


class TestCohort(unittest.TestCase):
    def test_cohort_metrics(self) -> None:
        users = [
            UserSusceptibility("a", click_rate=0.8),
            UserSusceptibility("b", click_rate=0.0, report_rate=1.0),
        ]
        metrics: CohortMetrics = cohort_metrics(
            "engineering", users, 0.75)
        self.assertEqual(metrics.users, 2)
        self.assertEqual(metrics.training_completion, 0.75)
        self.assertGreaterEqual(metrics.avg_susceptibility, 0.0)

    def test_empty_cohort(self) -> None:
        metrics = cohort_metrics("empty", [], 0.0)
        self.assertEqual(metrics.users, 0)


if __name__ == "__main__":
    unittest.main()
