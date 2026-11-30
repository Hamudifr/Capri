"""Network access control (S98): device posture, NAC decisions,
segmentation enforcement, and access revocation.

A dependency-free reference model of the network-access-control
layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Device posture: device health signals (patch level, encryption,
  AV status) and posture scoring
- NAC decisions: allow/deny/quarantine decisions from posture and
  policy
- Segmentation: network segments and cross-segment policy
- Access sessions: admission, monitoring, and revocation
- Posture policies: minimum posture requirements per segment
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "NACError",
    "Device",
    "PostureSignal",
    "DevicePosture",
    "SegmentPolicy",
    "Segment",
    "NACDecision",
    "NACEngine",
    "AccessSession",
    "NACSessionManager",
]


class NACError(Exception):
    """Raised on invalid NAC inputs."""


@dataclass
class Device:
    """A network device attempting access."""

    device_id: str
    hostname: str = ""
    type: str = "workstation"   # workstation, server, IoT, printer


@dataclass
class PostureSignal:
    """A single device posture signal."""

    name: str           # patch-level, encryption, av-enabled, fw-enabled
    passed: bool
    weight: float = 10.0


@dataclass
class DevicePosture:
    """A device's posture score from its signals."""

    device: Device
    signals: list[PostureSignal] = field(default_factory=list)

    def add(self, signal: PostureSignal) -> None:
        self.signals.append(signal)

    @property
    def score(self) -> float:
        total = sum(s.weight for s in self.signals)
        passed = sum(s.weight for s in self.signals if s.passed)
        if total == 0:
            return 0.0
        return 100.0 * passed / total

    def failed_signals(self) -> list[PostureSignal]:
        return [s for s in self.signals if not s.passed]


@dataclass
class Segment:
    """A network segment."""

    name: str
    description: str = ""


@dataclass
class SegmentPolicy:
    """The access policy for a segment."""

    segment: Segment
    min_posture: float = 60.0
    allowed_types: frozenset[str] = frozenset()

    def type_allowed(self, device_type: str) -> bool:
        return not self.allowed_types or device_type in self.allowed_types


@dataclass
class NACDecision:
    """A NAC admission decision."""

    allowed: bool
    action: str         # allow, deny, quarantine
    reason: str


class NACEngine:
    """Evaluates device posture against segment policies."""

    def __init__(self) -> None:
        self.policies: dict[str, SegmentPolicy] = {}

    def add_segment(self, policy: SegmentPolicy) -> None:
        self.policies[policy.segment.name] = policy

    def evaluate(self, posture: DevicePosture, segment: str
                 ) -> NACDecision:
        """Evaluate a device's posture against a segment's policy."""
        policy = self.policies.get(segment)
        if policy is None:
            return NACDecision(False, "deny", f"unknown-segment:{segment}")
        if not policy.type_allowed(posture.device.type):
            return NACDecision(False, "deny",
                               f"device-type-not-allowed:{posture.device.type}")
        score = posture.score
        if score >= policy.min_posture:
            return NACDecision(True, "allow", "posture-sufficient")
        if score >= policy.min_posture - 20:
            return NACDecision(False, "quarantine", "posture-borderline")
        return NACDecision(False, "deny", "posture-insufficient")


@dataclass
class AccessSession:
    """An admitted access session."""

    session_id: str
    device_id: str
    segment: str
    admitted: bool = False
    revoked: bool = False

    def is_active(self) -> bool:
        return self.admitted and not self.revoked


@dataclass
class NACSessionManager:
    """Manages NAC access sessions."""

    sessions: dict[str, AccessSession] = field(default_factory=dict)
    _counter: int = field(default=0, init=False, repr=False)

    def admit(self, decision: NACDecision, device: Device,
              segment: str) -> AccessSession | None:
        """Create a session from an admission decision."""
        if not decision.allowed or decision.action == "quarantine":
            return None
        self._counter += 1
        session = AccessSession(
            f"NAC-{self._counter:04d}", device.device_id, segment,
            admitted=True)
        self.sessions[session.session_id] = session
        return session

    def revoke(self, session_id: str, reason: str = "revoked") -> bool:
        session = self.sessions.get(session_id)
        if session is None:
            return False
        session.revoked = True
        return True

    def revoke_device(self, device_id: str) -> int:
        """Revoke all sessions for a device. Returns count revoked."""
        count = 0
        for session in self.sessions.values():
            if session.device_id == device_id and session.is_active():
                session.revoked = True
                count += 1
        return count

    def active_sessions(self) -> list[AccessSession]:
        return [s for s in self.sessions.values() if s.is_active()]

    def sessions_for_device(self, device_id: str) -> list[AccessSession]:
        return [s for s in self.sessions.values()
                if s.device_id == device_id]
