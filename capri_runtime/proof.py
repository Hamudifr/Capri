"""Proof-carrying verification — the runtime proof-optimization layer.

Implements the "proof optimization" philosophy from the Agent Intelligence
Vision (docs/AGENT_INTELLIGENCE_VISION.md §3): a claim that matters should
carry the *evidence* that it is right, not just the claim. This module provides
deterministic, offline **domain verifiers** that check a claim against its
evidence and return a proof report.

The guiding rule, mirrored from the claim verifier in
``research/capri_intelligence/claims.py``: **verification only constrains,
never inflates.** A verified claim's suggested confidence is at most its own
confidence — the verifier pulls claims back toward what the evidence actually
supports.

Domain verifiers shipped here:

* ``NumericProofVerifier`` — checks a numeric claim by cross-checking against an
  independent recomputation within a tolerance (math / data-science proof).
* ``CodeInvariantVerifier`` — checks structural code claims (a function exists,
  an import is present, no placeholder markers) against source text (coding
  proof; the committed test suite remains the ultimate gate).
* ``FactConsistencyVerifier`` — checks a logical claim against the durable fact
  foundation (:class:`.fact_extraction.FactLedger`) so a claim that contradicts
  a known fact is refuted, not accepted (logical / consistency proof).

Only the Python standard library is used. Verifiers are deterministic and
offline; they never execute arbitrary code or make network calls.
"""
from __future__ import annotations

import re
import zlib
from dataclasses import dataclass
from typing import Protocol

from capri_core.validation import contains_surrogate


class ProofError(ValueError):
    """Proof claim or report violates the bounded contract."""


# Proof outcomes, ordered from most to least trustworthy.
VERIFIED = "verified"
PARTIAL = "partial"
REFUTED = "refuted"
UNVERIFIABLE = "unverifiable"
PROOF_STATUSES = frozenset({VERIFIED, PARTIAL, REFUTED, UNVERIFIABLE})

# Claim families with a registered verifier.
CLAIM_TYPES = frozenset({"numeric", "code", "logical"})

_TOKEN_RE = re.compile(r"[\w-]{2,}", re.UNICODE)

_MAX_STATEMENT = 4000
_MAX_SOURCE = 2048
_MAX_EVIDENCE = 20
_MAX_EVIDENCE_REF = 200
_MAX_TAGS = 20
_MAX_TAG = 64
_MAX_SUBJECT = 200
_MAX_PREDICATE = 120
_MAX_VALUE = 20_000


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise ProofError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise ProofError(f"{field_name} contains invalid Unicode")
    return value


def _confidence(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ProofError("confidence must be a number")
    if not 0.0 <= float(value) <= 1.0:
        raise ProofError("confidence must be between zero and one")
    return float(value)


def proof_id_for(statement: str) -> str:
    """Deterministic proof-claim id (stable across runs)."""
    normalized = re.sub(r"[^a-z0-9]+", "-", statement.lower())
    digest = zlib.crc32(normalized.encode("utf-8")) & 0xFFFF
    return f"proof.{digest:04x}"


@dataclass(frozen=True, slots=True)
class ProofClaim:
    """A claim that should carry the evidence proving it."""

    statement: str
    claim_type: str
    confidence: float
    source: str = "agent"
    evidence: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    # Optional structured handles used by the logical / numeric verifiers.
    subject: str = ""
    predicate: str = ""
    value: str = ""
    claim_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "statement", _text(self.statement, "statement", _MAX_STATEMENT))
        if type(self.claim_type) is not str or self.claim_type not in CLAIM_TYPES:
            raise ProofError("claim_type is unsupported")
        object.__setattr__(self, "confidence", _confidence(self.confidence))
        object.__setattr__(self, "source", _text(self.source, "source", _MAX_SOURCE))
        if type(self.evidence) is not tuple or len(self.evidence) > _MAX_EVIDENCE:
            raise ProofError("evidence must be a bounded immutable tuple")
        for ref in self.evidence:
            _text(ref, "evidence ref", _MAX_EVIDENCE_REF)
        if type(self.tags) is not tuple or len(self.tags) > _MAX_TAGS:
            raise ProofError("tags must be a bounded immutable tuple")
        for tag in self.tags:
            _text(tag, "tag", _MAX_TAG)
        object.__setattr__(self, "subject", _text(self.subject, "subject", _MAX_SUBJECT, empty=True))
        object.__setattr__(self, "predicate", _text(self.predicate, "predicate", _MAX_PREDICATE, empty=True))
        object.__setattr__(self, "value", _text(self.value, "value", _MAX_VALUE, empty=True))
        if type(self.claim_id) is not str or len(self.claim_id) > 64:
            raise ProofError("claim_id must be a bounded string")
        if not self.claim_id:
            object.__setattr__(self, "claim_id", proof_id_for(self.statement))


