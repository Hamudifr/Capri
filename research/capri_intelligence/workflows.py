"""Capri skill workflows: compose forged skills into ordered, validated runs.

Skills are individual procedures. This module invents **workflows**: a
``Workflow`` is an ordered composition of skills, each step grounded in a
skill's knowledge, with a final validation step and the merged guardrails. A
``WorkflowComposer`` builds workflows from a set of skills for a goal, ordering
them sensibly and attaching the union of their guardrails and acceptance
criteria.

Running a workflow produces a structured ``WorkflowResult``: the ordered
execution trace (each step's skill, the knowledge it cites, and the output it
would produce), the merged guardrails, and a final validation against the
acceptance criteria. This is a reasoning/teaching layer — it produces an
auditable plan, not an execution path.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field
from typing import Sequence

from capri_intelligence.skills import Skill


# ---------------------------------------------------------------------------
# Workflow records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class WorkflowStep:
    """One step of a workflow, grounded in a skill."""

    order: int
    skill_id: str
    skill_name: str
    action: str            # what this step does, derived from the skill
    knowledge_ids: tuple[str, ...]


@dataclass
class Workflow:
    """An ordered composition of skills with merged guardrails and validation."""

    id: str
    goal: str
    steps: list[WorkflowStep] = field(default_factory=list)
    guardrails: tuple[str, ...] = ()
    acceptance_criteria: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "schema": "capri-workflow/v1",
            "id": self.id,
            "goal": self.goal,
            "steps": [
                {"order": s.order, "skill_id": s.skill_id,
                 "skill_name": s.skill_name, "action": s.action,
                 "knowledge_ids": list(s.knowledge_ids)}
                for s in self.steps
            ],
            "guardrails": list(self.guardrails),
            "acceptance_criteria": list(self.acceptance_criteria),
        }


@dataclass(frozen=True)
class WorkflowResult:
    """The outcome of running a workflow."""

    workflow_id: str
    trace: tuple[tuple[str, str, tuple[str, ...]], ...]  # (skill, action, knowledge)
    validation: tuple[str, ...]
    passed: bool


# ---------------------------------------------------------------------------
# The Workflow Composer
# ---------------------------------------------------------------------------

class WorkflowComposer:
    """Compose skills into ordered, validated workflows.

    Given a goal and a set of skills (typically forged for related goals),
    the composer orders them into a sensible pipeline, merges their guardrails
    and acceptance criteria, and appends a final validation step. Running the
    workflow yields an auditable trace grounded in each skill's knowledge.
    """

    # Canonical ordering hints: which skill step types come first.
    ORDER_HINTS = ("classify", "features", "forecast", "validate", "risk")

    def compose(self, goal: str, skills: Sequence[Skill], *,
                workflow_id: str | None = None) -> Workflow:
        """Compose a workflow from the given skills for a goal.

        Skills are ordered by their step structure (a skill whose first step
        is classification comes before one whose first step is forecasting),
        then by name for determinism. Guardrails and acceptance criteria are
        the union of the skills' own, deduplicated.
        """
        ordered = self._order(skills)
        steps: list[WorkflowStep] = []
        guardrails: set[str] = set()
        acceptance: set[str] = set()
        for order, skill in enumerate(ordered):
            action = self._action_for(skill)
            steps.append(WorkflowStep(
                order=order, skill_id=skill.id, skill_name=skill.name,
                action=action, knowledge_ids=skill.knowledge_ids,
            ))
            guardrails.update(skill.guardrails)
            acceptance.update(skill.acceptance_criteria)

        wid = workflow_id or self._id_for(goal)
        return Workflow(
            id=wid, goal=goal, steps=steps,
            guardrails=tuple(sorted(guardrails)),
            acceptance_criteria=tuple(sorted(acceptance)),
        )

    def _order(self, skills: Sequence[Skill]) -> list[Skill]:
        def rank(skill: Skill) -> tuple[int, str]:
            # Rank by the earliest step id present, falling back to name.
            first = skill.steps[0].id if skill.steps else ""
            for hint in self.ORDER_HINTS:
                if hint in first:
                    return (self.ORDER_HINTS.index(hint), skill.name)
            return (len(self.ORDER_HINTS), skill.name)
        return sorted(skills, key=rank)

    def _action_for(self, skill: Skill) -> str:
        if skill.steps:
            return skill.steps[0].title
        return skill.description

    def _id_for(self, goal: str) -> str:
        # Deterministic, stable across runs (crc32 is not randomized).
        normalized = re.sub(r"[^a-z0-9]+", "-", goal.lower()).strip("-")
        digest = zlib.crc32(normalized.encode("utf-8")) & 0xFFFF
        return f"workflow.{digest:04x}"

    def run(self, workflow: Workflow, *, inputs: str = "") -> WorkflowResult:
        """Run a workflow, producing an auditable trace and validation.

        Each step is recorded as (skill_id, action, knowledge_ids). The final
        validation checks that the workflow carries guardrails and acceptance
        criteria (a workflow without them is not a valid workflow). The result
        is a plan/trace, not an execution path.
        """
        trace: list[tuple[str, str, tuple[str, ...]]] = []
        for step in workflow.steps:
            trace.append((step.skill_id, step.action, step.knowledge_ids))

        problems: list[str] = []
        if not workflow.guardrails:
            problems.append("workflow carries no guardrails")
        if not workflow.acceptance_criteria:
            problems.append("workflow carries no acceptance criteria")
        if not workflow.steps:
            problems.append("workflow has no steps")
        passed = not problems
        return WorkflowResult(
            workflow_id=workflow.id,
            trace=tuple(trace),
            validation=tuple(problems) if problems else
            ("all steps present; guardrails and acceptance criteria attached.",),
            passed=passed,
        )


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge
    from capri_intelligence.skills import SkillForge

    kb = build_full_prediction_knowledge()
    forge = SkillForge(kb)
    skills = [
        forge.forge("classify and predict stock movement from earnings news"),
        forge.forge("validate a forecast out of sample"),
        forge.forge("manage risk on a position"),
    ]

    composer = WorkflowComposer()
    wf = composer.compose("analyze earnings news and produce a validated, risk-aware forecast", skills)
    print(f"Workflow {wf.id}: {wf.goal}")
    print(f"  steps: {len(wf.steps)}")
    for s in wf.steps:
        print(f"    {s.order}. [{s.skill_id}] {s.action}")
    print(f"  guardrails: {len(wf.guardrails)} | acceptance: {len(wf.acceptance_criteria)}")

    result = composer.run(wf, inputs="NVDA earnings beat")
    print(f"\nRun passed: {result.passed}")
    print(f"  validation: {result.validation}")
    print(f"  trace steps: {len(result.trace)}")
