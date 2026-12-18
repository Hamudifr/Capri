"""Media & content security (S127): DRM modeling, watermark
integrity, content-piracy detection, and media-risk scoring.

A dependency-free reference model of the media-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Media assets: content items with protection requirements
- DRM licensing: rights and expiry modeling
- Access control: license-based media access checks
- Watermark integrity: watermark presence and tamper checks
- Piracy detection: pattern-based unauthorized-redistribution
  detection
- Media risk scoring: protection, watermark, and distribution
  factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "MediaSecurityError",
    "MediaAsset",
    "DrmLicense",
    "AccessVerdict",
    "check_media_access",
    "Watermark",
    "WatermarkVerdict",
    "check_watermark",
    "PiracyVerdict",
    "detect_piracy",
    "MediaRisk",
    "score_media_risk",
]


class MediaSecurityError(Exception):
    """Raised on invalid media-security inputs."""


@dataclass
class MediaAsset:
    """A protected media asset."""

    title: str
    asset_id: str
    drm_protected: bool = False
    watermarked: bool = False


@dataclass
class DrmLicense:
    """A DRM license granting rights to an asset."""

    asset_id: str
    holder: str
    expires_at: float = 0.0       # 0.0 = never expires
    permits_download: bool = False

    def is_valid_at(self, now: float) -> bool:
        return self.expires_at == 0.0 or now <= self.expires_at


@dataclass
class AccessVerdict:
    """Result of a media-access check."""

    allowed: bool
    reason: str


def check_media_access(asset: MediaAsset, license_: DrmLicense | None,
                       now: float) -> AccessVerdict:
    """Check media access under a license."""
    if not asset.drm_protected:
        return AccessVerdict(True, "unprotected-asset")
    if license_ is None:
        return AccessVerdict(False, "no-license")
    if not license_.is_valid_at(now):
        return AccessVerdict(False, "license-expired")
    if license_.asset_id != asset.asset_id:
        return AccessVerdict(False, "license-asset-mismatch")
    return AccessVerdict(True, "license-granted")


@dataclass
class Watermark:
    """A content watermark."""

    asset_id: str
    marker: str
    embedded: bool = True
    intact: bool = True


@dataclass
class WatermarkVerdict:
    """Result of a watermark-integrity check."""

    intact: bool
    reasons: list[str] = field(default_factory=list)


def check_watermark(watermark: Watermark) -> WatermarkVerdict:
    """Check a watermark for presence and tampering."""
    reasons: list[str] = []
    if not watermark.embedded:
        reasons.append("watermark-missing")
    if watermark.embedded and not watermark.intact:
        reasons.append("watermark-tampered")
    return WatermarkVerdict(not reasons, reasons)


@dataclass
class PiracyVerdict:
    """Result of piracy detection."""

    pirated: bool
    score: float
    reasons: list[str] = field(default_factory=list)


def detect_piracy(asset: MediaAsset, watermark: Watermark | None,
                  unauthorized_copies: int = 0,
                  raw_source: bool = False) -> PiracyVerdict:
    """Detect unauthorized-redistribution indicators."""
    score = 0.0
    reasons: list[str] = []
    if unauthorized_copies > 0:
        score += min(unauthorized_copies * 25.0, 50.0)
        reasons.append("unauthorized-copies")
    if watermark is not None:
        verdict = check_watermark(watermark)
        if not verdict.intact:
            score += 30.0
            reasons.extend(verdict.reasons)
    if raw_source:
        score += 20.0
        reasons.append("raw-source")
    score = min(score, 100.0)
    return PiracyVerdict(score >= 50.0, score, reasons)


@dataclass
class MediaRisk:
    """A media-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_media_risk(asset: MediaAsset,
                     watermark: Watermark | None = None,
                     piracy: PiracyVerdict | None = None) -> MediaRisk:
    """Score a media asset's risk."""
    score = 0.0
    factors: list[str] = []
    if not asset.drm_protected:
        score += 40.0
        factors.append("unprotected")
    if watermark is not None:
        verdict = check_watermark(watermark)
        if not verdict.intact:
            score += 30.0
            factors.extend(verdict.reasons)
    if piracy is not None and piracy.pirated:
        score += 40.0
        factors.append("piracy-detected")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return MediaRisk(score, level, factors)