@dataclass(frozen=True, slots=True)
class ProofReport:
    """A verifier's judgment on a claim, with bounded confidence."""

    claim_id: str
    statement: str
    status: str
    score: float
    suggested_confidence: float
    verifier_name: str
    evidence_used: tuple[str, ...] = ()
    problems: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.claim_id) is not str or len(self.claim_id) > 64:
            raise ProofError("claim_id must be a bounded string")
        object.__setattr__(self, "statement", _text(self.statement, "statement", _MAX_STATEMENT, empty=True))
        if type(self.status) is not str or self.status not in PROOF_STATUSES:
            raise ProofError("proof status is unsupported")
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)) or not 0.0 <= float(self.score) <= 1.0:
            raise ProofError("score must be between zero and one")
        object.__setattr__(self, "score", float(self.score))
        object.__setattr__(self, "suggested_confidence", _confidence(self.suggested_confidence))
        _text(self.verifier_name, "verifier_name", 64)
        if type(self.evidence_used) is not tuple:
            raise ProofError("evidence_used must be a tuple")
        if type(self.problems) is not tuple:
            raise ProofError("problems must be a tuple")

    @property
    def passed(self) -> bool:
        return self.status == VERIFIED


class ProofVerifier(Protocol):
    name: str

    def verify(self, claim: ProofClaim, ctx: dict) -> ProofReport:
        ...


def _report(
    claim: ProofClaim,
    verifier_name: str,
    status: str,
    score: float,
    problems: tuple[str, ...] = (),
    evidence_used: tuple[str, ...] = (),
) -> ProofReport:
    """Build a report; suggested confidence is capped at the claim's own."""
    if status == VERIFIED:
        suggested = min(claim.confidence, round(score, 3))
    elif status == REFUTED:
        suggested = min(0.1, round(score, 3))
    elif status == PARTIAL:
        suggested = min(claim.confidence, round(score, 3))
    else:  # unverifiable
        suggested = 0.0
    return ProofReport(
        claim_id=claim.claim_id,
        statement=claim.statement,
        status=status,
        score=round(score, 3),
        suggested_confidence=suggested,
        verifier_name=verifier_name,
        evidence_used=evidence_used,
        problems=problems,
    )


# ---------------------------------------------------------------------------
# Domain verifiers
# ---------------------------------------------------------------------------

class NumericProofVerifier:
    """Cross-check a numeric claim against an independent recomputation.

    ``ctx`` keys:
      * ``expected``  — the value the claim asserts (number).
      * ``independent`` — the value from an independent method (number).
      * ``tolerance`` — max acceptable absolute difference (default 1e-9).
    """

    name = "numeric"

    def verify(self, claim: ProofClaim, ctx: dict) -> ProofReport:
        try:
            expected = float(ctx["expected"])
            independent = float(ctx["independent"])
        except (KeyError, TypeError, ValueError) as exc:
            return _report(
                claim, self.name, UNVERIFIABLE, 0.0,
                problems=(f"missing or non-numeric numeric evidence: {exc}",),
            )
        tol = float(ctx.get("tolerance", 1e-9))
        diff = abs(expected - independent)
        if diff <= tol:
            # Full agreement: support equals agreement strength.
            score = 1.0
            return _report(claim, self.name, VERIFIED, score,
                           evidence_used=claim.evidence)
        # Disagreement refutes the claim; support drops with the error.
        score = max(0.0, 1.0 - (diff / max(tol, 1e-12)) * 0.5)
        return _report(
            claim, self.name, REFUTED, score,
            problems=(
                f"expected {expected} disagrees with independent {independent} "
                f"(diff {diff:.3g} > tolerance {tol:.3g})",
            ),
            evidence_used=claim.evidence,
        )


