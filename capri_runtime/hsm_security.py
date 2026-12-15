"""HSM & FIPS key-management security (S157): hardware-security-
module modeling, key-ceremony and key-lifecycle checks, FIPS-140
posture validation, partition and access controls, and HSM risk
scoring.

A dependency-free reference model of the HSM-security layer, encoded
as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- HSM modules: hardware security modules with FIPS-140 level
- Key ceremonies: key-generation and key-import ceremony checks
- Key lifecycle: key states and rotation posture
- FIPS posture: approved-algorithm and mode validation
- Partitions: HSM partitions with access controls
- HSM risk scoring: module, ceremony, lifecycle, and partition factors
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

__all__ = [
    "HSMSecurityError",
    "HSMModule",
    "KeyCeremony",
    "CeremonyVerdict",
    "run_ceremony",
    "KeyRecord",
    "KeyLifecycleVerdict",
    "check_key_lifecycle",
    "FIPSPosture",
    "FIPSVerdict",
    "check_fips_posture",
    "HSMPartition",
    "PartitionVerdict",
    "check_partition",
    "HSMCommand",
    "CommandVerdict",
    "authorize_command",
    "HSMRisk",
    "score_hsm_risk"
]


class HSMSecurityError(Exception):
    """Raised on invalid HSM-security inputs."""


@dataclass
class HSMModule:
    """A hardware security module."""

    module_id: str
    fips_level: int = 0        # 1, 2, 3, 4
    approved_algorithms: frozenset[str] = frozenset()
    self_test_passed: bool = False

    def __post_init__(self) -> None:
        if not self.module_id:
            raise HSMSecurityError("module requires an id")
        if self.fips_level not in (0, 1, 2, 3, 4):
            raise HSMSecurityError(f"unknown FIPS level: {self.fips_level}")


@dataclass
class KeyCeremony:
    """A key ceremony (generation or import)."""

    ceremony_id: str
    key_id: str
    kind: str = "generate"     # generate, import, backup, destroy
    participants: int = 1
    dual_control: bool = False

    def __post_init__(self) -> None:
        if self.kind not in ("generate", "import", "backup", "destroy"):
            raise HSMSecurityError(f"unknown ceremony kind: {self.kind}")


@dataclass
class CeremonyVerdict:
    """Result of a key ceremony."""

    completed: bool
    reasons: list[str] = field(default_factory=list)


def run_ceremony(ceremony: KeyCeremony) -> CeremonyVerdict:
    """Run and validate a key ceremony."""
    reasons: list[str] = []
    if ceremony.kind in ("generate", "import", "backup"):
        if not ceremony.dual_control:
            reasons.append("no-dual-control")
        if ceremony.participants < 2:
            reasons.append("insufficient-participants")
    if not ceremony.key_id:
        reasons.append("missing-key-id")
    if reasons:
        return CeremonyVerdict(False, reasons)
    digest = hashlib.sha256(f"{ceremony.ceremony_id}:{ceremony.key_id}"
                            .encode()).hexdigest()
    if not digest:
        reasons.append("ceremony-failed")
        return CeremonyVerdict(False, reasons)
    return CeremonyVerdict(True, ["ceremony-completed"])


@dataclass
class KeyRecord:
    """A key with lifecycle state."""

    key_id: str
    state: str = "active"      # active, rotated, retired, destroyed
    rotation_days: float = 0.0
    age_days: float = 0.0


@dataclass
class KeyLifecycleVerdict:
    """Result of a key-lifecycle check."""

    healthy: bool
    reasons: list[str] = field(default_factory=list)


def check_key_lifecycle(key: KeyRecord,
                        max_rotation_days: float = 90.0) -> KeyLifecycleVerdict:
    """Check a key's lifecycle posture."""
    reasons: list[str] = []
    if key.state == "retired":
        reasons.append("key-retired-in-use")
    if key.state == "active" and key.age_days > max_rotation_days:
        reasons.append("key-rotation-overdue")
    if key.state == "destroyed":
        reasons.append("destroyed-key-referenced")
    return KeyLifecycleVerdict(not reasons, reasons)


@dataclass
class FIPSPosture:
    """An HSM's FIPS posture."""

    module: HSMModule
    approved_mode: bool = False
    approved_key_sizes: bool = False


@dataclass
class FIPSVerdict:
    """Result of a FIPS-posture check."""

    compliant: bool
    reasons: list[str] = field(default_factory=list)


def check_fips_posture(posture: FIPSPosture) -> FIPSVerdict:
    """Check FIPS-140 posture."""
    reasons: list[str] = []
    if posture.module.fips_level < 2:
        reasons.append("fips-level-below-2")
    if not posture.module.self_test_passed:
        reasons.append("self-test-failed")
    if not posture.approved_mode:
        reasons.append("non-approved-mode")
    if not posture.approved_key_sizes:
        reasons.append("non-approved-key-sizes")
    return FIPSVerdict(not reasons, reasons)


@dataclass
class HSMPartition:
    """An HSM partition."""

    partition_id: str
    admin_users: frozenset[str] = frozenset()
    require_mfa: bool = False


@dataclass
class PartitionVerdict:
    """Result of a partition check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_partition(partition: HSMPartition,
                    admin_name: str = "") -> PartitionVerdict:
    """Check an HSM partition's access control."""
    reasons: list[str] = []
    if not partition.admin_users:
        reasons.append("no-admin-users")
    if not partition.require_mfa:
        reasons.append("no-partition-mfa")
    if admin_name and admin_name not in partition.admin_users:
        reasons.append("admin-not-authorized")
    return PartitionVerdict(not reasons, reasons)


@dataclass
class HSMCommand:
    """A command sent to an HSM partition."""

    command_id: str
    partition_id: str
    caller: str = ""
    action: str = "key-generate"


@dataclass
class CommandVerdict:
    """Result of a command authorization."""

    authorized: bool
    reason: str


def authorize_command(command: HSMCommand,
                      partition: HSMPartition) -> CommandVerdict:
    """Authorize an HSM command against a partition."""
    if command.partition_id != partition.partition_id:
        return CommandVerdict(False, "partition-mismatch")
    if command.caller not in partition.admin_users:
        return CommandVerdict(False, "caller-not-authorized")
    return CommandVerdict(True, "command-authorized")


@dataclass
class HSMRisk:
    """An HSM-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_hsm_risk(module: HSMModule,
                   ceremony: CeremonyVerdict,
                   lifecycle: KeyLifecycleVerdict,
                   fips: FIPSVerdict,
                   partition: PartitionVerdict) -> HSMRisk:
    """Score HSM risk from module, ceremony, lifecycle, FIPS, and
    partition factors."""
    score = 0.0
    factors: list[str] = []
    if module.fips_level < 2:
        score += 25.0
        factors.append("fips-level-low")
    if not ceremony.completed:
        score += 25.0
        factors.extend(ceremony.reasons)
    if not lifecycle.healthy:
        score += 20.0
        factors.extend(lifecycle.reasons)
    if not fips.compliant:
        score += 20.0
        factors.extend(fips.reasons)
    if not partition.safe:
        score += 15.0
        factors.extend(partition.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return HSMRisk(score, level, factors)
