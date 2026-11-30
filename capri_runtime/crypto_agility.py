"""Cryptographic agility & algorithm lifecycle (S105): algorithm
registry, deprecation tracking, migration scoring, and hybrid
support.

A dependency-free reference model of crypto agility, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Algorithm registry: algorithms with strength, status, and
  usage metadata
- Deprecation tracking: deprecated/forbidden algorithm states
- Usage scanning: finding algorithm usage in configurations
- Migration scoring: how far a deployment is from a compliant
  algorithm posture
- Hybrid support: transitional hybrid key-exchange/signature modes
- Policy evaluation: accept/reject decisions per algorithm
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "CryptoAgilityError",
    "Algorithm",
    "AlgorithmStatus",
    "AlgorithmRegistry",
    "AlgorithmUsage",
    "UsageScan",
    "MigrationScore",
    "MigrationAssessor",
    "HybridMode",
    "PolicyVerdict",
    "evaluate_policy",
]


class CryptoAgilityError(Exception):
    """Raised on invalid crypto-agility inputs."""


class AlgorithmStatus:
    APPROVED = "approved"
    DEPRECATED = "deprecated"
    FORBIDDEN = "forbidden"
    TRANSITIONAL = "transitional"


@dataclass
class Algorithm:
    """A cryptographic algorithm entry."""

    name: str
    kind: str            # cipher, mac, hash, kex, signature, aead
    status: str = AlgorithmStatus.APPROVED
    strength_bits: int = 128
    hybrid: bool = False

    def __post_init__(self) -> None:
        valid = {AlgorithmStatus.APPROVED, AlgorithmStatus.DEPRECATED,
                 AlgorithmStatus.FORBIDDEN,
                 AlgorithmStatus.TRANSITIONAL}
        if self.status not in valid:
            raise CryptoAgilityError(f"unknown status: {self.status}")


@dataclass
class AlgorithmRegistry:
    """A registry of algorithms."""

    algorithms: dict[str, Algorithm] = field(default_factory=dict)

    def add(self, algorithm: Algorithm) -> None:
        self.algorithms[algorithm.name] = algorithm

    def get(self, name: str) -> Algorithm | None:
        return self.algorithms.get(name)

    def by_status(self, status: str) -> list[Algorithm]:
        return [a for a in self.algorithms.values()
                if a.status == status]

    def by_kind(self, kind: str) -> list[Algorithm]:
        return [a for a in self.algorithms.values() if a.kind == kind]


def default_registry() -> AlgorithmRegistry:
    """The built-in algorithm registry."""
    registry = AlgorithmRegistry()
    for name, kind, status, bits in [
        ("AES-256-GCM", "aead", AlgorithmStatus.APPROVED, 256),
        ("AES-128-CBC", "cipher", AlgorithmStatus.DEPRECATED, 128),
        ("3DES", "cipher", AlgorithmStatus.FORBIDDEN, 112),
        ("RC4", "cipher", AlgorithmStatus.FORBIDDEN, 40),
        ("SHA-256", "hash", AlgorithmStatus.APPROVED, 256),
        ("SHA-1", "hash", AlgorithmStatus.DEPRECATED, 160),
        ("MD5", "hash", AlgorithmStatus.FORBIDDEN, 128),
        ("RSA-2048", "signature", AlgorithmStatus.APPROVED, 2048),
        ("RSA-1024", "signature", AlgorithmStatus.FORBIDDEN, 1024),
        ("ECDSA-P256", "signature", AlgorithmStatus.APPROVED, 256),
        ("X25519", "kex", AlgorithmStatus.APPROVED, 256),
        ("DH-1024", "kex", AlgorithmStatus.DEPRECATED, 1024),
    ]:
        registry.add(Algorithm(name, kind, status, bits))
    registry.add(Algorithm("X25519MLKEM768", "kex",
                           AlgorithmStatus.TRANSITIONAL, 384,
                           hybrid=True))
    return registry


@dataclass
class AlgorithmUsage:
    """A usage of an algorithm in a configuration/artifact."""

    location: str
    algorithm: str
    context: str = ""


@dataclass
class UsageScan:
    """A scan of algorithm usage against the registry."""

    usages: list[AlgorithmUsage] = field(default_factory=list)

    def add(self, usage: AlgorithmUsage) -> None:
        self.usages.append(usage)

    def forbidden_usages(self, registry: AlgorithmRegistry
                         ) -> list[AlgorithmUsage]:
        out: list[AlgorithmUsage] = []
        for usage in self.usages:
            algorithm = registry.get(usage.algorithm)
            if algorithm and algorithm.status == AlgorithmStatus.FORBIDDEN:
                out.append(usage)
        return out

    def deprecated_usages(self, registry: AlgorithmRegistry
                         ) -> list[AlgorithmUsage]:
        out: list[AlgorithmUsage] = []
        for usage in self.usages:
            algorithm = registry.get(usage.algorithm)
            if algorithm and algorithm.status == AlgorithmStatus.DEPRECATED:
                out.append(usage)
        return out

    def unknown_usages(self, registry: AlgorithmRegistry
                       ) -> list[AlgorithmUsage]:
        return [u for u in self.usages
                if registry.get(u.algorithm) is None]


@dataclass
class MigrationScore:
    """A crypto-migration readiness score."""

    score: float
    issues: list[str] = field(default_factory=list)

    @property
    def level(self) -> str:
        if self.score >= 80:
            return "ready"
        if self.score >= 50:
            return "progressing"
        if self.score >= 20:
            return "behind"
        return "critical"


class MigrationAssessor:
    """Assesses crypto-migration readiness from a usage scan."""

    def __init__(self, registry: AlgorithmRegistry | None = None) -> None:
        self.registry = registry or default_registry()

    def assess(self, scan: UsageScan) -> MigrationScore:
        """Score migration readiness: penalties for forbidden,
        deprecated, and unknown usages."""
        issues: list[str] = []
        forbidden = scan.forbidden_usages(self.registry)
        deprecated = scan.deprecated_usages(self.registry)
        unknown = scan.unknown_usages(self.registry)
        score = 100.0
        score -= 30.0 * len(forbidden)
        score -= 10.0 * len(deprecated)
        score -= 15.0 * len(unknown)
        score = max(0.0, score)
        for usage in forbidden:
            issues.append(f"forbidden:{usage.location}:{usage.algorithm}")
        for usage in deprecated:
            issues.append(f"deprecated:{usage.location}:{usage.algorithm}")
        for usage in unknown:
            issues.append(f"unknown:{usage.location}:{usage.algorithm}")
        return MigrationScore(score, issues)


@dataclass
class HybridMode:
    """A hybrid algorithm mode (transitional composite)."""

    name: str
    components: tuple[str, str]
    status: str = AlgorithmStatus.TRANSITIONAL

    def is_hybrid(self) -> bool:
        return True


@dataclass
class PolicyVerdict:
    """Result of evaluating an algorithm against policy."""

    accepted: bool
    reason: str


def evaluate_policy(algorithm: Algorithm) -> PolicyVerdict:
    """Evaluate an algorithm against the lifecycle policy.

    Approved algorithms are accepted; transitional/hybrid algorithms
    are accepted with a warning; deprecated/forbidden are rejected.
    """
    if algorithm.status == AlgorithmStatus.APPROVED:
        return PolicyVerdict(True, "approved")
    if algorithm.status == AlgorithmStatus.TRANSITIONAL:
        return PolicyVerdict(True, "transitional-accepted")
    if algorithm.status == AlgorithmStatus.DEPRECATED:
        return PolicyVerdict(False, "deprecated-rejected")
    return PolicyVerdict(False, "forbidden-rejected")