class CodeInvariantVerifier:
    """Verify structural code claims against source text.

    ``ctx`` keys:
      * ``source`` — the code text to inspect.
      * ``functions`` — iterable of function names that must exist.
      * ``imports`` — iterable of import strings that must be present.
      * ``forbidden`` — iterable of marker strings that must NOT appear
        (e.g. placeholder/TODO markers that would disqualify the proof).

    A claim is VERIFIED only when every requested invariant holds; missing
    invariants make it PARTIAL; a forbidden marker refutes it.
    """

    name = "code"

    def verify(self, claim: ProofClaim, ctx: dict) -> ProofReport:
        source = ctx.get("source", "")
        if type(source) is not str:
            return _report(claim, self.name, UNVERIFIABLE, 0.0,
                           problems=("source evidence must be text",))
        problems: list[str] = []
        checks = 0
        passed = 0

        for fn in ctx.get("functions", ()):
            checks += 1
            if re.search(rf"\bdef\s+{re.escape(fn)}\s*\(", source):
                passed += 1
            else:
                problems.append(f"function not found: {fn}")

        for imp in ctx.get("imports", ()):
            checks += 1
            if imp in source:
                passed += 1
            else:
                problems.append(f"import not found: {imp}")

        for marker in ctx.get("forbidden", ()):
            checks += 1
            if marker in source:
                problems.append(f"forbidden marker present: {marker}")
            else:
                passed += 1

        if checks == 0:
            return _report(claim, self.name, UNVERIFIABLE, 0.0,
                           problems=("no code invariants specified",))

        score = passed / checks
        if any("forbidden marker" in p for p in problems):
            return _report(claim, self.name, REFUTED, score,
                           problems=tuple(problems), evidence_used=claim.evidence)
        if passed == checks:
            return _report(claim, self.name, VERIFIED, score,
                           evidence_used=claim.evidence)
        return _report(claim, self.name, PARTIAL, score,
                       problems=tuple(problems), evidence_used=claim.evidence)


class FactConsistencyVerifier:
    """Verify a logical claim against the durable fact foundation.

    ``ctx`` key:
      * ``ledger`` — a :class:`.fact_extraction.FactLedger` (or any object with
        a ``get(subject, predicate)`` returning facts).

    If the claim supplies ``subject`` + ``predicate`` + ``value``, the verifier
    looks up the ledger: a matching fact supports the claim (VERIFIED); a
    fact with a conflicting value refutes it (REFUTED); no relevant fact makes
    it UNVERIFIABLE.
    """

    name = "logical"

    def verify(self, claim: ProofClaim, ctx: dict) -> ProofReport:
        ledger = ctx.get("ledger")
        if not hasattr(ledger, "get"):
            return _report(claim, self.name, UNVERIFIABLE, 0.0,
                           problems=("no fact ledger supplied",))
        if not (claim.subject and claim.predicate):
            return _report(claim, self.name, UNVERIFIABLE, 0.0,
                           problems=("logical claim needs subject and predicate",))

        known = ledger.get(claim.subject, claim.predicate)
        if not known:
            return _report(claim, self.name, UNVERIFIABLE, 0.0,
                           problems=(
                               f"no known fact for '{claim.subject} "
                               f"{claim.predicate}'",
                           ))

        def _norm(v: str) -> str:
            return " ".join(v.casefold().split())

        claim_value = _norm(claim.value) if claim.value else ""
        matching = [f for f in known if _norm(f.value) == claim_value]
        if matching:
            # Strongest supporting fact's confidence bounds the suggestion.
            score = max(f.confidence for f in matching)
            return _report(claim, self.name, VERIFIED, score,
                           evidence_used=tuple(f.fact_id for f in matching))
        # A known fact contradicts the claim.
        score = 1.0 - max(f.confidence for f in known)
        return _report(
            claim, self.name, REFUTED, score,
            problems=(
                f"claim conflicts with known fact(s): "
                f"{', '.join(f.value for f in known)}",
            ),
            evidence_used=tuple(f.fact_id for f in known),
        )


