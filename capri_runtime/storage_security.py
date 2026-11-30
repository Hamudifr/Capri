"""S172: storage and data-at-rest encryption security.

Encodes the storage object model: volumes and snapshots, bucket and
object-store exposure, encryption-at-rest posture, key-wrapping
integrity, and storage risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "StorageVolume",
    "ObjectBucket",
    "SnapshotRecord",
    "StorageError",
    "VolumeVerdict",
    "BucketVerdict",
    "SnapshotVerdict",
    "StorageRisk",
    "check_volume",
    "check_bucket",
    "check_snapshot",
    "score_storage_risk",
]


class StorageError(ValueError):
    """Raised on invalid storage-model input."""


@dataclass(frozen=True)
class StorageVolume:
    volume_id: str
    encrypted: bool
    key_wrapped: bool
    access_restricted: bool
    snapshot_enabled: bool

    def __post_init__(self) -> None:
        if not self.volume_id:
            raise StorageError("volume_id is required")


@dataclass(frozen=True)
class ObjectBucket:
    bucket_id: str
    public_read: bool
    public_write: bool
    versioned: bool
    encryption_enabled: bool


@dataclass(frozen=True)
class SnapshotRecord:
    snapshot_id: str
    volume_id: str
    consistent: bool
    encrypted: bool
    restore_tested: bool


@dataclass(frozen=True)
class VolumeVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class BucketVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SnapshotVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class StorageRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_volume(volume: StorageVolume) -> VolumeVerdict:
    """Check a storage volume's encryption and access posture."""
    reasons: List[str] = []
    if not volume.encrypted:
        reasons.append("volume-unencrypted")
    if volume.encrypted and not volume.key_wrapped:
        reasons.append("key-not-wrapped")
    if not volume.access_restricted:
        reasons.append("volume-access-unrestricted")
    if not volume.snapshot_enabled:
        reasons.append("snapshot-disabled")
    return VolumeVerdict(safe=not reasons, reasons=tuple(reasons))


def check_bucket(bucket: ObjectBucket) -> BucketVerdict:
    """Check an object bucket's exposure and versioning posture."""
    reasons: List[str] = []
    if bucket.public_read:
        reasons.append("bucket-public-read")
    if bucket.public_write:
        reasons.append("bucket-public-write")
    if not bucket.versioned:
        reasons.append("bucket-not-versioned")
    if not bucket.encryption_enabled:
        reasons.append("bucket-unencrypted")
    return BucketVerdict(safe=not reasons, reasons=tuple(reasons))


def check_snapshot(snapshot: SnapshotRecord) -> SnapshotVerdict:
    """Check a snapshot's consistency, encryption, and restore
    posture."""
    reasons: List[str] = []
    if not snapshot.consistent:
        reasons.append("snapshot-inconsistent")
    if not snapshot.encrypted:
        reasons.append("snapshot-unencrypted")
    if not snapshot.restore_tested:
        reasons.append("restore-not-tested")
    return SnapshotVerdict(safe=not reasons, reasons=tuple(reasons))


def score_storage_risk(volume: VolumeVerdict,
                       bucket: BucketVerdict,
                       snapshot: SnapshotVerdict,
                       data_exfiltration: bool) -> StorageRisk:
    """Score storage risk from volume, bucket, snapshot, and
    exfiltration posture."""
    score = 0.0
    factors: List[str] = []
    if data_exfiltration:
        score += 30.0
        factors.append("data-exfiltration")
    if not bucket.safe:
        score += 30.0
        factors.extend(bucket.reasons)
    if not volume.safe:
        score += 25.0
        factors.extend(volume.reasons)
    if not snapshot.safe:
        score += 15.0
        factors.extend(snapshot.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return StorageRisk(score, level, tuple(factors))
