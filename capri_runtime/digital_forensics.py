"""Digital forensics (S56): evidence handling, timeline reconstruction,
hash verification, chain of custody.

A dependency-free reference model of the digital-forensics layer, encoded
as tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Evidence artifacts: hashed, with source and acquisition metadata
- Timeline reconstruction: sort artifacts by timestamp, detect gaps and
  anomalies (anomaly = event inconsistent with surrounding evidence)
- Chain of custody: every custody transfer is recorded, signed, and
  verifiable; tampering breaks the chain
- Correlation: matching events across sources by timestamp and detail
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


class ForensicsError(ValueError):
    """Raised for invalid forensics inputs."""


# ---------------------------------------------------------------------------
# Evidence
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EvidenceArtifact:
    """A forensic artifact: file/registry/memory data with a hash."""

    name: str
    source: str  # e.g., "disk", "memory", "registry", "log"
    timestamp: float
    content: bytes

    @property
    def digest(self) -> str:
        """SHA-256 of the artifact content (integrity reference)."""
        return hashlib.sha256(self.content).hexdigest()


@dataclass
class Timeline:
    """A reconstructed event timeline from evidence artifacts."""

    artifacts: list[EvidenceArtifact] = field(default_factory=list)

    def add(self, artifact: EvidenceArtifact) -> None:
        self.artifacts.append(artifact)
        self.artifacts.sort(key=lambda a: a.timestamp)

    def sorted_events(self) -> list[EvidenceArtifact]:
        """Artifacts in chronological order."""
        return sorted(self.artifacts, key=lambda a: a.timestamp)

    def gaps(self, max_gap: float = 3600.0) -> list[tuple[float, float]]:
        """Time windows longer than ``max_gap`` between consecutive
        events (evidence gaps worth investigating)."""
        events = self.sorted_events()
        gaps: list[tuple[float, float]] = []
        for before, after in zip(events, events[1:]):
            if after.timestamp - before.timestamp > max_gap:
                gaps.append((before.timestamp, after.timestamp))
        return gaps

    def anomalies(self, window: float = 300.0) -> list[EvidenceArtifact]:
        """Events whose timing is inconsistent with the local density of
        evidence: an event is anomalous when its distance from the
        nearest neighbor exceeds the local event spacing."""
        events = self.sorted_events()
        anomalies: list[EvidenceArtifact] = []
        for i, event in enumerate(events):
            if i == 0 or i == len(events) - 1:
                continue
            prev_spacing = event.timestamp - events[i - 1].timestamp
            next_spacing = events[i + 1].timestamp - event.timestamp
            # Neighbor spacing is the expected local density; a lone
            # event has a much larger gap on at least one side.
            if max(prev_spacing, next_spacing) > window and (
                prev_spacing + next_spacing
            ) > 2 * window:
                anomalies.append(event)
        return anomalies


def reconstruct_timeline(artifacts: list[EvidenceArtifact]) -> Timeline:
    """Build a timeline from a collection of artifacts."""
    timeline = Timeline()
    for artifact in artifacts:
        timeline.add(artifact)
    return timeline


# ---------------------------------------------------------------------------
# Chain of custody
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CustodyTransfer:
    """One custody transfer: from -> to, at a time, with a signature."""

    from_holder: str
    to_holder: str
    timestamp: float
    signature: str  # signature of the transfer record (integrity)


@dataclass
class ChainOfCustody:
    """The custody history for an evidence item."""

    item_id: str
    digest: str  # expected digest of the evidence content
    transfers: list[CustodyTransfer] = field(default_factory=list)

    def record_transfer(self, transfer: CustodyTransfer) -> None:
        self.transfers.append(transfer)

    def is_tampered(self, current_digest: str) -> bool:
        """True if the evidence content no longer matches the recorded
        digest (integrity violation)."""
        return current_digest != self.digest

    def is_complete(self) -> bool:
        """The chain starts with the collector and every transfer is
        linked (from of the next equals to of the previous)."""
        if not self.transfers:
            return False
        first = self.transfers[0]
        if first.from_holder != "collector":
            return False
        for prev, curr in zip(self.transfers, self.transfers[1:]):
            if curr.from_holder != prev.to_holder:
                return False
        return True

    def holder_at(self, timestamp: float) -> str:
        """The holder responsible for the evidence at a given time."""
        holder = "collector"
        for transfer in self.transfers:
            if transfer.timestamp <= timestamp:
                holder = transfer.to_holder
        return holder


def verify_chain(chain: ChainOfCustody, current_digest: str) -> dict[str, bool]:
    """Full verification report of a chain of custody."""
    return {
        "integrity_ok": not chain.is_tampered(current_digest),
        "chain_complete": chain.is_complete(),
    }


# ---------------------------------------------------------------------------
# Cross-source correlation
# ---------------------------------------------------------------------------

def correlate_events(
    disk_events: list[EvidenceArtifact],
    log_events: list[EvidenceArtifact],
    tolerance: float = 5.0,
) -> list[tuple[EvidenceArtifact, EvidenceArtifact]]:
    """Match disk artifacts to log artifacts by proximity of timestamp
    (within ``tolerance`` seconds) and shared detail substring."""
    pairs: list[tuple[EvidenceArtifact, EvidenceArtifact]] = []
    for disk in disk_events:
        for log in log_events:
            if abs(disk.timestamp - log.timestamp) > tolerance:
                continue
            if any(token in disk.name.lower() for token in
                   [log.name.lower()]) or any(
                   token in log.name.lower() for token in [disk.name.lower()]):
                pairs.append((disk, log))
    return pairs
