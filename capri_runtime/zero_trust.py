"""Zero trust architecture (S53): never trust, always verify.

A dependency-free reference model of the zero-trust layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Workload identity and workload-to-workload policy (micro-segmentation)
- Device posture requirements (the "verify the client" pillar)
- Continuous verification (re-authentication intervals, posture re-checks)
- Zero-trust policy evaluation: every request is verified against identity,
  device posture, and policy — never trusted from the network alone
"""

from __future__ import annotations

from dataclasses import dataclass, field


class ZeroTrustError(ValueError):
    """Raised for invalid zero-trust inputs."""


# ---------------------------------------------------------------------------
# Workload identity
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Workload:
    """A workload with a cryptographic identity and current posture."""

    name: str
    namespace: str
    identity: str  # e.g., service-account identity or SPIFFE-style ID
    posture_ok: bool = True
    last_verified: float = 0.0


@dataclass(frozen=True)
class AccessRequest:
    """A request to access a destination workload."""

    source: str
    destination: str
    timestamp: float


# ---------------------------------------------------------------------------
# Workload-to-workload policy (micro-segmentation with mTLS)
# ---------------------------------------------------------------------------

@dataclass
class WorkloadPolicy:
    """Workload-to-workload access policy (deny by default).

    Rules are evaluated in order; the first match decides. Every request
    must also present a verified identity (mTLS), so "being on the network"
    grants nothing.
    """

    rules: list[tuple[str, str, bool]] = field(default_factory=list)  # (src, dst, allow)

    def add_rule(self, source: str, destination: str, allow: bool) -> None:
        self.rules.append((source, destination, allow))

    def evaluate(self, source: str, destination: str) -> str:
        """Evaluate a request: any matching deny rule wins, else allow, else
        deny (default). Deny-overrides, matching IAM semantics."""
        matched_allow = False
        for rule_source, rule_destination, allow in self.rules:
            if rule_source == source and rule_destination == destination:
                if not allow:
                    return "deny"
                matched_allow = True
        return "allow" if matched_allow else "deny"


# ---------------------------------------------------------------------------
# Device posture
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DevicePosture:
    """A device's security posture (the verify-the-client pillar)."""

    device_id: str
    encrypted: bool = True
    updated_os: bool = True
    antivirus_active: bool = True
    jailbroken: bool = False

    @property
    def compliant(self) -> bool:
        """A device is compliant when it meets the minimum posture."""
        return (
            self.encrypted and self.updated_os
            and self.antivirus_active and not self.jailbroken
        )


@dataclass
class PosturePolicy:
    """The posture requirements a device must meet."""

    require_encryption: bool = True
    require_updated_os: bool = True
    require_antivirus: bool = True
    reject_jailbroken: bool = True

    def check(self, posture: DevicePosture) -> bool:
        """True if the device posture satisfies the policy."""
        if self.require_encryption and not posture.encrypted:
            return False
        if self.require_updated_os and not posture.updated_os:
            return False
        if self.require_antivirus and not posture.antivirus_active:
            return False
        if self.reject_jailbroken and posture.jailbroken:
            return False
        return True


# ---------------------------------------------------------------------------
# Continuous verification
# ---------------------------------------------------------------------------

@dataclass
class VerificationState:
    """Continuous-verification state for a session."""

    workload: str
    last_verified: float
    re_verify_interval: float = 300.0  # 5 minutes
    _posture: DevicePosture | None = None

    def needs_verification(self, now: float) -> bool:
        """True if the session is stale and must be re-verified."""
        return (now - self.last_verified) >= self.re_verify_interval

    def verify(self, now: float, posture: DevicePosture, policy: PosturePolicy) -> bool:
        """Re-verify the session: posture must still be compliant.

        Returns True if the session is re-established (posture ok and
        refreshed), False if it is revoked.
        """
        if not policy.check(posture):
            return False
        self.last_verified = now
        self._posture = posture
        return True


# ---------------------------------------------------------------------------
# Zero-trust gate
# ---------------------------------------------------------------------------

@dataclass
class Verdict:
    """The outcome of a zero-trust gate evaluation."""

    allowed: bool
    reason: str


@dataclass
class ZeroTrustGate:
    """The full zero-trust gate: verify identity + posture + policy for
    every request. No implicit trust from network location."""

    workloads: dict[str, Workload] = field(default_factory=dict)
    policy: WorkloadPolicy = field(default_factory=WorkloadPolicy)
    posture_policy: PosturePolicy = field(default_factory=PosturePolicy)
    postures: dict[str, DevicePosture] = field(default_factory=dict)
    verification: dict[str, VerificationState] = field(default_factory=dict)

    def register_workload(self, workload: Workload) -> None:
        self.workloads[workload.name] = workload

    def set_posture(self, device_id: str, posture: DevicePosture) -> None:
        self.postures[device_id] = posture

    def register_verification(self, workload: str, now: float,
                              posture: DevicePosture, policy: PosturePolicy) -> bool:
        """Establish (or refresh) verification for a workload session."""
        state = VerificationState(workload, now)
        if not state.verify(now, posture, policy):
            return False
        self.verification[workload] = state
        return True

    def evaluate(self, request: AccessRequest, device_id: str,
                 now: float) -> Verdict:
        """The full zero-trust evaluation for a request.

        1. Both workloads must be registered (identity must exist).
        2. The device posture must be compliant.
        3. The session must be within its re-verification window.
        4. The workload policy must explicitly allow the request.
        Any failure denies — the network position grants nothing.
        """
        source = self.workloads.get(request.source)
        destination = self.workloads.get(request.destination)
        if source is None or destination is None:
            return Verdict(False, "unknown workload identity")
        posture = self.postures.get(device_id)
        if posture is None:
            return Verdict(False, "device posture unknown")
        if not self.posture_policy.check(posture):
            return Verdict(False, "device posture non-compliant")
        state = self.verification.get(request.source)
        if state is None:
            return Verdict(False, "session not verified")
        if state.needs_verification(now):
            return Verdict(False, "session stale — re-verification required")
        decision = self.policy.evaluate(request.source, request.destination)
        if decision != "allow":
            return Verdict(False, "workload policy denies")
        return Verdict(True, "verified: identity + posture + policy")
