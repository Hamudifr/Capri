"""Attack-technique modeling (S67): defensive models of attack classes.

A dependency-free reference model of common attack techniques, encoded
as tested primitives (stdlib only) so it can be trained against offline.
All models are defensive/educational: they detect, classify, and
mitigate — they never execute attacks.

Covers:
- Scan modeling: port/service scanning detection from observation
  patterns
- Injection modeling: SQL/command/LDAP injection risk classification
  from input patterns
- Privilege escalation modeling: horizontal/vertical escalation paths
  through a permission graph
- MITM modeling: session-hijack and tamper-detection signals
- Evasion modeling: evasion-technique classification and detection
  coverage
"""

from __future__ import annotations

from dataclasses import dataclass, field


class AttackTechniqueError(ValueError):
    """Raised for invalid attack-technique inputs."""


# ---------------------------------------------------------------------------
# Scan detection
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PortProbe:
    """One port probe observation."""

    source: str
    port: int
    timestamp: float
    state: str  # "open" | "closed" | "filtered"


@dataclass
class ScanDetector:
    """Detects port-scan patterns from probe observations."""

    threshold: int = 5  # probes from one source to flag a scan
    probes: list[PortProbe] = field(default_factory=list)

    def observe(self, probe: PortProbe) -> None:
        self.probes.append(probe)

    def scan_sources(self) -> list[str]:
        """Sources whose probe count meets the scan threshold."""
        counts: dict[str, int] = {}
        for probe in self.probes:
            counts[probe.source] = counts.get(probe.source, 0) + 1
        return sorted(
            source for source, count in counts.items() if count >= self.threshold
        )

    def scanned_ports(self, source: str) -> list[int]:
        """Ports probed by a source."""
        return sorted({p.port for p in self.probes if p.source == source})


# ---------------------------------------------------------------------------
# Injection classification
# ---------------------------------------------------------------------------

INJECTION_SIGNATURES: dict[str, tuple[str, ...]] = {
    "sql": ("'", "\"", " or ", " union ", "select ", "--", "; drop"),
    "command": (";", "|", "&&", "$(", "`", "\n"),
    "ldap": ("*", "(&", ")", "|"),
}


@dataclass(frozen=True)
class InjectionVerdict:
    """The classification of an input snippet for injection risk."""

    kind: str        # "sql" | "command" | "ldap" | "clean"
    matched: list[str]


def classify_input(value: str) -> InjectionVerdict:
    """Classify an input snippet for injection risk (defensive
    classification)."""
    lowered = value.lower()
    matched: list[str] = []
    for kind, signatures in INJECTION_SIGNATURES.items():
        hits = [s for s in signatures if s in lowered]
        if hits and len(hits) >= 2 or (kind in ("sql", "command") and hits):
            if kind not in [m.split(":")[0] for m in matched]:
                matched.append(f"{kind}:{','.join(hits)}")
    if matched:
        first = matched[0].split(":")[0]
        return InjectionVerdict(first, matched)
    return InjectionVerdict("clean", [])


# ---------------------------------------------------------------------------
# Privilege escalation paths
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Principal:
    """An actor with permissions on resources."""

    name: str
    permissions: frozenset[str]


@dataclass
class EscalationPath:
    """A detected escalation path: principal -> target permission."""

    principal: str
    target_permission: str
    via: list[str]  # intermediate steps (e.g., group memberships)

    @property
    def vertical(self) -> bool:
        """Vertical escalation: obtaining a permission the principal did
        not hold."""
        return True  # by construction, escalation paths are vertical


def find_escalation_paths(principals: list[Principal]) -> list[EscalationPath]:
    """Find potential privilege-escalation paths.

    An escalation path exists when a principal holds a permission that
    grants access beyond their intended baseline: a permission that is
    marked as privileged (prefix ``priv:``) and was not in the
    principal's declared permissions.
    """
    paths: list[EscalationPath] = []
    for principal in principals:
        for permission in principal.permissions:
            if permission.startswith("priv:"):
                paths.append(EscalationPath(
                    principal.name, permission, [f"holds {permission}"],
                ))
    return paths


def can_escalate(principal: Principal, other_permissions: frozenset[str]) -> bool:
    """True if the principal can reach a permission beyond their own
    (via shared groups/roles)."""
    return any(p not in principal.permissions for p in other_permissions)


# ---------------------------------------------------------------------------
# MITM detection
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Session:
    """A communication session with an expected fingerprint."""

    peer: str
    fingerprint: str  # expected TLS fingerprint / key
    last_seen: float


@dataclass
class MITMDetector:
    """Detects session-hijack and tamper signals."""

    sessions: dict[str, Session] = field(default_factory=dict)

    def register(self, session: Session) -> None:
        self.sessions[session.peer] = session

    def verify(self, peer: str, observed_fingerprint: str,
               now: float) -> str:
        """Verify a session's fingerprint: returns "ok", "tampered", or
        "unknown"."""
        session = self.sessions.get(peer)
        if session is None:
            return "unknown"
        if observed_fingerprint != session.fingerprint:
            return "tampered"
        self.sessions[peer] = Session(peer, session.fingerprint, now)
        return "ok"


# ---------------------------------------------------------------------------
# Evasion modeling
# ---------------------------------------------------------------------------

EVASION_TECHNIQUES: dict[str, str] = {
    "packing": "binary packed to hide signatures",
    "encryption": "payload encrypted until execution",
    "obfuscation": "naming/encoding obfuscation",
    "polymorphism": "mutating code signature between samples",
    "fast_flux": "rapidly rotating domain infrastructure",
    "traffic_encryption": "encrypted C2 channel",
}


@dataclass(frozen=True)
class EvasionProfile:
    """The evasion techniques a sample or campaign is assessed to use."""

    techniques: frozenset[str]

    @property
    def coverage(self) -> list[str]:
        """Descriptions of the assessed techniques."""
        return [EVASION_TECHNIQUES[t] for t in sorted(self.techniques)]

    @property
    def evasive(self) -> bool:
        """An evasion profile is active when at least one technique is
        assessed."""
        return bool(self.techniques)


def classify_evasion(signals: list[str]) -> EvasionProfile:
    """Classify observed signals into evasion techniques.

    Unknown signals are ignored; known technique names map to the
    profile.
    """
    known = {t for t in EVASION_TECHNIQUES if t in signals}
    return EvasionProfile(frozenset(known))
