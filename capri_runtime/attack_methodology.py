"""Attack methodology (S49): kill chain, technique mapping, detection coverage.

A dependency-free reference model of the attack-analysis layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- The cyber kill chain phases (reconnaissance -> impact)
- MITRE ATT&CK-style technique registry per phase
- Kill-chain sequence validation (a coherent attack follows phase order)
- Detection mapping: which phases have detections (ties into S46)
- Attack-scenario construction and detection-coverage scoring
"""

from __future__ import annotations

from dataclasses import dataclass, field


class AttackMethodologyError(ValueError):
    """Raised for invalid attack-methodology inputs."""


# ---------------------------------------------------------------------------
# Kill chain phases
# ---------------------------------------------------------------------------

KILL_CHAIN_PHASES: tuple[str, ...] = (
    "RECON",
    "INITIAL_ACCESS",
    "EXECUTION",
    "PERSISTENCE",
    "PRIVILEGE_ESCALATION",
    "DEFENSE_EVASION",
    "CREDENTIAL_ACCESS",
    "COLLECTION",
    "COMMAND_AND_CONTROL",
    "EXFILTRATION",
    "IMPACT",
)


def phase_order(phase: str) -> int:
    """The position of a phase in the kill chain (0 = first)."""
    try:
        return KILL_CHAIN_PHASES.index(phase)
    except ValueError:
        raise AttackMethodologyError(f"unknown kill-chain phase: {phase!r}") from None


# ---------------------------------------------------------------------------
# Technique registry (MITRE ATT&CK-inspired)
# ---------------------------------------------------------------------------

# Registry: phase -> list of representative technique names.
TECHNIQUES: dict[str, list[str]] = {
    "RECON": ["active_scanning", "gather_victim_info", "search_open_ports"],
    "INITIAL_ACCESS": ["phishing", "drive_by_compromise", "valid_accounts", "exploit_public_app"],
    "EXECUTION": ["powershell", "cmd", "scripting", "masquerade_as_legitimate"],
    "PERSISTENCE": ["scheduled_task", "registry_run_keys", "account_manipulation"],
    "PRIVILEGE_ESCALATION": ["abuse_elevation_control", "kernel_exploit", "credential_dump_reuse"],
    "DEFENSE_EVASION": ["disable_security_tools", "obfuscation", "process_injection"],
    "CREDENTIAL_ACCESS": ["credential_dumping", "keylogging", "brute_force"],
    "COLLECTION": ["data_from_local_systems", "screenshots", "clipboard_data"],
    "COMMAND_AND_CONTROL": ["c2_over_https", "dns_tunneling", "beacon_behavior"],
    "EXFILTRATION": ["exfil_over_c2", "exfil_to_cloud", "exfil_over_dns"],
    "IMPACT": ["data_destruction", "ransomware", "service_disruption"],
}


def technique_phase(technique: str) -> str:
    """The kill-chain phase a technique belongs to."""
    for phase, techniques in TECHNIQUES.items():
        if technique in techniques:
            return phase
    raise AttackMethodologyError(f"unknown technique: {technique!r}")


# ---------------------------------------------------------------------------
# Attack scenarios
# ---------------------------------------------------------------------------

@dataclass
class AttackStep:
    """One step in an attack scenario: a technique at a timestamp."""

    technique: str
    timestamp: float

    @property
    def phase(self) -> str:
        return technique_phase(self.technique)


@dataclass
class AttackScenario:
    """A sequence of attack steps."""

    name: str
    steps: list[AttackStep] = field(default_factory=list)

    def add_step(self, technique: str, timestamp: float) -> None:
        self.steps.append(AttackStep(technique, timestamp))

    def phases_covered(self) -> list[str]:
        """The kill-chain phases present, in kill-chain order."""
        present = {step.phase for step in self.steps}
        return [p for p in KILL_CHAIN_PHASES if p in present]

    def is_coherent(self) -> bool:
        """True if the scenario follows kill-chain phase order.

        Each step's phase must not come before the phase of any earlier
        step (an attack cannot exfiltrate before it has collected data).
        """
        previous = -1
        for step in self.steps:
            current = phase_order(step.phase)
            if current < previous:
                return False
            previous = current
        return True

    def first_phase(self) -> str | None:
        return self.steps[0].phase if self.steps else None


# ---------------------------------------------------------------------------
# Detection coverage
# ---------------------------------------------------------------------------

@dataclass
class Detection:
    """A detection capability mapped to a kill-chain phase."""

    phase: str
    name: str
    description: str = ""


@dataclass
class CoverageReport:
    """Detection coverage over the phases an attack actually uses."""

    covered_phases: list[str]
    uncovered_phases: list[str]

    @property
    def coverage_ratio(self) -> float:
        """Fraction of the *present* phases that have detections."""
        present = len(self.covered_phases) + len(self.uncovered_phases)
        return len(self.covered_phases) / present if present else 0.0

    def gaps(self) -> list[str]:
        return list(self.uncovered_phases)


def coverage_for_scenario(scenario: AttackScenario, detections: list[Detection]) -> CoverageReport:
    """Compute detection coverage over the phases an attack actually uses.

    Only phases present in the scenario count; the report shows which of
    those phases have a detection and which are blind spots.
    """
    covered = {d.phase for d in detections}
    phases = scenario.phases_covered()
    covered_phases = [p for p in phases if p in covered]
    uncovered_phases = [p for p in phases if p not in covered]
    return CoverageReport(covered_phases, uncovered_phases)


def best_detection_for_phase(detections: list[Detection], phase: str) -> Detection | None:
    """The first detection mapped to a phase, or None."""
    for detection in detections:
        if detection.phase == phase:
            return detection
    return None
