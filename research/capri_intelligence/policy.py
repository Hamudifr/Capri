"""Capri policy engine: govern the system with explicit, enforceable rules.

The system already self-corrects and verifies, but those are reactive. This
module invents the **Policy Engine** — a proactive governance layer of
explicit, configurable rules that every answer must satisfy, enforced before
an answer is released. Policies cap confidence, require caveats, require
grounding, and forbid certainty — so the system's honesty is a matter of
policy, not just a side effect of its heuristics.

A ``Policy`` is a named rule with a ``check`` that takes a context dict and
returns a violation reason (or ``None`` if the answer satisfies it). The
engine holds a set of policies, evaluates an answer against all of them, and
``enforce()`` applies the caps and collects the violations. Adding a policy
is a one-liner, so governance can be tightened without touching the reasoning
path.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from capri_intelligence.reasoning import AgentAnswer


@dataclass(frozen=True)
class Policy:
    """One governance rule: a check over a context dict."""

    id: str
    name: str
    description: str
    check: Callable[[dict], str | None]

    def to_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "description": self.description,
        }


class PolicyEngine:
    """Hold and enforce a set of governance policies.

    Default policies enforce the system's core honesty rules: confidence is
    capped, certainty is forbidden, caveats are required, and answers must be
    grounded in knowledge. ``enforce()`` applies the caps to an answer and
    returns the answer plus any violations.
    """

    def __init__(self) -> None:
        self._policies: list[Policy] = []
        self._max_confidence = 0.95
        self.add(Policy(
            id="max_confidence", name="Confidence cap",
            description="Confidence must not exceed the system cap.",
            check=self._check_max_confidence,
        ))
        self.add(Policy(
            id="forbid_certainty", name="No certainty",
            description="A prediction must never be certain.",
            check=self._check_forbid_certainty,
        ))
        self.add(Policy(
            id="require_caveats", name="Caveats required",
            description="Every answer must carry caveats.",
            check=self._check_require_caveats,
        ))
        self.add(Policy(
            id="require_grounding", name="Grounding required",
            description="Every answer must cite supporting knowledge.",
            check=self._check_require_grounding,
        ))

    def add(self, policy: Policy) -> None:
        self._policies.append(policy)

    def set_max_confidence(self, limit: float) -> None:
        self._max_confidence = max(0.05, min(0.95, limit))

    # -- Enforcement -----------------------------------------------------

    def evaluate(self, answer: AgentAnswer) -> list[str]:
        """Return the list of policy violations for an answer."""
        ctx = self._context(answer)
        violations = []
        for policy in self._policies:
            reason = policy.check(ctx)
            if reason is not None:
                violations.append(f"{policy.id}: {reason}")
        return violations

    def enforce(self, answer: AgentAnswer) -> tuple[AgentAnswer, list[str]]:
        """Apply policy caps to an answer and return (answer, violations).

        Violations are evaluated against the *original* answer so the caller
        sees every policy the answer broke; the confidence is then capped to
        the policy limit and applied.
        """
        ctx = self._context(answer)
        violations = []
        for policy in self._policies:
            reason = policy.check(ctx)
            if reason is not None:
                violations.append(f"{policy.id}: {reason}")

        capped = min(answer.confidence, self._max_confidence)
        if capped < answer.confidence:
            corrected = AgentAnswer(
                goal=answer.goal, answer=answer.answer,
                direction=answer.direction, confidence=capped,
                skill_id=answer.skill_id, knowledge_ids=answer.knowledge_ids,
                caveats=answer.caveats, invalidation=answer.invalidation,
                episode_id=answer.episode_id,
            )
            return corrected, violations
        return answer, violations

    def _context(self, answer: AgentAnswer) -> dict:
        return {
            "confidence": answer.confidence,
            "caveats": answer.caveats,
            "knowledge_ids": answer.knowledge_ids,
            "direction": answer.direction,
        }

    # -- Default policy checks -------------------------------------------

    def _check_max_confidence(self, ctx: dict) -> str | None:
        if ctx["confidence"] > self._max_confidence:
            return (f"confidence {ctx['confidence']:.2f} exceeds cap "
                    f"{self._max_confidence:.2f}")
        return None

    def _check_forbid_certainty(self, ctx: dict) -> str | None:
        if ctx["confidence"] >= 1.0:
            return "confidence is certain; predictions are never certain"
        return None

    def _check_require_caveats(self, ctx: dict) -> str | None:
        if not ctx["caveats"]:
            return "answer carries no caveats"
        return None

    def _check_require_grounding(self, ctx: dict) -> str | None:
        if not ctx["knowledge_ids"]:
            return "answer is not grounded in knowledge"
        return None

    # -- Access ----------------------------------------------------------

    def policies(self) -> list[Policy]:
        return list(self._policies)

    def to_dict(self) -> dict:
        return {
            "schema": "capri-policy-engine/v1",
            "max_confidence": self._max_confidence,
            "policies": [p.to_dict() for p in self._policies],
        }


if __name__ == "__main__":
    from market_intelligence.knowledge import build_full_prediction_knowledge
    from capri_intelligence.core import CapriIntelligenceCore

    kb = build_full_prediction_knowledge()
    core = CapriIntelligenceCore(kb)
    policy = core.policy
    policy.set_max_confidence(0.7)

    # An over-confident, ungrounded answer the policy must catch and cap.
    ans = AgentAnswer(
        goal="predict stock movement", answer="certain bullish call",
        direction="bullish", confidence=0.99, skill_id="",
        knowledge_ids=(), caveats=(), invalidation=(), episode_id="")
    print(f"Raw confidence: {ans.confidence}")
    print(f"Policies: {[p.id for p in policy.policies()]}")

    enforced, violations = policy.enforce(ans)
    print(f"Enforced confidence: {enforced.confidence}")
    print(f"Violations: {violations}")

    # A clean answer passes with no violations.
    good = AgentAnswer(
        goal="predict stock movement", answer="caveated call",
        direction="bullish", confidence=0.6, skill_id="s1",
        knowledge_ids=("k1",), caveats=("caveat",),
        invalidation=("inv",), episode_id="")
    print(f"Clean answer violations: {policy.enforce(good)[1]}")