# ---------------------------------------------------------------------------
# Registry + orchestration
# ---------------------------------------------------------------------------

class ProofVerifierRegistry:
    """Maps claim types to their verifier."""

    def __init__(self) -> None:
        self._verifiers: dict[str, ProofVerifier] = {
            "numeric": NumericProofVerifier(),
            "code": CodeInvariantVerifier(),
            "logical": FactConsistencyVerifier(),
        }

    def register(self, claim_type: str, verifier: ProofVerifier) -> None:
        if claim_type not in CLAIM_TYPES:
            raise ProofError("claim_type is unsupported")
        self._verifiers[claim_type] = verifier

    def get(self, claim_type: str) -> ProofVerifier | None:
        return self._verifiers.get(claim_type)

    def verify(self, claim: ProofClaim, ctx: dict) -> ProofReport:
        verifier = self._verifiers.get(claim.claim_type)
        if verifier is None:
            return _report(claim, "none", UNVERIFIABLE, 0.0,
                           problems=(f"no verifier for claim_type {claim.claim_type}",))
        return verifier.verify(claim, ctx)


def verify_claim(claim: ProofClaim, ctx: dict,
                 registry: ProofVerifierRegistry | None = None,
                 *, samples: int | None = None,
                 verifiers=None,
                 calibrator=None,
                 obligations=None,
                 world_check=None) -> ProofReport:
    """Verify a claim with the registry's verifier for its claim_type.

    Two optional consensus modes, layered on the resolved registry verifier:

    * ``samples`` (int) - wrap the resolved verifier in a self-consistency
      pass (see :mod:`capri_runtime.self_consistency`): the verifier runs
      ``samples`` independent passes and a majority vote decides.
    * ``verifiers`` (tuple of verifiers) - run a diversity-of-thought
      consensus (see :mod:`capri_runtime.diversity_consensus`) over the
      provided distinct verifiers, so breadth of independent agreement
      raises the confidence ceiling.

    ``samples=None`` and ``verifiers=None`` (defaults) keep single-pass
    behavior. If both are set, the diversity ensemble is used.

    ``calibrator`` (a :class:`capri_runtime.conformal_calibration.ConformalCalibrator`)
    adds a risk-controlled trust gate: the verdict's ``suggested_confidence``
    is judged against the calibration history, and a verdict the calibrator
    cannot trust is downgraded to ``UNVERIFIABLE`` rather than passed on. The
    current claim is judged against history only, never its own score. The
    verdict is not recorded here - recording requires independent ground truth
    (whether the claim was actually true), which the caller supplies via
    :meth:`ConformalCalibrator.record` once known, closing the online
    conformally-guaranteed calibration loop.

    ``obligations`` (see :mod:`capri_runtime.evidence_obligations`) adds an
    evidence-obligation gate: the claim must discharge its ``MUST``
    obligations to be accepted. A ``VERIFIED`` verdict with an unmet ``MUST``
    obligation is folded down to ``PARTIAL`` (fail-closed). ``RECORD``
    obligations are settled by the claim's own recorded evidence (its
    ``evidence`` refs); ``WORLD`` obligations require an independent
    ``world_check`` against the delivered state and can never be settled by
    the claim's own record - the spoofing resistance. ``world_check`` is a
    callable ``(obligation) -> bool``.
    """
    if type(claim) is not ProofClaim:
        raise ProofError("claim must be a ProofClaim")
    resolved = (registry or ProofVerifierRegistry())
    if verifiers is not None:
        from .diversity_consensus import DiversityConsensusError, DiversityConsensusVerifier
        try:
            report = DiversityConsensusVerifier(tuple(verifiers)).verify(claim, ctx)
        except DiversityConsensusError as exc:
            raise ProofError(str(exc)) from exc
    elif samples is not None:
        from .self_consistency import SelfConsistencyError, SelfConsistencyVerifier
        try:
            report = SelfConsistencyVerifier(resolved, samples=samples).verify(claim, ctx)
        except SelfConsistencyError as exc:
            raise ProofError(str(exc)) from exc
    else:
        report = resolved.verify(claim, ctx)
    return _gated_report(claim, report, calibrator, obligations, world_check)


