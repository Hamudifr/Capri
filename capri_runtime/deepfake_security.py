"""Deepfake & disinformation security (S135): media authenticity,
deepfake detection signals, provenance checks, and
disinformation-spread modeling.

A dependency-free reference model of the deepfake/disinformation
layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Media items: content items with metadata and provenance
- Deepfake detection: artifact-based detection signals
- Provenance checks: C2PA-style provenance verification
- Source credibility: source trust scoring
- Disinformation spread: cascade modeling over a network
- Disinformation risk scoring: authenticity, spread, and source
  factors
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

__all__ = [
    "DeepfakeSecurityError",
    "MediaItem",
    "DeepfakeVerdict",
    "detect_deepfake",
    "ProvenanceRecord",
    "ProvenanceVerdict",
    "check_provenance",
    "SourceCredibility",
    "CredibilityVerdict",
    "evaluate_source",
    "DisinformationCascade",
    "CascadeVerdict",
    "model_spread",
    "DisinformationRisk",
    "score_disinformation_risk"
]


class DeepfakeSecurityError(Exception):
    """Raised on invalid deepfake-security inputs."""


@dataclass
class MediaItem:
    """A media item under authenticity review."""

    content_id: str
    kind: str = "video"       # video, audio, image, text
    deepfake_score: float = 0.0     # 0.0 (authentic) to 1.0 (fake)
    has_provenance: bool = False
    source: str = ""

    def __post_init__(self) -> None:
        if self.kind not in ("video", "audio", "image", "text"):
            raise DeepfakeSecurityError(f"unknown kind: {self.kind}")
        if not 0.0 <= self.deepfake_score <= 1.0:
            raise DeepfakeSecurityError("deepfake score out of range")


@dataclass
class DeepfakeVerdict:
    """Result of deepfake detection."""

    fake: bool
    score: float
    reasons: list[str] = field(default_factory=list)


def detect_deepfake(item: MediaItem, threshold: float = 0.6) -> DeepfakeVerdict:
    """Detect deepfake characteristics from an item's signals."""
    reasons: list[str] = []
    if item.deepfake_score >= threshold:
        reasons.append("high-artifact-score")
    if not item.has_provenance:
        reasons.append("no-provenance")
    return DeepfakeVerdict(item.deepfake_score >= threshold,
                           item.deepfake_score, reasons)


@dataclass
class ProvenanceRecord:
    """A content provenance record."""

    content_id: str
    signer: str
    signed: bool = False


@dataclass
class ProvenanceVerdict:
    """Result of a provenance check."""

    verified: bool
    reason: str


def check_provenance(item: MediaItem,
                     records: list[ProvenanceRecord]
                     ) -> ProvenanceVerdict:
    """Check a media item's provenance record."""
    record = next((r for r in records if r.content_id == item.content_id),
                  None)
    if record is None:
        return ProvenanceVerdict(False, "no-record")
    if not record.signed:
        return ProvenanceVerdict(False, "record-unsigned")
    return ProvenanceVerdict(True, "provenance-verified")


@dataclass
class SourceCredibility:
    """A source credibility profile."""

    source: str
    trust_score: float = 0.5
    verified_account: bool = False
    history_incidents: int = 0


@dataclass
class CredibilityVerdict:
    """Result of a source-credibility evaluation."""

    credible: bool
    reasons: list[str] = field(default_factory=list)


def evaluate_source(source: SourceCredibility) -> CredibilityVerdict:
    """Evaluate a source's credibility."""
    reasons: list[str] = []
    if not source.verified_account:
        reasons.append("unverified-account")
    if source.history_incidents > 2:
        reasons.append("incident-history")
    if source.trust_score < 0.3:
        reasons.append("low-trust-score")
    return CredibilityVerdict(not reasons, reasons)


@dataclass
class DisinformationCascade:
    """A disinformation spread cascade."""

    content_id: str
    initial_reach: int = 0
    shares_per_step: float = 2.0
    steps: int = 0

    def reach_after(self, step: int) -> int:
        return int(self.initial_reach * math.pow(self.shares_per_step, step))


@dataclass
class CascadeVerdict:
    """Result of spread modeling."""

    viral: bool
    max_reach: int


def model_spread(cascade: DisinformationCascade,
                 viral_threshold: int = 100_000) -> CascadeVerdict:
    """Model a disinformation cascade's spread."""
    max_reach = cascade.reach_after(cascade.steps)
    return CascadeVerdict(max_reach >= viral_threshold, max_reach)


@dataclass
class DisinformationRisk:
    """A disinformation-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_disinformation_risk(item: MediaItem,
                              source: SourceCredibility,
                              cascade: DisinformationCascade | None = None
                              ) -> DisinformationRisk:
    """Score disinformation risk from authenticity, source, and
    spread signals."""
    score = 0.0
    factors: list[str] = []
    deepfake = detect_deepfake(item)
    if deepfake.fake:
        score += 40.0
        factors.extend(deepfake.reasons)
    credibility = evaluate_source(source)
    if not credibility.credible:
        score += 30.0
        factors.extend(credibility.reasons)
    if cascade is not None:
        verdict = model_spread(cascade)
        if verdict.viral:
            score += 30.0
            factors.append("viral-spread")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return DisinformationRisk(score, level, factors)
