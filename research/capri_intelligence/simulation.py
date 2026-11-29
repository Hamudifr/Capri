"""Capri skill simulation: backtest skills against the memory they created.

A skill's quality is only known by the outcomes of the predictions it made.
This module invents the **SkillSimulator**: it replays the episodic memory
back through a skill, scoring it the way you would backtest a strategy —
accuracy, mean confidence, calibration gap, and per-scenario reliability
(grouped by the episode tags). It also ranks a set of skills by simulated
reliability so the rest of the system can pick the most dependable one.

This ties skills to memory: the simulator turns a flat history of episodes
into an honest reliability score for each skill, and that score is what the
ensemble uses to weight its members. Skills that are not backed by memory are
not trusted at full weight.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from capri_intelligence.calibration import Calibrator
from capri_intelligence.memory import MemoryStore
from capri_intelligence.skills import Skill


@dataclass(frozen=True)
class ScenarioScore:
    """Reliability of a skill within one scenario (tag group)."""

    tag: str
    episodes: int
    accuracy: float


@dataclass
class SimulationReport:
    """The backtest result for one skill."""

    skill_id: str
    skill_name: str
    episodes_used: int
    accuracy: float
    mean_confidence: float
    calibration_gap: float
    best_scenario: str
    best_accuracy: float
    worst_scenario: str
    worst_accuracy: float
    robust: bool

    def to_dict(self) -> dict:
        return {
            "schema": "capri-simulation/v1",
            "skill_id": self.skill_id,
            "skill_name": self.skill_name,
            "episodes_used": self.episodes_used,
            "accuracy": round(self.accuracy, 3),
            "mean_confidence": round(self.mean_confidence, 3),
            "calibration_gap": round(self.calibration_gap, 3),
            "best_scenario": self.best_scenario,
            "best_accuracy": round(self.best_accuracy, 3),
            "worst_scenario": self.worst_scenario,
            "worst_accuracy": round(self.worst_accuracy, 3),
            "robust": self.robust,
        }


class SkillSimulator:
    """Backtest skills against episodic memory and rank them by reliability.

    The simulator matches each skill to the episodes whose tags overlap the
    skill's tags (the episodes that skill would plausibly have produced).
    If no episodes match, it falls back to the whole memory, so a skill with
    no specific history is scored against general experience rather than
    treated as perfect.
    """

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory

    def simulate(self, skill: Skill, *, limit: int = 50) -> SimulationReport:
        """Replay memory through a skill and return an honest backtest."""
        episodes = self._relevant(skill, limit)
        answered = [e for e in episodes if e.correct is not None]
        n = len(answered)

        if n:
            correct = sum(1 for e in answered if e.correct)
            accuracy = correct / n
            mean_conf = sum(e.confidence for e in answered) / n
        else:
            correct = 0
            accuracy = 0.0
            mean_conf = 0.0

        calibration = Calibrator()
        calibration.fit([(e.confidence, e.correct) for e in answered])
        calibrated = (
            sum(calibration.calibrate(e.confidence) for e in answered) / n
            if n else 0.0
        )
        calibration_gap = abs(accuracy - calibrated)

        scenarios = self._scenario_scores(answered)
        best = scenarios[0] if scenarios else None
        worst = scenarios[-1] if scenarios else None
        robust = n >= 1 and accuracy >= 0.5 and calibration_gap <= 0.2

        return SimulationReport(
            skill_id=skill.id, skill_name=skill.name, episodes_used=n,
            accuracy=accuracy, mean_confidence=mean_conf,
            calibration_gap=calibration_gap,
            best_scenario=best.tag if best else "",
            best_accuracy=best.accuracy if best else 0.0,
            worst_scenario=worst.tag if worst else "",
            worst_accuracy=worst.accuracy if worst else 0.0,
            robust=robust,
        )

    def _relevant(self, skill: Skill, limit: int) -> list:
        skill_tags = set(skill.tags)
        matched = [
            e for e in self.memory.episodes
            if skill_tags and (skill_tags & set(e.tags))
        ]
        # Fall back to the full memory when the skill has no tagged history.
        return (matched or self.memory.episodes)[:limit]

    def _scenario_scores(self, episodes: Sequence) -> list[ScenarioScore]:
        groups: dict[str, list] = {}
        for ep in episodes:
            for tag in ep.tags or ("general",):
                groups.setdefault(tag, []).append(ep)
        scores = []
        for tag, eps in groups.items():
            if not eps:
                continue
            acc = sum(1 for e in eps if e.correct) / len(eps)
            scores.append(ScenarioScore(tag=tag, episodes=len(eps),
                                        accuracy=acc))
        # Most reliable scenario first; deterministic by (accuracy, tag).
        scores.sort(key=lambda s: (s.accuracy, s.tag), reverse=True)
        return scores

    def recommend(self, skills: Sequence[Skill], *,
                  limit: int = 50) -> list[tuple[Skill, SimulationReport]]:
        """Rank skills by simulated reliability (most robust first)."""
        scored = [(skill, self.simulate(skill, limit=limit))
                  for skill in skills]
        scored.sort(
            key=lambda pair: (
                pair[1].robust, pair[1].accuracy, pair[1].skill_id
            ),
            reverse=True,
        )
        return scored


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge
    from capri_intelligence.core import CapriIntelligenceCore

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    skill = core.forge_skill("predict stock movement from earnings news")

    # A couple of right and wrong predictions with tags.
    r1 = core.predict("2026-11-29T09:00:00Z", skill.id,
                      "earnings beat", "bullish", confidence=0.7,
                      tags=("earnings",))
    core.record_outcome(r1.episode.id, outcome="rose", correct=True,
                        lesson="Earnings beats lift stocks.")
    r2 = core.predict("2026-11-29T10:00:00Z", skill.id,
                      "earnings miss", "bearish", confidence=0.6,
                      tags=("earnings",))
    core.record_outcome(r2.episode.id, outcome="fell", correct=True,
                        lesson="Earnings misses weigh on stocks.")

    sim = SkillSimulator(core.memory)
    report = sim.simulate(skill)
    print(f"Simulated {skill.name} over {report.episodes_used} episodes")
    print(f"  accuracy={report.accuracy:.2f} "
          f"calibration_gap={report.calibration_gap:.2f} "
          f"robust={report.robust}")
    print(f"  best scenario: {report.best_scenario} "
          f"({report.best_accuracy:.2f})")
