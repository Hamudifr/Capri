"""Endpoint security / EDR (S89): process trees, persistence,
behavioral detection, hooking.

A dependency-free reference model of the endpoint-security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Process model: parent-child trees, command lines, integrity levels
- Persistence detection: registry/startup-item, scheduled-task,
  service, and cron-style persistence
- Behavioral detection: process injection, suspicious parent chains,
  credential-access patterns
- Hooking detection: API-hook and DLL-injection heuristics
- Endpoint risk scoring from telemetry events
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "EndpointError",
    "Process",
    "ProcessTree",
    "PersistenceMechanism",
    "PersistenceItem",
    "PersistenceDetector",
    "BehaviorEvent",
    "BehaviorVerdict",
    "analyze_behavior",
    "HookingSignal",
    "HookingVerdict",
    "detect_hooking",
    "EndpointAssessment",
    "score_endpoint",
]


class EndpointError(Exception):
    """Raised on invalid endpoint-security inputs."""


@dataclass
class Process:
    """A running process."""

    pid: int
    name: str
    parent_pid: int = 0
    command_line: str = ""
    integrity: str = "medium"  # low, medium, high, system
    signed: bool = True

    def __post_init__(self) -> None:
        if self.integrity not in ("low", "medium", "high", "system"):
            raise EndpointError(f"unknown integrity: {self.integrity}")


@dataclass
class ProcessTree:
    """A process tree with lookup and path resolution."""

    processes: dict[int, Process] = field(default_factory=dict)

    def add(self, process: Process) -> None:
        self.processes[process.pid] = process

    def get(self, pid: int) -> Process | None:
        return self.processes.get(pid)

    def path(self, pid: int) -> list[Process]:
        """The ancestor chain from the root to the process."""
        chain: list[Process] = []
        current = self.processes.get(pid)
        while current is not None:
            chain.append(current)
            if current.parent_pid == 0:
                break
            current = self.processes.get(current.parent_pid)
        return list(reversed(chain))

    def children(self, pid: int) -> list[Process]:
        return [p for p in self.processes.values()
                if p.parent_pid == pid]


class PersistenceMechanism:
    """Persistence mechanism categories."""

    REGISTRY = "registry"
    SCHEDULED_TASK = "scheduled-task"
    SERVICE = "service"
    STARTUP_ITEM = "startup-item"
    CRON = "cron"


@dataclass
class PersistenceItem:
    """A persistence mechanism instance."""

    mechanism: str
    location: str
    payload: str = ""
    suspicious: bool = False

    def __post_init__(self) -> None:
        valid = {
            PersistenceMechanism.REGISTRY,
            PersistenceMechanism.SCHEDULED_TASK,
            PersistenceMechanism.SERVICE,
            PersistenceMechanism.STARTUP_ITEM,
            PersistenceMechanism.CRON,
        }
        if self.mechanism not in valid:
            raise EndpointError(f"unknown mechanism: {self.mechanism}")


@dataclass
class PersistenceDetector:
    """A persistence detector over a set of items."""

    items: list[PersistenceItem] = field(default_factory=list)

    def add(self, item: PersistenceItem) -> None:
        self.items.append(item)

    @property
    def has_persistence(self) -> bool:
        return any(item.suspicious for item in self.items)

    def suspicious_items(self) -> list[PersistenceItem]:
        return [i for i in self.items if i.suspicious]

    def mechanisms(self) -> set[str]:
        return {i.mechanism for i in self.items if i.suspicious}


# Behavior event types.
BEHAVIOR_INJECTION = "process-injection"
BEHAVIOR_CREDENTIAL_ACCESS = "credential-access"
BEHAVIOR_SUSPICIOUS_PARENT = "suspicious-parent"
BEHAVIOR_DEFENSE_EVASION = "defense-evasion"
BEHAVIOR_LATERAL = "lateral-movement"


@dataclass
class BehaviorEvent:
    """A single behavioral telemetry event."""

    event_type: str
    process: str
    detail: str = ""
    severity: str = "medium"  # low, medium, high, critical


@dataclass
class BehaviorVerdict:
    """Result of behavioral analysis."""

    malicious: bool
    score: float
    reasons: list[str] = field(default_factory=list)


# Parent processes that are common launchers for attacks.
SUSPICIOUS_PARENTS = frozenset({
    "cmd.exe", "powershell.exe", "pwsh.exe", "wscript.exe",
    "cscript.exe", "mshta.exe", "rundll32.exe", "regsvr32.exe",
})


def analyze_behavior(events: list[BehaviorEvent],
                     tree: ProcessTree | None = None) -> BehaviorVerdict:
    """Score behavioral events for maliciousness.

    - process-injection and credential-access are high-severity;
    - suspicious parent processes (cmd/powershell launching children)
      raise the score;
    - defense-evasion and lateral movement add to the score.
    """
    score = 0.0
    reasons: list[str] = []
    for event in events:
        weight = {
            "low": 10.0, "medium": 20.0, "high": 35.0,
            "critical": 50.0,
        }[event.severity]
        score += weight
        reasons.append(event.event_type)
        if event.event_type == BEHAVIOR_INJECTION:
            score += 15.0
            reasons.append("injection-penalty")
        if event.event_type == BEHAVIOR_CREDENTIAL_ACCESS:
            score += 15.0
            reasons.append("credential-penalty")
    # Suspicious parent chains in the process tree.
    if tree is not None:
        for process in tree.processes.values():
            if process.name in SUSPICIOUS_PARENTS and tree.children(
                    process.pid):
                score += 10.0
                reasons.append(f"suspicious-parent:{process.name}")
                break
    score = min(score, 100.0)
    return BehaviorVerdict(score >= 50.0, score, reasons)


@dataclass
class HookingSignal:
    """A signal about API hooking / injection."""

    kind: str           # api-hook, dll-injection, inline-patch
    target: str
    detail: str = ""


@dataclass
class HookingVerdict:
    """Result of hooking detection."""

    hooked: bool
    signals: list[str] = field(default_factory=list)


def detect_hooking(signals: list[HookingSignal]) -> HookingVerdict:
    """Detect hooking from injected signals.

    API hooks on security-sensitive functions and DLL injection into
    known processes indicate hooking.
    """
    hooked_signals: list[str] = []
    sensitive = {"NtOpenProcess", "NtProtectVirtualMemory",
                 "CreateRemoteThread", "SetWindowsHookEx"}
    for signal in signals:
        if signal.kind in ("api-hook", "inline-patch") \
                and signal.target in sensitive:
            hooked_signals.append(f"{signal.kind}:{signal.target}")
        elif signal.kind == "dll-injection":
            hooked_signals.append(f"dll-injection:{signal.target}")
    return HookingVerdict(bool(hooked_signals), hooked_signals)


@dataclass
class EndpointAssessment:
    """An endpoint risk assessment."""

    hostname: str
    risk_score: float
    risk_level: str
    factors: list[str] = field(default_factory=list)


def score_endpoint(hostname: str, behavior: BehaviorVerdict,
                   persistence: PersistenceDetector,
                   hooking: HookingVerdict) -> EndpointAssessment:
    """Score an endpoint's risk from behavior, persistence, and hooking."""
    score = 0.0
    factors: list[str] = []
    score += behavior.score * 0.5
    if persistence.has_persistence:
        score += 30.0
        factors.append("persistence")
    if hooking.hooked:
        score += 25.0
        factors.append("hooking")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return EndpointAssessment(hostname, score, level, factors)
