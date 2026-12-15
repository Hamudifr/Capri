"""Capri runner: drive the whole pipeline from a single goal.

Every layer is powerful on its own, but using them means calling the agent,
the council, the corrector, the planner and the improver separately. This
module invents the **CapriRunner** — the top-level orchestrator that runs the
full pipeline for one goal in a single call:

1. **Deliberate** — the agent council reasons across roles (or the agent
   reasons alone).
2. **Verify and correct** — the answer's claims are checked against their
   evidence and corrected if needed.
3. **Plan** (optional) — the goal is decomposed into a validated plan.
4. **Improve** (optional) — the full self-improvement cycle runs.
5. **Audit** — every step is recorded in the audit log.

The result is a ``GoalRun`` carrying the final answer, the council verdict,
any corrections, the plan size, and the improvement report. This is the
"overcome everything" entry point: one call drives deliberation, verification,
correction, planning and improvement, all audited.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass

from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.improver import ImprovementReport
from capri_intelligence.reasoning import AgentAnswer


@dataclass
class GoalRun:
    """The complete result of running the pipeline on one goal."""

    goal: str
    answer: AgentAnswer
    verdict: object = None
    corrected: bool = False
    corrections: tuple[str, ...] = ()
    plan_steps: int = 0
    improved: bool = False
    improvement: ImprovementReport | None = None
    audit_seq: int = 0

    def to_dict(self) -> dict:
        return {
            "schema": "capri-goal-run/v1",
            "goal": self.goal,
            "answer": self.answer.to_dict(),
            "verdict": self.verdict.to_dict() if self.verdict else None,
            "corrected": self.corrected,
            "corrections": list(self.corrections),
            "plan_steps": self.plan_steps,
            "improved": self.improved,
            "improvement": (self.improvement.to_dict()
                            if self.improvement else None),
            "audit_seq": self.audit_seq,
        }


class CapriRunner:
    """Orchestrate the full pipeline for a goal in one call.

    Wraps a ``CapriIntelligenceCore``. ``run()`` deliberations, verifies and
    corrects the answer, optionally plans and improves, and records every
    step in the core's audit log. The result is a ``GoalRun``.
    """

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core
        self.audit = core.audit

    def run(self, goal: str, *, context: str = "",
            confidence: float = 0.6, with_council: bool = True,
            verify: bool = True, plan: bool = False,
            improve: bool = False) -> GoalRun:
        """Run the full pipeline for a goal and return a GoalRun."""
        self.audit.record("run.start", goal, goal=goal)

        # 1. Deliberate (council) or reason (agent).
        verdict = None
        if with_council:
            verdict = self.core.council.deliberate(
                goal, context=context, confidence=confidence)
            answer = verdict.to_answer()
            self.audit.record(
                "council.deliberated", goal, goal=goal,
                direction=verdict.direction,
                confidence=verdict.confidence,
                disagreement=verdict.disagreement,
            )
        else:
            answer = self.core.agent.reason(
                goal, context=context, confidence=confidence,
                with_critique=True)
            self.audit.record(
                "agent.reasoned", goal, goal=goal,
                direction=answer.direction, confidence=answer.confidence,
            )

        # 2. Verify and correct.
        corrected = False
        corrections: tuple[str, ...] = ()
        if verify:
            answer, _reports, corrections = self.core.corrector.check(answer)
            corrected = bool(corrections)
            self.audit.record(
                "verified", goal, goal=goal, corrected=corrected,
                corrections=len(corrections),
            )

        # 3. Plan (optional).
        plan_steps = 0
        if plan:
            plan = self.core.planner.plan(goal)
            plan_steps = len(plan.steps)
            self.audit.record("planned", goal, goal=goal, steps=plan_steps)

        # 4. Improve (optional).
        improvement = None
        improved = False
        if improve:
            improvement = self.core.improver.improve()
            improved = True
            self.audit.record(
                "improved", goal, goal=goal, summary=improvement.summary)

        self.audit.record(
            "run.end", goal, goal=goal, direction=answer.direction,
            corrected=corrected,
        )
        return GoalRun(
            goal=goal, answer=answer, verdict=verdict, corrected=corrected,
            corrections=corrections, plan_steps=plan_steps,
            improved=improved, improvement=improvement,
            audit_seq=len(self.audit),
        )


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    runner = CapriRunner(core)

    run = runner.run(
        "predict stock movement from earnings news",
        context="company beats earnings and raises guidance",
        confidence=0.7, with_council=True, verify=True, plan=True,
        improve=True)
    print(f"GoalRun: {run.goal}")
    print(f"  answer: {run.answer.direction} @ {run.answer.confidence:.2f}")
    print(f"  corrected={run.corrected} plan_steps={run.plan_steps} "
          f"improved={run.improved}")
    print(f"  audit events: {len(core.audit)}")
    print(f"  audit summary: {core.audit.summary()}")
