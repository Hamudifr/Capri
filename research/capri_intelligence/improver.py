"""Capri system improver: run the whole self-improvement cycle autonomously.

Every layer so far improves something in isolation: memory consolidates,
insights promote to knowledge, the calibrator learns, skills are backtested
and revised, claims are verified, and corrections are learned. This module
invents the **System Improver** — the controller that runs *all* of those
steps in one ordered cycle and reports what changed, so the system can
improve itself end to end without a human driving each layer.

One ``improve()`` call performs the full cycle:

1. **Consolidate** memory into semantic lessons -> knowledge.
2. **Promote** memory insights into knowledge.
3. **Calibrate** the confidence model from the answer history.
4. **Backtest and revise** every registered skill against memory.
5. **Learn** pending self-corrections into knowledge.
6. Return an ``ImprovementReport`` describing what improved and the current
   system health.

This is the "overcome everything" unification: the same loop that makes
memory, knowledge, skills, confidence and claims better is now driven in a
single pass, and the report makes the improvement inspectable.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass

from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.knowledge_refinery import EvidenceRecord


@dataclass
class ImprovementReport:
    """What one improvement cycle changed, plus current system health."""

    consolidated: int
    insights_promoted: int
    skills_revised: int
    corrections_learned: int
    knowledge_added: int
    health: dict
    summary: str

    def to_dict(self) -> dict:
        return {
            "schema": "capri-improvement-report/v1",
            "consolidated": self.consolidated,
            "insights_promoted": self.insights_promoted,
            "skills_revised": self.skills_revised,
            "corrections_learned": self.corrections_learned,
            "knowledge_added": self.knowledge_added,
            "health": self.health,
            "summary": self.summary,
        }


class SystemImprover:
    """Drive the full self-improvement cycle and report the delta.

    Wires the existing improvement operations into one ordered pass so the
    whole system advances together: memory -> knowledge, confidence
    calibration, skill revision, and correction learning.
    """

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core

    def improve(self) -> ImprovementReport:
        """Run one full self-improvement cycle and report what changed."""
        before = self.core.refinery.summary()["entry_count"]

        # 1. Consolidate memory into semantic lessons -> knowledge.
        consolidated = self.core.consolidate()

        # 2. Promote memory insights into knowledge.
        insights_promoted = tuple(self.core.memory.promote_insights(
            to_refinery=self._to_refinery,
        ))

        # 3. Calibrate confidence from the answer history.
        self.core.calibrator.fit([
            (e.confidence, e.correct) for e in self.core.memory.episodes
            if e.correct is not None
        ])

        # 4. Backtest and revise every registered skill against memory.
        skills_revised = 0
        for skill in self.core.registry.all():
            episodes = self._episodes_for(skill)
            if not episodes:
                continue
            self.core.evaluate_skill(skill.id, episodes)
            skills_revised += 1

        # 5. Learn pending self-corrections into knowledge.
        corrections_learned = tuple(self.core.corrector.learn())

        after = self.core.refinery.summary()["entry_count"]
        health = self.health()
        summary = (
            f"Consolidated {len(consolidated)} lesson(s), promoted "
            f"{len(insights_promoted)} insight(s), revised {skills_revised} "
            f"skill(s), learned {len(corrections_learned)} correction(s); "
            f"knowledge {before} -> {after}."
        )
        return ImprovementReport(
            consolidated=len(consolidated),
            insights_promoted=len(insights_promoted),
            skills_revised=skills_revised,
            corrections_learned=len(corrections_learned),
            knowledge_added=max(0, after - before),
            health=health,
            summary=summary,
        )

    def health(self) -> dict:
        """A snapshot of the system's current state and honesty metrics."""
        mem = self.core.memory.stats()
        calibrated = self.core.calibrator.is_calibrated()
        return {
            "skills": len(self.core.registry.all()),
            "refined_knowledge": self.core.refinery.summary()["entry_count"],
            "memory": mem,
            "calibrated": calibrated,
            "corrections_recorded": self.core.corrector.corrections_summary()[
                "total"
            ],
            "calibration_gap": self._calibration_gap(),
        }

    # -- helpers ----------------------------------------------------------

    def _to_refinery(self, **kw):
        return self.core.refine_knowledge_from_evidence(
            EvidenceRecord(
                id=f"insight-{kw.get('entry_id', 'x')}",
                source="system improver",
                timestamp=self.core._next_timestamp(),
                content=kw.get("statement", ""),
                source_tier="reputable_secondary",
                tags=("memory_insight",),
            ),
            **kw,
        )

    def _episodes_for(self, skill) -> list[dict]:
        """Build evaluator-ready episode dicts relevant to a skill."""
        episodes = self.core.simulator._relevant(skill, limit=50)
        return [
            {"correct": e.correct, "confidence": e.confidence}
            for e in episodes if e.correct is not None
        ]

    def _calibration_gap(self) -> float:
        answered = [e for e in self.core.memory.episodes
                    if e.correct is not None]
        if not answered:
            return 0.0
        acc = sum(1 for e in answered if e.correct) / len(answered)
        cal = sum(self.core.calibrator.calibrate(e.confidence)
                  for e in answered) / len(answered)
        return round(abs(acc - cal), 3)


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)

    # Seed some experience so the cycle has something to improve from.
    skill = core.forge_skill("predict stock movement from earnings news")
    for ctx, correct in (("earnings beat", True),
                         ("earnings beat", True),
                         ("earnings miss", False)):
        rec = core.predict("2026-11-29T09:00:00Z", skill.id, ctx,
                           "bullish", confidence=0.7, tags=("earnings",))
        core.record_outcome(rec.episode.id, outcome="x", correct=correct,
                            lesson="lesson")

    report = core.improver.improve()
    print(f"Improvement cycle: {report.summary}")
    print(f"  consolidated={report.consolidated} "
          f"insights={report.insights_promoted} "
          f"skills_revised={report.skills_revised} "
          f"corrections={report.corrections_learned} "
          f"knowledge_added={report.knowledge_added}")
    print(f"  health: {report.health}")
