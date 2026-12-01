"""Investigation ledger — the OSINT two-record working system, made bounded.

ECC's ``osint-investigation`` skill keeps two compact working records while
investigating from sparse clues: a **Primary-Evidence Queue** (the originals:
ID, source, date, why it matters, status) and a **Hypothesis Ledger** (precise
claim, support, strongest contradiction, lineage, fastest falsifier,
confidence, status). It separates originals from hypotheses, records what could
overturn a claim, and reports uncertainty where verification ends.

This module turns that discipline into a deterministic, count-backed case
ledger. :class:`Evidence` records an original with a status
(unprocessed/processed/blocked/irrelevant); :class:`Hypothesis` records a
claim with the evidence supporting and contradicting it, a falsifier, and a
status (open/leading/contradicted/verified). An :class:`InvestigationCase`
links evidence to hypotheses, applies status transitions, and keeps both
records bounded.

The point is structural honesty: a blocked original is not a disproved
hypothesis, support is tracked separately from contradiction, and every claim
carries the observation that would reject it. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from capri_core.validation import contains_surrogate


class InvestigationError(ValueError):
    """Investigation ledger input violates the bounded contract."""


class EvidenceStatus(str, Enum):
    """Status of a primary-evidence item."""

    UNPROCESSED = "unprocessed"
    PROCESSED = "processed"
    BLOCKED = "blocked"
    IRRELEVANT = "irrelevant"


class HypothesisStatus(str, Enum):
    """Status of a hypothesis."""

    OPEN = "open"
    LEADING = "leading"
    CONTRADICTED = "contradicted"
    VERIFIED = "verified"


def _id(value, field, maximum):
    if type(value) is not str or not value.strip() or len(value) > maximum:
        raise InvestigationError(f"{field} is invalid")
    if contains_surrogate(value):
        raise InvestigationError(f"{field} contains invalid Unicode")
    return value


def _text(value, field, maximum, *, empty=False):
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise InvestigationError(f"{field} is invalid")
    if contains_surrogate(value):
        raise InvestigationError(f"{field} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class Evidence:
    """A primary-evidence item (an original, not a hypothesis)."""

    evidence_id: str
    source: str
    date: str
    note: str
    status: EvidenceStatus

    def __post_init__(self) -> None:
        _id(self.evidence_id, "evidence_id", 128)
        _text(self.source, "source", 256)
        _text(self.date, "date", 64, empty=True)
        _text(self.note, "note", 512, empty=True)
        if not isinstance(self.status, EvidenceStatus):
            raise InvestigationError("status must be an EvidenceStatus")


@dataclass(frozen=True, slots=True)
class Hypothesis:
    """A hypothesis with its support, contradiction, falsifier, and status."""

    hypothesis_id: str
    claim: str
    status: HypothesisStatus
    confidence: float
    support: tuple
    contrad: tuple
    falsifier: str

    def __post_init__(self) -> None:
        _id(self.hypothesis_id, "hypothesis_id", 128)
        _text(self.claim, "claim", 512)
        if not isinstance(self.status, HypothesisStatus):
            raise InvestigationError("status must be a HypothesisStatus")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, float) \
                or not 0.0 <= self.confidence <= 1.0:
            raise InvestigationError("confidence must be a float in [0, 1]")
        if type(self.support) is not tuple or any(type(x) is not str for x in self.support):
            raise InvestigationError("support must be a tuple of evidence ids")
        if type(self.contrad) is not tuple or any(type(x) is not str for x in self.contrad):
            raise InvestigationError("contrad must be a tuple of evidence ids")
        _text(self.falsifier, "falsifier", 512, empty=True)


@dataclass(slots=True)
class InvestigationCase:
    """A bounded investigation case holding evidence and hypotheses."""

    case_id: str
    question: str
    max_evidence: int = 32
    max_hypotheses: int = 32
    _evidence: dict = None
    _hypotheses: dict = None
    _evidence_order: list = None
    _hypothesis_order: list = None

    def __post_init__(self) -> None:
        _id(self.case_id, "case_id", 128)
        _text(self.question, "question", 512)
        if isinstance(self.max_evidence, bool) or not isinstance(self.max_evidence, int) \
                or not 1 <= self.max_evidence <= 128:
            raise InvestigationError("max_evidence must be an integer from 1 through 128")
        if isinstance(self.max_hypotheses, bool) or not isinstance(self.max_hypotheses, int) \
                or not 1 <= self.max_hypotheses <= 128:
            raise InvestigationError("max_hypotheses must be an integer from 1 through 128")
        self._evidence = {}
        self._hypotheses = {}
        self._evidence_order = []
        self._hypothesis_order = []

    def add_evidence(self, evidence_id, source, date="", note="",
                     status=EvidenceStatus.UNPROCESSED) -> Evidence:
        """Record a primary-evidence item, evicting the oldest if bounded."""
        if not isinstance(status, EvidenceStatus):
            raise InvestigationError("status must be an EvidenceStatus")
        ev = Evidence(_id(evidence_id, "evidence_id", 128), _text(source, "source", 256),
                      _text(date, "date", 64, empty=True),
                      _text(note, "note", 512, empty=True), status)
        if ev.evidence_id in self._evidence:
            raise InvestigationError("evidence_id already exists")
        self._evidence[ev.evidence_id] = ev
        self._evidence_order.append(ev.evidence_id)
        if len(self._evidence_order) > self.max_evidence:
            evicted = self._evidence_order.pop(0)
            self._evidence.pop(evicted, None)
            self._drop_from_hypotheses(evicted)
        return ev

    def _drop_from_hypotheses(self, evidence_id) -> None:
        for hid in self._hypothesis_order:
            h = self._hypotheses[hid]
            support = tuple(x for x in h.support if x != evidence_id)
            contrad = tuple(x for x in h.contrad if x != evidence_id)
            self._hypotheses[hid] = Hypothesis(
                h.hypothesis_id, h.claim, h.status, h.confidence,
                support, contrad, h.falsifier)

    def add_hypothesis(self, hypothesis_id, claim, *,
                       confidence=0.5, status=HypothesisStatus.OPEN,
                       falsifier="") -> Hypothesis:
        """Record a hypothesis, evicting the oldest if bounded."""
        if not isinstance(status, HypothesisStatus):
            raise InvestigationError("status must be a HypothesisStatus")
        hyp = Hypothesis(_id(hypothesis_id, "hypothesis_id", 128),
                         _text(claim, "claim", 512), status,
                         float(confidence), (), (),
                         _text(falsifier, "falsifier", 512, empty=True))
        if hyp.hypothesis_id in self._hypotheses:
            raise InvestigationError("hypothesis_id already exists")
        self._hypotheses[hyp.hypothesis_id] = hyp
        self._hypothesis_order.append(hyp.hypothesis_id)
        if len(self._hypothesis_order) > self.max_hypotheses:
            evicted = self._hypothesis_order.pop(0)
            self._hypotheses.pop(evicted, None)
        return hyp

    def add_support(self, evidence_id, hypothesis_id) -> Hypothesis:
        """Link an evidence item as supporting a hypothesis."""
        h = self._require_hypothesis(hypothesis_id)
        self._require_evidence(evidence_id)
        support = h.support if evidence_id in h.support else tuple(h.support) + (evidence_id,)
        updated = Hypothesis(h.hypothesis_id, h.claim, h.status, h.confidence,
                             support, h.contrad, h.falsifier)
        self._hypotheses[hypothesis_id] = updated
        return updated

    def add_contradiction(self, evidence_id, hypothesis_id) -> Hypothesis:
        """Link an evidence item as contradicting a hypothesis."""
        h = self._require_hypothesis(hypothesis_id)
        self._require_evidence(evidence_id)
        contrad = h.contrad if evidence_id in h.contrad else tuple(h.contrad) + (evidence_id,)
        updated = Hypothesis(h.hypothesis_id, h.claim, h.status, h.confidence,
                             h.support, contrad, h.falsifier)
        self._hypotheses[hypothesis_id] = updated
        return updated

    def set_hypothesis_status(self, hypothesis_id, status) -> Hypothesis:
        """Transition a hypothesis to a new status."""
        if not isinstance(status, HypothesisStatus):
            raise InvestigationError("status must be a HypothesisStatus")
        h = self._require_hypothesis(hypothesis_id)
        updated = Hypothesis(h.hypothesis_id, h.claim, status, h.confidence,
                             h.support, h.contrad, h.falsifier)
        self._hypotheses[hypothesis_id] = updated
        return updated

    def verify(self, hypothesis_id) -> Hypothesis:
        """Mark a hypothesis verified."""
        return self.set_hypothesis_status(hypothesis_id, HypothesisStatus.VERIFIED)

    def falsify(self, hypothesis_id) -> Hypothesis:
        """Mark a hypothesis contradicted."""
        return self.set_hypothesis_status(hypothesis_id, HypothesisStatus.CONTRADICTED)

    def _require_hypothesis(self, hypothesis_id) -> Hypothesis:
        h = self._hypotheses.get(hypothesis_id)
        if h is None:
            raise InvestigationError("hypothesis_id not found")
        return h

    def _require_evidence(self, evidence_id) -> Evidence:
        ev = self._evidence.get(evidence_id)
        if ev is None:
            raise InvestigationError("evidence_id not found")
        return ev

    def evidence(self, evidence_id) -> Evidence:
        return self._require_evidence(evidence_id)

    def hypothesis(self, hypothesis_id) -> Hypothesis:
        return self._require_hypothesis(hypothesis_id)

    def evidence_all(self) -> tuple:
        return tuple(self._evidence[eid] for eid in self._evidence_order)

    def hypotheses(self) -> tuple:
        return tuple(self._hypotheses[hid] for hid in self._hypothesis_order)

    def verdicts(self) -> tuple:
        """Hypotheses that reached a terminal status, in insertion order."""
        return tuple(
            self._hypotheses[hid] for hid in self._hypothesis_order
            if self._hypotheses[hid].status in (
                HypothesisStatus.VERIFIED, HypothesisStatus.CONTRADICTED)
        )
