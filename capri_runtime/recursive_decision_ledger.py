"""Recursive decision ledger - the marked rollout + promotion gate, made deterministic.

ECC's ``recursive-decision-ledger`` skill runs repeated rollouts while keeping
an append-only decision ledger of trials, marks, coherence checks, and
promotion gates. Its buildable core is that **ledger**: each rollout records
candidates with decision marks, a **coherence mark** (ensemble / recursive /
latest match against the prior winner), and a **promotion gate** that promotes
a candidate only when it beats the prior accepted winner on the metric, the
coherence checks pass, the evidence is durable, and - critically - the live
action has been explicitly approved (recursive confidence never auto-approves
a live/destructive step).

This module turns that into a deterministic, count-backed ledger. `Candidate`
captures one candidate with its metric score. `Rollout` captures one rollout's
candidates, the prior winner's score, the coherence marks, and whether the
live action was explicitly approved, and computes its **promotion verdict** -
promoted only when the top candidate beats the prior winner, the coherence
marks all hold, and live approval is present. `DecisionLedger` records
rollouts in a bounded FIFO, tracks the **accepted winner** across rollouts, and
applies the promotion gate so the winner only advances on a valid promotion.

The point is that "should this candidate be promoted?" becomes a computed gate
against explicit marks and scores - with the safety rule that recursive
confidence alone never promotes a live action. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class DecisionLedgerError(ValueError):
    """Recursive-decision-ledger input violates the bounded contract."""


class DecisionMark:
    """The decision marks a candidate can carry."""

    ACCEPT = "accept"
    WATCH = "watch"
    REJECT = "reject"
    DECAY_WATCH = "decay_watch"
    NEEDS_REPLAY = "needs_replay"

    ALL = frozenset((ACCEPT, WATCH, REJECT, DECAY_WATCH, NEEDS_REPLAY))


@dataclass(frozen=True, slots=True)
class Candidate:
    """One candidate with its metric score."""

    id: str
    score: float

    def __post_init__(self) -> None:
        if type(self.id) is not str or not self.id.strip() or len(self.id) > 128:
            raise DecisionLedgerError("id is invalid")
        if contains_surrogate(self.id):
            raise DecisionLedgerError("id contains invalid Unicode")
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)):
            raise DecisionLedgerError("score must be a number")


@dataclass(frozen=True, slots=True)
class Rollout:
    """One rollout: candidates, prior-winner score, coherence, live approval."""

    rollout_id: str
    candidates: tuple
    prior_winner_score: float
    ensemble_match: bool
    recursive_match: bool
    latest_match: bool
    live_approved: bool

    def __post_init__(self) -> None:
        if type(self.rollout_id) is not str or not self.rollout_id.strip() \
                or len(self.rollout_id) > 128:
            raise DecisionLedgerError("rollout_id is invalid")
        if type(self.candidates) is not tuple or not self.candidates \
                or any(type(c) is not Candidate for c in self.candidates):
            raise DecisionLedgerError("candidates must be a non-empty tuple of Candidate")
        if isinstance(self.prior_winner_score, bool) or not isinstance(
                self.prior_winner_score, (int, float)):
            raise DecisionLedgerError("prior_winner_score must be a number")
        for name in ("ensemble_match", "recursive_match", "latest_match",
                     "live_approved"):
            if not isinstance(getattr(self, name), bool):
                raise DecisionLedgerError(f"{name} must be a boolean")

    @property
    def top_candidate(self) -> Candidate:
        """The candidate with the highest score (ties broken by id)."""
        return max(self.candidates, key=lambda c: (c.score, c.id))

    @property
    def top_score(self) -> float:
        return self.top_candidate.score

    @property
    def beats_prior(self) -> bool:
        return self.top_score > self.prior_winner_score

    @property
    def coherence_holds(self) -> bool:
        return self.ensemble_match and self.recursive_match and self.latest_match

    @property
    def promoted(self) -> bool:
        """Promoted only if it beats the prior winner, coherence holds, and
        the live action was explicitly approved."""
        return self.beats_prior and self.coherence_holds and self.live_approved


@dataclass(frozen=True, slots=True)
class PromotionVerdict:
    """The promotion decision for a rollout, with its reason."""

    rollout_id: str
    promoted: bool
    winner_id: str
    reason: str

    def __post_init__(self) -> None:
        if type(self.rollout_id) is not str or not self.rollout_id.strip():
            raise DecisionLedgerError("rollout_id is invalid")
        if not isinstance(self.promoted, bool):
            raise DecisionLedgerError("promoted must be a boolean")


@dataclass(slots=True)
class DecisionLedger:
    """A bounded FIFO ledger of rollouts tracking the accepted winner."""

    max_rollouts: int = 32
    _rollouts: list = field(default_factory=list)
    _accepted_winner: Candidate | None = None

    def __post_init__(self) -> None:
        if isinstance(self.max_rollouts, bool) or not isinstance(self.max_rollouts, int) \
                or not 1 <= self.max_rollouts <= 256:
            raise DecisionLedgerError("max_rollouts must be an integer from 1 through 256")

    @property
    def accepted_winner(self):
        return self._accepted_winner

    @property
    def rollouts(self) -> tuple:
        return tuple(self._rollouts)

    def record(self, rollout: Rollout) -> PromotionVerdict:
        """Record a rollout, apply the promotion gate, and advance the winner.

        The accepted winner advances only when the rollout is promoted; the
        new winner's score becomes the prior-winner score for the next
        rollout. A non-promoted rollout leaves the winner unchanged.
        """
        if type(rollout) is not Rollout:
            raise DecisionLedgerError("rollout must be a Rollout")
        self._rollouts.append(rollout)
        if len(self._rollouts) > self.max_rollouts:
            del self._rollouts[: len(self._rollouts) - self.max_rollouts]

        if rollout.promoted:
            self._accepted_winner = rollout.top_candidate
            return PromotionVerdict(rollout.rollout_id, True,
                                    rollout.top_candidate.id,
                                    "beats prior winner, coherence holds, live approved")
        # Diagnose why promotion failed, in priority order.
        if not rollout.live_approved:
            reason = "live action not explicitly approved"
        elif not rollout.coherence_holds:
            reason = "coherence marks do not all hold"
        elif not rollout.beats_prior:
            reason = "top candidate does not beat the prior winner"
        else:
            reason = "promotion gate not satisfied"
        winner_id = (self._accepted_winner.id if self._accepted_winner
                     else rollout.top_candidate.id)
        return PromotionVerdict(rollout.rollout_id, False, winner_id, reason)
