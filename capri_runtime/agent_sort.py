"""Agent sort - evidence-backed DAILY/LIBRARY classification, deterministic.

ECC's ``agent-sort`` skill trims a large bundle to what a project actually needs
by classifying components (skills, commands, rules, hooks, extras) into two
buckets - ``DAILY`` (load every session) and ``LIBRARY`` (keep accessible but
not loaded by default) - using **evidence from the actual codebase** rather than
generic preference. Its buildable core is that **classification model**: each
component carries a path, a type, and the repo evidence that matches it, and a
deterministic decision function promotes to DAILY when the evidence clearly
matches an active stack or the component is general enough for every session,
and demotes to LIBRARY when it is off-stack or adds context overhead.

This module turns that into a deterministic model. `Component` captures one
candidate surface (path, type, evidence). `Bucket` holds the two buckets.
`classify_component` decides a bucket from the evidence: DAILY when the
component's evidence is non-empty (the matching stack is active in the repo) or
the component is marked general; otherwise LIBRARY. `build_evidence_table`
turns a list of `Component`s into a deterministic DAILY/LIBRARY split,
preserving input order, and returns a `ClassificationPlan` with the DAILY and
LIBRARY lists plus counts. `verify_plan` checks a plan against expected
counts and returns a report.

The point is that "does this repo actually use this component?" becomes a
computed, evidence-backed classification rather than a hand-curated guess.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class AgentSortError(ValueError):
    """agent-sort input violates the contract."""


DAILY = "DAILY"
LIBRARY = "LIBRARY"
BUCKETS = (DAILY, LIBRARY)


@dataclass(frozen=True, slots=True)
class Component:
    """One candidate surface with its repo evidence.

    ``evidence`` is the citation backing the decision (a concrete repo fact);
    ``matched`` records whether the repo evidence confirms the matching stack
    is active. A component is promoted to DAILY only when its stack is matched
    and its evidence is cited, or when it is general enough for every session.
    """

    path: str
    type: str
    evidence: str = ""
    matched: bool = False
    general: bool = False

    def __post_init__(self) -> None:
        if type(self.path) is not str or not self.path.strip():
            raise AgentSortError("path must be a non-empty string")
        if contains_surrogate(self.path):
            raise AgentSortError("path contains invalid Unicode")
        if type(self.type) is not str or not self.type.strip():
            raise AgentSortError("type must be a non-empty string")
        if type(self.evidence) is not str:
            raise AgentSortError("evidence must be a string")
        if type(self.matched) is not bool:
            raise AgentSortError("matched must be a bool")
        if type(self.general) is not bool:
            raise AgentSortError("general must be a bool")


@dataclass(frozen=True, slots=True)
class ClassificationPlan:
    """The DAILY/LIBRARY split of a set of components."""

    daily: tuple
    library: tuple

    @property
    def daily_count(self) -> int:
        return len(self.daily)

    @property
    def library_count(self) -> int:
        return len(self.library)

    @property
    def total(self) -> int:
        return len(self.daily) + len(self.library)


def classify_component(component: Component) -> str:
    """Decide a component's bucket from its evidence.

    DAILY when the component's matching stack is confirmed by repo evidence
    (``matched`` true with a non-empty citation) or the component is general
    enough for every session; otherwise LIBRARY.
    """
    if type(component) is not Component:
        raise AgentSortError("component must be a Component")
    if component.general:
        return DAILY
    if component.matched and component.evidence.strip():
        return DAILY
    return LIBRARY


def build_evidence_table(components) -> ClassificationPlan:
    """Build a DAILY/LIBRARY plan from a sequence of `Component`s."""
    if isinstance(components, (str, bytes)) or type(components) is not tuple \
            and type(components) is not list:
        raise AgentSortError("components must be a tuple/list of Component")
    daily, library = [], []
    for c in components:
        if type(c) is not Component:
            raise AgentSortError("components must be Component instances")
        (daily if classify_component(c) == DAILY else library).append(c)
    return ClassificationPlan(tuple(daily), tuple(library))


def verify_plan(plan, expected_daily, expected_library) -> dict:
    """Verify a plan against expected counts; return a report."""
    if type(plan) is not ClassificationPlan:
        raise AgentSortError("plan must be a ClassificationPlan")
    if type(expected_daily) is not int or type(expected_library) is not int:
        raise AgentSortError("expected counts must be ints")
    daily_ok = plan.daily_count == expected_daily
    library_ok = plan.library_count == expected_library
    return {
        "daily_ok": daily_ok,
        "library_ok": library_ok,
        "ok": daily_ok and library_ok,
    }