def _calibrated_report(claim: ProofClaim, report: ProofReport, calibrator) -> ProofReport:
    """Apply the conformal trust gate to a verdict.

    The verdict is judged against the calibrator's existing history of
    ``(confidence, correct)`` outcomes. A positive verdict whose confidence
    the calibrator abstains on is downgraded to ``UNVERIFIABLE``
    (risk-controlled refusal): the evidence is not strong enough to trust at
    the requested risk level.

    The verdict is NOT recorded here. Conformal calibration needs
    independent ground truth (whether the verified claim was actually true),
    which is only known later - after a goal resolves, an evaluation
    resolves, or an external check confirms. Recording the verifier's own
    verdict as "correct" would be circular. The caller records outcomes via
    :meth:`ConformalCalibrator.record` once ground truth is known, closing
    the online calibration loop.
    """
    if calibrator is None:
        return report
    from .conformal_calibration import ConformalCalibrator
    if not isinstance(calibrator, ConformalCalibrator):
        raise ProofError("calibrator must be a ConformalCalibrator")
    # Judge against history only (exchangeability: past outcomes of this
    # verifier/claim family predict the current one).
    if calibrator.calibrated and report.status in (VERIFIED, PARTIAL):
        if not calibrator.is_trusted(report.suggested_confidence):
            problems = tuple(report.problems) + (
                f"verdict confidence {report.suggested_confidence:.3f} not "
                f"trusted by conformal calibrator (risk "
                f"{calibrator.risk_level:.2f})",
            )
            return ProofReport(
                claim_id=claim.claim_id,
                statement=claim.statement,
                status=UNVERIFIABLE,
                score=report.score,
                suggested_confidence=report.suggested_confidence,
                verifier_name=report.verifier_name,
                evidence_used=report.evidence_used,
                problems=problems,
            )
    # The verdict is NOT recorded here. Conformal calibration needs
    # independent ground truth (whether the verified claim was actually
    # true), known only later - after a goal resolves or an evaluation
    # confirms. Recording the verifier's own verdict as "correct" would be
    # circular. The caller records outcomes via ConformalCalibrator.record
    # once ground truth is known, closing the online calibration loop.
    return report


def _gated_report(claim: ProofClaim, report: ProofReport, calibrator,
                  obligations, world_check) -> ProofReport:
    """Apply the evidence-obligation gate, then the conformal trust gate.

    Order: evidence admissibility first (can the claim be accepted at all
    on its obligations?), then confidence trust (is the verdict's confidence
    trustworthy?). Both gates only constrain - they never inflate a verdict.
    """
    report = _obligation_gated_report(claim, report, obligations, world_check)
    return _calibrated_report(claim, report, calibrator)


def _obligation_gated_report(claim: ProofClaim, report: ProofReport,
                             obligations, world_check) -> ProofReport:
    """Apply the fail-closed evidence-obligation gate to a verdict.

    A ``VERIFIED`` verdict whose ``MUST`` obligations are not all discharged
    is folded down to ``PARTIAL`` with a problem note listing the unmet
    obligations. ``RECORD`` obligations are settled by the claim's own
    recorded evidence (its ``evidence`` refs); ``WORLD`` obligations need an
    independent ``world_check`` and are unmet without one. Negative verdicts
    and ``SHOULD`` obligations are left untouched.
    """
    if obligations is None:
        return report
    from .evidence_obligations import EvidenceObligationError, check_obligations
    try:
        ob_report = check_obligations(
            obligations,
            record_evidence={ref: True for ref in claim.evidence},
            world_check=world_check,
        )
    except EvidenceObligationError as exc:
        raise ProofError(str(exc)) from exc
    if report.status == VERIFIED and not ob_report.all_must_discharged:
        unmet = ", ".join(ob.condition for ob in ob_report.unmet_must)
        problems = tuple(report.problems) + (
            f"unmet MUST evidence obligation(s): {unmet}",
        )
        return ProofReport(
            claim_id=claim.claim_id,
            statement=claim.statement,
            status=PARTIAL,
            score=report.score,
            suggested_confidence=report.suggested_confidence,
            verifier_name=report.verifier_name,
            evidence_used=report.evidence_used,
            problems=problems,
        )
    return report
