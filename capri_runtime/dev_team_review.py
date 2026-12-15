"""Dev-team four-lens review - persona reviews + consensus synthesis, deterministic.

ECC's ``dev-team`` skill runs a multi-persona session where four role-based
personas (Product Manager, Architect, Developer, QA) each respond to the same
topic from their own lens in one session, then a **synthesis** is written that
names tensions explicitly rather than averaging conflicting positions - and
specifically flags a concern raised by three or more personas as a **blocking
issue**, not a mere bullet.

This module turns that into a deterministic model. `ROLES` is the preset
four-role panel with each role's lens. `Persona` captures one role and its
lens. `RoleReview` captures one persona's response: a role, a first reaction,
the concerns raised, a first action, and a question for the team.
`synthesize_review` takes the four `RoleReview`s and returns a `TeamSynthesis`:
the roles reviewed, the **consensus concerns** (a normalized concern string
raised by three or more distinct roles, i.e. a blocking issue), the count of
blocking concerns, and whether the panel is **complete** (all four roles
present). The synthesis rule is deterministic: a concern is consensus (and
blocking) only when at least three of the four roles raise it.

The point is that "what does the whole team think, and what must block this?"
becomes a computed consensus across the four lenses rather than a hand-written
summary. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class TeamReviewError(ValueError):
    """dev-team review input violates the contract."""


ROLES = (
    ("pm", "user value, scope, prioritization, definition of done"),
    ("architect", "system design, scalability, technical risk, integration"),
    ("developer", "implementation complexity, effort, edge cases, debt"),
    ("qa", "testability, acceptance criteria, failure modes, regression risk"),
)
ROLE_NAMES = tuple(name for name, _ in ROLES)


@dataclass(frozen=True, slots=True)
class Persona:
    """One review persona: a role and its lens."""

    role: str
    lens: str

    def __post_init__(self) -> None:
        if self.role not in ROLE_NAMES:
            raise TeamReviewError(f"role must be one of {ROLE_NAMES}")
        lens = dict(ROLES)[self.role]
        # keep the lens immutable and canonical
        object.__setattr__(self, "lens", lens)


def _str_tuple(value, label):
    if isinstance(value, (str, bytes)) or type(value) is not tuple \
            and type(value) is not list:
        raise TeamReviewError(f"{label} must be a tuple/list of str")
    return tuple(value)


@dataclass(frozen=True, slots=True)
class RoleReview:
    """One persona's review of the topic."""

    role: str
    first_reaction: str
    concerns: tuple
    first_action: str
    question: str

    def __post_init__(self) -> None:
        if self.role not in ROLE_NAMES:
            raise TeamReviewError(f"role must be one of {ROLE_NAMES}")
        if type(self.first_reaction) is not str:
            raise TeamReviewError("first_reaction must be a string")
        if type(self.first_action) is not str:
            raise TeamReviewError("first_action must be a string")
        if type(self.question) is not str:
            raise TeamReviewError("question must be a string")
        concerns = _str_tuple(self.concerns, "concerns")
        if any(contains_surrogate(x) for x in concerns):
            raise TeamReviewError("concerns contains invalid Unicode")


@dataclass(frozen=True, slots=True)
class TeamSynthesis:
    """The synthesis: roles reviewed, consensus (blocking) concerns, completeness."""

    roles_reviewed: tuple
    consensus_concerns: tuple
    blocking_count: int
    complete: bool

    @property
    def has_blocking(self) -> bool:
        return self.blocking_count > 0


def _normalize(concern: str) -> str:
    return " ".join(concern.strip().lower().split())


def synthesize_review(reviews) -> TeamSynthesis:
    """Synthesize a four-lens review into consensus and blocking concerns.

    A concern is **consensus** (and therefore blocking) when at least three
    distinct roles raise the same normalized concern. ``complete`` is True when
    all four roles are present in the reviews.
    """
    if isinstance(reviews, (str, bytes)) or type(reviews) is not tuple \
            and type(reviews) is not list:
        raise TeamReviewError("reviews must be a tuple/list of RoleReview")
    items = []
    for r in reviews:
        if type(r) is not RoleReview:
            raise TeamReviewError("reviews must be RoleReview instances")
        items.append(r)

    roles_reviewed = tuple(r.role for r in items)
    complete = set(roles_reviewed) == set(ROLE_NAMES)

    # count each normalized concern by distinct role
    by_concern = {}
    for r in items:
        for c in r.concerns:
            key = _normalize(c)
            if not key:
                continue
            by_concern.setdefault(key, set()).add(r.role)

    consensus = tuple(
        (key, sorted(roles))
        for key, roles in sorted(by_concern.items())
        if len(roles) >= 3
    )
    blocking_count = len(consensus)
    return TeamSynthesis(roles_reviewed, consensus, blocking_count, complete)
