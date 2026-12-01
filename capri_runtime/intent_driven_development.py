"""Intent-driven development - the acceptance-criteria spec + verifier, deterministic.

ECC's ``intent-driven-development`` skill turns ambiguous or high-impact changes
into scoped, **verifiable acceptance criteria** before implementation: each
criterion describes a starting condition, trigger, expected outcome, prohibited
side effect, verification method, and priority, with no vague words like
"correctly" or "securely" standing in for evidence. Its buildable core is that
**spec + verifier**: an `IntentSpec` holding a goal, scope boundaries,
assumptions, and a set of observable `AcceptanceCriterion`s, and a
`verify_spec` that checks a change's results against the criteria and returns a
verdict (PASS / FAIL / PARTIAL).

This module turns that into a deterministic model. `AcceptanceCriterion`
captures one observable criterion (id, scenario, action, expected, must_not,
verification, priority) and rejects vague language in the expected outcome and
verification method, so a criterion must be testable. `IntentSpec` holds the
goal, in-scope, out-of-scope, assumptions, and the criteria (ids unique and
well-formed). `verify_spec` takes a mapping of criterion id to a result
(True / False / "pending") and returns a `SpecReport` with the passed, failed,
and pending criteria and a verdict: FAIL if any required criterion fails, PASS
if all required pass and nothing is pending, else PARTIAL.

The point is that "does this change satisfy the intent?" becomes a computed
verification against observable criteria rather than a vague self-check.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class IntentSpecError(ValueError):
    """Intent-driven-development input violates the contract."""


class Priority:
    REQUIRED = "required"
    OPTIONAL = "optional"

    ALL = frozenset((REQUIRED, OPTIONAL))


# Vague words that must not stand in for observable evidence.
VAGUE_WORDS = frozenset((
    "correctly", "securely", "properly", "appropriately", "efficiently",
    "appropriate", "correct", "secure", "proper", "efficient", "reasonable",
))

_ID_RE = re.compile(r"^AC-\d{3}$")


def _check_text(text, label):
    if type(text) is not str:
        raise IntentSpecError(f"{label} must be a string")
    if contains_surrogate(text):
        raise IntentSpecError(f"{label} contains invalid Unicode")


def _check_no_vague(text, label):
    _check_text(text, label)
    lowered = text.lower()
    for word in VAGUE_WORDS:
        # match the word as a whole token, not as a substring of another word
        if re.search(rf"\b{word}\b", lowered):
            raise IntentSpecError(
                f"{label} must be observable; vague word '{word}' is not allowed")


@dataclass(frozen=True, slots=True)
class AcceptanceCriterion:
    """One observable acceptance criterion."""

    id: str
    scenario: str
    action: str
    expected: str
    must_not: str = ""
    verification: str = ""
    priority: str = Priority.REQUIRED

    def __post_init__(self) -> None:
        if type(self.id) is not str or not _ID_RE.match(self.id):
            raise IntentSpecError("id must match AC-NNN")
        if self.priority not in Priority.ALL:
            raise IntentSpecError("priority is invalid")
        _check_text(self.scenario, "scenario")
        _check_text(self.action, "action")
        _check_no_vague(self.expected, "expected")
        _check_text(self.must_not, "must_not")
        _check_no_vague(self.verification, "verification")


@dataclass(frozen=True, slots=True)
class IntentSpec:
    """A scoped intent with a goal, boundaries, assumptions, and criteria."""

    goal: str
    criteria: tuple
    in_scope: tuple = ()
    out_of_scope: tuple = ()
    assumptions: tuple = ()

    def __post_init__(self) -> None:
        _check_text(self.goal, "goal")
        if not self.goal.strip():
            raise IntentSpecError("goal must not be empty")
        if type(self.criteria) is not tuple or not self.criteria or any(
                type(c) is not AcceptanceCriterion for c in self.criteria):
            raise IntentSpecError("criteria must be a non-empty tuple of AcceptanceCriterion")
        ids = [c.id for c in self.criteria]
        if len(set(ids)) != len(ids):
            raise IntentSpecError("criterion ids must be unique")
        for seq, name in (("in_scope", self.in_scope), ("out_of_scope", self.out_of_scope),
                          ("assumptions", self.assumptions)):
            if type(name) is not tuple or any(not isinstance(x, str) for x in name):
                raise IntentSpecError(f"{seq} must be a tuple of str")


@dataclass(frozen=True, slots=True)
class SpecReport:
    """The verification of a spec against a set of results."""

    passed: tuple
    failed: tuple
    pending: tuple
    verdict: str

    @property
    def is_pass(self) -> bool:
        return self.verdict == "PASS"


def verify_spec(spec: IntentSpec, results) -> SpecReport:
    """Verify a spec against a mapping of criterion id -> result.

    ``results`` maps each criterion id to True (passed), False (failed), or
    "pending". The verdict is FAIL if any required criterion failed, PASS if
    every required criterion passed and nothing is pending, else PARTIAL.
    """
    if type(spec) is not IntentSpec:
        raise IntentSpecError("spec must be an IntentSpec")
    if type(results) is not dict:
        raise IntentSpecError("results must be a dict")

    passed, failed, pending = [], [], []
    for c in spec.criteria:
        if c.id not in results:
            pending.append(c.id)
            continue
        res = results[c.id]
        if res is True:
            passed.append(c.id)
        elif res is False:
            failed.append(c.id)
        elif res == "pending":
            pending.append(c.id)
        else:
            raise IntentSpecError(
                f"result for {c.id} must be True, False, or 'pending'")

    required_failed = [cid for cid in failed
                       if next(c for c in spec.criteria if c.id == cid).priority
                       == Priority.REQUIRED]
    if required_failed:
        verdict = "FAIL"
    elif not pending and not failed:
        verdict = "PASS"
    else:
        verdict = "PARTIAL"
    return SpecReport(tuple(passed), tuple(failed), tuple(pending), verdict)
