"""Tests for S63 — threat hunting."""

from __future__ import annotations

import unittest

from capri_runtime.threat_hunting import (
    BehaviorProfile,
    Hypothesis,
    TelemetryCorpus,
    TelemetryEvent,
    build_profile,
    hunt_hypothesis,
    hunt_iocs,
    score_anomaly,
)
from capri_runtime.threat_intel import Indicator


def ev(ts: float, source: str, name: str, detail: str = "") -> TelemetryEvent:
    return TelemetryEvent(ts, source, name, detail)


class TestHypothesisHunt(unittest.TestCase):
    def test_finds_matching_events(self) -> None:
        corpus = TelemetryCorpus()
        corpus.add(ev(1.0, "process", "powershell", "suspicious command"))
        corpus.add(ev(2.0, "process", "cmd", "normal"))
        hypothesis = Hypothesis("powsh execution", "powershell execution", "process")
        finding = hunt_hypothesis(corpus, hypothesis)
        self.assertTrue(any(e.name == "powershell" for e in finding.evidence))
        self.assertGreater(finding.confidence, 0.0)

    def test_no_evidence(self) -> None:
        corpus = TelemetryCorpus()
        corpus.add(ev(1.0, "process", "explorer", "normal"))
        finding = hunt_hypothesis(corpus, Hypothesis("x", "powershell execution", "process"))
        self.assertEqual(finding.evidence, [])


class TestBehavioralAnalytics(unittest.TestCase):
    def test_baseline_and_anomaly(self) -> None:
        corpus = TelemetryCorpus()
        for ts in (10.0, 20.0, 30.0, 40.0, 50.0):
            corpus.add(ev(ts, "network", "beacon"))
        profile = build_profile(corpus.events, "network")
        self.assertEqual(profile.mean_events, 1.0)

        report = score_anomaly(profile, observed=10)
        self.assertTrue(report.is_anomalous)
        self.assertGreater(report.score, 0.0)

    def test_normal_window_not_anomalous(self) -> None:
        profile = BehaviorProfile("x", "network", mean_events=1.0, stdev_events=0.5)
        report = score_anomaly(profile, observed=1)
        self.assertFalse(report.is_anomalous)


class TestIOCHunt(unittest.TestCase):
    def test_hunt_finds_matches(self) -> None:
        corpus = TelemetryCorpus()
        corpus.add(ev(1.0, "network", "evil.example/payload"))
        corpus.add(ev(2.0, "network", "good.example"))
        indicators = [Indicator("url", "evil.example")]
        hunt = hunt_iocs(corpus, indicators)
        self.assertTrue(hunt.hit)
        self.assertEqual(len(hunt.matches), 1)

    def test_hunt_no_match(self) -> None:
        corpus = TelemetryCorpus()
        corpus.add(ev(1.0, "network", "good.example"))
        hunt = hunt_iocs(corpus, [Indicator("url", "evil.example")])
        self.assertFalse(hunt.hit)


class TestCorpus(unittest.TestCase):
    def test_by_source(self) -> None:
        corpus = TelemetryCorpus()
        corpus.add(ev(1.0, "process", "a"))
        corpus.add(ev(2.0, "network", "b"))
        self.assertEqual([e.name for e in corpus.by_source("network")], ["b"])
        self.assertEqual(corpus.names(), ["a", "b"])


if __name__ == "__main__":
    unittest.main()
