"""Council verdict synthesis - four-voice decision with dissent, deterministic.

ECC's ``council`` skill convenes four advisors for ambiguous decisions - the
in-context voice plus Skeptic, Pragmatist, and Critic subagents - and
synthesizes a verdict that **always includes the strongest dissent**, names the
consensus, and runs a **premise check** (did the Skeptic challenge the question
itself). The value is not unanimity; it is making the disagreement legible before
choosing.

This module turns that into a deterministic model. `VOICES` is the four-voice
panel (Architect, Skeptic, Pragmatist, Critic) with each voice's lens.
`VoicePosition` captures one voice's stance on the decision: a role, a position
statement, a stance ("for" / "against" / "conditional"), reasoning, the biggest
risk, and a surprise the other voices may miss. `council_verdict` takes the four
`VoicePosition`s and returns a `CouncilVerdict`:

- **recommendation** - the majority stance, with a deterministic tie-break
  (for > conditional > against);
- **consensus** - the stance the majority aligns on, and how many voices hold
  it;
- **strongest_dissent** - the tuple of positions whose stance differs from the
  majority (the dissenters), always surfaced even when rejected;
- **premise_challenged** - whether the Skeptic is among the dissenters, i.e.
  whether the Skeptic challenged the question or its framing.

The point is that "what is the council's verdict, and what is the strongest
dissent?" becomes a computed synthesis rather than a hand-written summary.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class CouncilError(ValueError):
    """council verdict input violates the contract."""


VOICES = (
    ("architect", "correctness, maintainability, long-term implications"),
    ("skeptic", "premise challenge, simplification, assumption breaking"),
    ("pragmatist", "shipping speed, user impact, operational reality"),
    ("critic", "edge cases, downside risk, failure modes"),
)
VOICE_NAMES = tuple(name for name, _ in VOICES)

STANCES = ("for", "against", "conditional")
# deterministic tie-break priority for the majority stance
_STANCE_PRIORITY = {"for": 0, "conditional": 1, "against": 2}


def _text(value, label):
    if type(value) is not str:
        raise CouncilError(f"{label} must be a string")
    if contains_surrogate(value):
        raise CouncilError(f"{label} contains invalid Unicode")


def _str_tuple(value, label):
    if isinstance(value, (str, bytes)) or type(value) is not tuple \
            and type(value) is not list:
        raise CouncilError(f"{label} must be a tuple/list of str")
    return tuple(value)


@dataclass(frozen=True, slots=True)
class VoicePosition:
    """One voice's stance on the decision."""

    role: str
    position: str
    stance: str
    reasoning: tuple = ()
    risk: str = ""
    surprise: str = ""

    def __post_init__(self) -> None:
        if self.role not in VOICE_NAMES:
            raise CouncilError(f"role must be one of {VOICE_NAMES}")
        _text(self.position, "position")
        if not self.position.strip():
            raise CouncilError("position must not be empty")
        if self.stance not in STANCES:
            raise CouncilError(f"stance must be one of {STANCES}")
        reasoning = _str_tuple(self.reasoning, "reasoning")
        if any(contains_surrogate(x) for x in reasoning):
            raise CouncilError("reasoning contains invalid Unicode")
        for label, value in (("risk", self.risk), ("surprise", self.surprise)):
            _text(value, label)


@dataclass(frozen=True, slots=True)
class CouncilVerdict:
    """The synthesized verdict: recommendation, consensus, dissent, premise check."""

    recommendation: str
    consensus_stance: str
    consensus_count: int
    strongest_dissent: tuple
    premise_challenged: bool


def council_verdict(positions) -> CouncilVerdict:
    """Synthesize a verdict from the four voice positions."""
    if isinstance(positions, (str, bytes)) or type(positions) is not tuple \
            and type(positions) is not list:
        raise CouncilError("positions must be a tuple/list of VoicePosition")
    items = []
    for p in positions:
        if type(p) is not VoicePosition:
            raise CouncilError("positions must be VoicePosition instances")
        items.append(p)

    roles_present = {p.role for p in items}
    if roles_present != set(VOICE_NAMES):
        raise CouncilError(
            f"council requires all four voices; missing: "
            f"{sorted(set(VOICE_NAMES) - roles_present)}")

    # count stances
    counts = {s: 0 for s in STANCES}
    for p in items:
        counts[p.stance] += 1
    # majority with deterministic tie-break
    best = min(STANCES, key=lambda s: (-counts[s], _STANCE_PRIORITY[s]))
    recommendation = best
    consensus_count = counts[best]

    dissenters = tuple(p for p in items if p.stance != best)
    premise_challenged = any(p.role == "skeptic" for p in dissenters)

    return CouncilVerdict(
        recommendation=best,
        consensus_stance=best,
        consensus_count=consensus_count,
        strongest_dissent=dissenters,
        premise_challenged=premise_challenged,
    )
