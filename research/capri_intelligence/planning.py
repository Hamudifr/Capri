"""Capri planning: decompose a goal into a validated workflow automatically.

Workflows need skills, and a goal rarely names them. This module invents the
**Planner**: it decomposes a goal into subgoals, forges or selects the right
skill for each subgoal, and assembles them into a validated ``Plan`` — an
ordered, auditable sequence of steps with merged guardrails and acceptance
criteria.

The planner is the automatic composer: rather than hand-picking skills and
calling the ``WorkflowComposer``, you give it a goal and it produces a
structured plan, which it can then hand to the composer to execute. This is
what makes the whole system drivable from a single free-form goal.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field
from typing import Sequence

from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.skills import Skill
from capri_intelligence.workflows import Workflow, WorkflowComposer


@dataclass(frozen=True)
class PlanStep:
    """One step of a plan: a subgoal and the skill that handles it."""

    order: int
    subgoal: str
    skill_id: str
    skill_name: str
    knowledge_ids: tuple[str, ...]


@dataclass
class Plan:
    """A decomposed goal: an ordered sequence of subgoals with skills."""

    id: str
    goal: str
    steps: list[PlanStep] = field(default_factory=list)
    guardrails: tuple[str, ...] = ()
    acceptance_criteria: tuple[str, ...] = ()
    _skills: dict = field(default_factory=dict, repr=False)

    def to_dict(self) -> dict:
        return {
            "schema": "capri-plan/v1",
            "id": self.id,
            "goal": self.goal,
            "steps": [
                {"order": s.order, "subgoal": s.subgoal,
                 "skill_id": s.skill_id, "skill_name": s.skill_name,
                 "knowledge_ids": list(s.knowledge_ids)}
                for s in self.steps
            ],
            "guardrails": list(self.guardrails),
            "acceptance_criteria": list(self.acceptance_criteria),
        }

    def to_workflow(self, composer: WorkflowComposer) -> Workflow:
        """Convert the plan into an executable workflow via the composer."""
        skills = [
            self._skills[s.skill_id]
            for s in self.steps
            if s.skill_id in self._skills
        ]
        return composer.compose(self.goal, skills)


class Planner:
    """Decompose goals into validated plans of forged skills.

    The planner splits a goal into subgoals on common connectives, forges a
    skill for each subgoal, deduplicates skills, merges guardrails and
    acceptance criteria, and orders steps by the composer's canonical
    pipeline hints. The result is a ``Plan`` ready to execute.
    """

    def __init__(self, core: CapriIntelligenceCore) -> None:
        self.core = core
        self.composer = WorkflowComposer()

    def plan(self, goal: str, *,
             skills: Sequence[Skill] | None = None) -> Plan:
        """Decompose a goal into a validated plan of skills."""
        subgoals = self._subgoals(goal)

        # Forge/select a skill for each subgoal, deduping by skill id.
        chosen: list[Skill] = []
        by_id: dict[str, Skill] = {}
        if skills:
            chosen = list(skills)
            by_id = {s.id: s for s in chosen}
        for sub in subgoals:
            skill = self.core.forge_skill(sub)
            if skill.id not in by_id:
                by_id[skill.id] = skill
                chosen.append(skill)

        # Order the chosen skills by the composer's canonical pipeline.
        ordered = self.composer._order(chosen)

        steps: list[PlanStep] = []
        guardrails: set[str] = set()
        acceptance: set[str] = set()
        for order, skill in enumerate(ordered):
            subgoal = self._subgoal_for(skill, subgoals, goal)
            steps.append(PlanStep(
                order=order, subgoal=subgoal, skill_id=skill.id,
                skill_name=skill.name, knowledge_ids=skill.knowledge_ids,
            ))
            guardrails.update(skill.guardrails)
            acceptance.update(skill.acceptance_criteria)

        plan = Plan(
            id=self._id_for(goal), goal=goal, steps=steps,
            guardrails=tuple(sorted(guardrails)),
            acceptance_criteria=tuple(sorted(acceptance)),
            _skills=by_id,
        )
        return plan

    def execute(self, plan: Plan, *, inputs: str = "") -> object:
        """Execute a plan: build its workflow and run it."""
        workflow = plan.to_workflow(self.composer)
        return self.composer.run(workflow, inputs=inputs)

    # -- Decomposition ---------------------------------------------------

    def _subgoals(self, goal: str) -> list[str]:
        """Split a goal into subgoals on connectives and punctuation."""
        parts = re.split(r"\s+(?:and|then|to|after)\s+|[;,.]\s*", goal)
        subs = [p.strip() for p in parts if p.strip()]
        if not subs:
            subs = [goal.strip()]
        return subs

    def _subgoal_for(self, skill: Skill, subgoals: list[str],
                     goal: str) -> str:
        """Pick the subgoal text that best matches a skill."""
        for sub in subgoals:
            if sub.lower() in skill.when_to_use.lower():
                return sub
        for sub in subgoals:
            if sub.lower()[:20] in skill.name.lower():
                return sub
        return goal

    def _id_for(self, goal: str) -> str:
        normalized = re.sub(r"[^a-z0-9]+", "-", goal.lower()).strip("-")
        digest = zlib.crc32(f"plan:{normalized}".encode("utf-8")) & 0xFFFF
        return f"plan.{digest:04x}"


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    planner = Planner(core)

    plan = planner.plan("classify the market and forecast movement and "
                        "validate the forecast out of sample")
    print(f"Plan {plan.id}: {plan.goal}")
    print(f"  steps: {len(plan.steps)}")
    for s in plan.steps:
        print(f"    {s.order}. [{s.skill_id}] {s.subgoal}")
    print(f"  guardrails: {len(plan.guardrails)} | "
          f"acceptance: {len(plan.acceptance_criteria)}")

    result = planner.execute(plan, inputs="NVDA earnings beat")
    print(f"\nExecuted: passed={result.passed}, trace={len(result.trace)} steps")
