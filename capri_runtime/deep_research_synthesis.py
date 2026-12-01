"""Deep-research source-credibility synthesis - deterministic.

ECC's ``deep-research`` skill produces cited research reports from multiple web
sources, then synthesizes findings with **inline citations and confidence
levels**. Its buildable core is the **quality rules turned into computation**:
every claim needs a source, a claim supported by only one source is flagged
unverified (cross-reference), recency matters, and fact is separated from
inference - all folded into a credibility-weighted confidence level.

This module turns that into a deterministic model. `Source` captures one
source: an id, title, url, a credibility kind (academic / official / news /
blog / forum), and its age in months. Each kind carries a base credibility
score, and a source's **effective credibility** is reduced for staleness beyond
the 12-month recency window. `Claim` captures one synthesized finding: a
statement, the source ids backing it, and whether it is inference rather than
fact. `claim_state` decides whether a claim is **verified** (backed by two or
more distinct sources, i.e. cross-referenced) or **unverified** (a single
source, or none). `claim_credibility` returns the weakest supporting source's
effective credibility (a claim is only as strong as its least-credible source).
`synthesize` assembles a `ResearchReport` with each claim's state and
credibility and an **overall confidence level** (High / Medium / Low): High when
every claim is verified with high credibility, Low when any claim is
unverified or low-credibility, otherwise Medium.

The point is that "is this research finding trustworthy?" becomes a computed,
citation-backed confidence level rather than a gut-feel assessment.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class ResearchSynthesisError(ValueError):
    """deep-research synthesis input violates the contract."""


# Base credibility scores by source kind.
KIND_CREDIBILITY = {
    "academic": 90,
    "official": 85,
    "news": 70,
    "blog": 45,
    "forum": 25,
}

RECENCY_WINDOW_MONTHS = 12
RECENCY_PENALTY_PER_MONTH = 3


def _text(value, label):
    if type(value) is not str:
        raise ResearchSynthesisError(f"{label} must be a string")
    if contains_surrogate(value):
        raise ResearchSynthesisError(f"{label} contains invalid Unicode")


@dataclass(frozen=True, slots=True)
class Source:
    """One research source with a credibility kind and age."""

    id: str
    title: str
    url: str
    kind: str
    months_old: int = 0

    def __post_init__(self) -> None:
        _text(self.id, "id")
        if not self.id.strip():
            raise ResearchSynthesisError("id must not be empty")
        _text(self.title, "title")
        _text(self.url, "url")
        if self.kind not in KIND_CREDIBILITY:
            raise ResearchSynthesisError(
                f"kind must be one of {sorted(KIND_CREDIBILITY)}")
        if isinstance(self.months_old, bool) or not isinstance(
                self.months_old, int):
            raise ResearchSynthesisError("months_old must be an int")
        if self.months_old < 0:
            raise ResearchSynthesisError("months_old must not be negative")

    @property
    def effective_credibility(self) -> int:
        """Base credibility reduced by staleness beyond the recency window."""
        stale = max(0, self.months_old - RECENCY_WINDOW_MONTHS)
        return max(0, KIND_CREDIBILITY[self.kind]
                   - stale * RECENCY_PENALTY_PER_MONTH)


@dataclass(frozen=True, slots=True)
class Claim:
    """One synthesized finding, backed by source ids."""

    statement: str
    source_ids: tuple
    inference: bool = False

    def __post_init__(self) -> None:
        _text(self.statement, "statement")
        if not self.statement.strip():
            raise ResearchSynthesisError("statement must not be empty")
        if type(self.source_ids) is not tuple or any(
                type(x) is not str for x in self.source_ids):
            raise ResearchSynthesisError("source_ids must be a tuple of str")
        if type(self.inference) is not bool:
            raise ResearchSynthesisError("inference must be a bool")


@dataclass(frozen=True, slots=True)
class ClaimAssessment:
    """The computed state and credibility of one claim."""

    statement: str
    state: str  # verified | unverified
    credibility: int
    inference: bool


@dataclass(frozen=True, slots=True)
class ResearchReport:
    """The synthesized report with per-claim assessments and confidence."""

    topic: str
    assessments: tuple
    confidence: str

    @property
    def verified_count(self) -> int:
        return sum(1 for a in self.assessments if a.state == "verified")

    @property
    def total_claims(self) -> int:
        return len(self.assessments)


def claim_state(claim: Claim, sources) -> str:
    """verified when backed by >=2 distinct known sources, else unverified."""
    if type(claim) is not Claim:
        raise ResearchSynthesisError("claim must be a Claim")
    if isinstance(sources, (str, bytes)):
        raise ResearchSynthesisError("sources must be a collection of Source")
    known = {s.id for s in sources if type(s) is Source}
    distinct = {cid for cid in claim.source_ids if cid in known}
    return "verified" if len(distinct) >= 2 else "unverified"


def claim_credibility(claim: Claim, sources) -> int:
    """The weakest supporting source's effective credibility (0 if none)."""
    if type(claim) is not Claim:
        raise ResearchSynthesisError("claim must be a Claim")
    by_id = {s.id: s for s in sources if type(s) is Source}
    supports = [by_id[cid].effective_credibility for cid in claim.source_ids
                if cid in by_id]
    return min(supports) if supports else 0


def synthesize(topic: str, claims, sources) -> ResearchReport:
    """Synthesize a report with per-claim assessments and an overall confidence."""
    _text(topic, "topic")
    if not topic.strip():
        raise ResearchSynthesisError("topic must not be empty")
    if isinstance(claims, (str, bytes)) or type(claims) is not tuple \
            and type(claims) is not list:
        raise ResearchSynthesisError("claims must be a tuple/list of Claim")
    if isinstance(sources, (str, bytes)):
        raise ResearchSynthesisError("sources must be a collection of Source")

    assessments = []
    for c in claims:
        if type(c) is not Claim:
            raise ResearchSynthesisError("claims must be Claim instances")
        assessments.append(ClaimAssessment(
            statement=c.statement,
            state=claim_state(c, sources),
            credibility=claim_credibility(c, sources),
            inference=c.inference,
        ))

    if not assessments:
        confidence = "Low"
    elif any(a.state == "unverified" for a in assessments):
        confidence = "Low"
    elif any(a.credibility < 50 for a in assessments):
        confidence = "Medium"
    elif all(a.credibility >= 75 for a in assessments):
        confidence = "High"
    else:
        confidence = "Medium"
    return ResearchReport(topic, tuple(assessments), confidence)
