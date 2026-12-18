"""Swarm skill learning — proven dispatch outcomes improve fleet skills.

A swarm that routes by capability alone is static. This module closes the
**long-horizon self-improvement** loop: every dispatched task's verified outcome
updates the skill confidence of the ``(agent, capability)`` pair it exercised,
so over time the dispatcher prefers the agent that has actually *proven* itself
at the capability — not just one that claims to have it.

The update rule honours the same never-inflate discipline as the proof layer:

- **verified** outcome: raises the skill toward the reported confidence, bounded
  by an exponential moving average (it never exceeds the evidence it saw).
- **refuted** outcome: halves the skill (evidence against the agent).
- **unverified / partial** outcome: no change — absence of proof is not proof.

Skills are per-(agent, capability), so a generalist proven at ``code`` does not
inflate its ``math`` skill. The ledger is data-only and offline.
"""
from __future__ import annotations

from collections import defaultdict

from capri_core.validation import contains_surrogate
from .swarm import SwarmError, SwarmTask, _text  # reuse bounded-text validation


class SwarmLearningError(ValueError):
    """Swarm learning input violates the bounded contract."""


# A single agent/capability slot tracks an exponential moving average plus the
# count of verified updates observed (for confidence in the average itself).
_DEFAULT_SKILL = 0.0


def _agent_id(value: object) -> str:
    """Validate an agent id, translating the shared text error to this module's."""
    try:
        return _text(value, "agent_id", 128)
    except SwarmError as exc:
        raise SwarmLearningError(str(exc)) from None


def _capability(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > 64:
        raise SwarmLearningError("capability is invalid")
    if contains_surrogate(value):
        raise SwarmLearningError("capability contains invalid Unicode")
    return value.strip()


class SwarmSkillLedger:
    """Track and update per-(agent, capability) skill confidences."""

    def __init__(self) -> None:
        # key: (agent_id, capability) -> [ema, verified_count]
        self._skills: dict[tuple[str, str], list] = defaultdict(
            lambda: [_DEFAULT_SKILL, 0]
        )

    # ------------------------------------------------------------- queries
    def skill(self, agent_id: str, capability: str) -> float:
        """Current skill confidence for an (agent, capability) pair."""
        _agent_id(agent_id)
        cap = _capability(capability)
        ema, _ = self._skills.get((agent_id, cap), [_DEFAULT_SKILL, 0])
        return round(ema, 3)

    def agent_skills(self, agent_id: str) -> dict[str, float]:
        """All known skills for an agent, as {capability: confidence}."""
        _agent_id(agent_id)
        return {
            cap: round(ema, 3)
            for (aid, cap), (ema, _) in self._skills.items()
            if aid == agent_id
        }

    def ranked_agents(self, task: SwarmTask, agents) -> list:
        """Rank capable agents for a task: skill desc, caps desc, id asc."""
        cap = task.required_capability
        eligible = [a for a in agents if cap in a.capabilities]
        return sorted(
            eligible,
            key=lambda a: (
                -self.skill(a.agent_id, cap),
                -len(a.capabilities),
                a.agent_id,
            ),
        )

    # --------------------------------------------------------------- updates
    def record(
        self,
        agent_id: str,
        capability: str,
        *,
        verified: bool = False,
        refuted: bool = False,
        confidence: float = 0.0,
    ) -> float:
        """Update a skill from a dispatch outcome. Returns the new confidence.

        ``verified`` raises the skill toward ``confidence`` (EMA-bounded).
        ``refuted`` halves it. Neither flag set is a no-op. The two flags are
        mutually exclusive; ``confidence`` is ignored unless ``verified``.
        """
        _agent_id(agent_id)
        cap = _capability(capability)
        if verified and refuted:
            raise SwarmLearningError("a result cannot be both verified and refuted")

        slot = self._skills[(agent_id, cap)]
        ema, count = slot

        if verified:
            if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
                raise SwarmLearningError("confidence must be between zero and one")
            if count == 0:
                # First proven result: the evidence is the confidence itself.
                new = float(confidence)
            else:
                # Exponential moving average: proven evidence raises the skill
                # but the observed confidence is the ceiling — never inflate
                # past it.
                alpha = 0.2
                new = (1 - alpha) * ema + alpha * float(confidence)
                new = min(new, float(confidence))
            slot[0] = new
            slot[1] = count + 1
        elif refuted:
            # Evidence against the agent: halve the skill, floored at zero.
            slot[0] = ema * 0.5
        else:
            # No proof either way: no change.
            pass
        return round(slot[0], 3)

    def record_result(self, agent_id: str, task: SwarmTask, report) -> float | None:
        """Update from a dispatch result's proof report. No-op if unassigned."""
        if report is None:
            return None
        return self.record(
            agent_id, task.required_capability,
            verified=report.status == "verified",
            refuted=report.status == "refuted",
            confidence=report.suggested_confidence,
        )

    def snapshot(self) -> dict[str, dict[str, float]]:
        """A plain, serialisable view of all skills: {agent: {cap: confidence}}."""
        return {
            aid: {cap: round(ema, 3)}
            for (aid, cap), (ema, _) in self._skills.items()
        }


def combine_learning(ledger: SwarmSkillLedger, outcome) -> None:
    """Feed every assigned, verified result of a swarm outcome into the ledger.

    Refuted results are recorded too (they reduce the skill). This is the
    end-of-swarm hook: call it after ``SwarmDispatcher.dispatch`` to let the
    fleet learn from the round.
    """
    for result in outcome.results:
        if result.agent_id is None:
            continue
        ledger.record_result(result.agent_id, result.task, result.proof)
