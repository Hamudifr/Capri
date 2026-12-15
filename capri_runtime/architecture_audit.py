"""Architecture audit ledger — the 12-layer stack model, made bounded.

ECC's ``agent-architecture-audit`` skill diagnoses agent systems that hide
failures behind wrapper layers, stale memory, retry loops, or transport
mutation. It models every agent system as a **12-layer stack** (system prompt,
session history, long-term memory, distillation, active recall, tool selection,
tool execution, tool interpretation, answer shaping, platform rendering, hidden
repair loops, persistence) and produces **severity-ranked findings** with a
code-first fix plan.

This module turns that diagnostic into a deterministic, count-backed ledger.
`Layer` enumerates the 12 layers. An `AuditFinding` captures a symptom, its
mechanism, the responsible layer, the root cause, evidence, confidence, and a
severity. An `ArchitectureAudit` collects findings, ranks them by severity
(critical → high → medium → low), and produces an ordered, code-first fix plan.

The point is that "the agent is getting worse" becomes a diagnosable, ranked
list of which layer corrupted what — not a vague impression. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from capri_core.validation import contains_surrogate


class ArchitectureAuditError(ValueError):
    """Architecture audit input violates the bounded contract."""


class Layer(str, Enum):
    """The 12 layers of the agent stack."""

    SYSTEM_PROMPT = "system_prompt"
    SESSION_HISTORY = "session_history"
    LONG_TERM_MEMORY = "long_term_memory"
    DISTILLATION = "distillation"
    ACTIVE_RECALL = "active_recall"
    TOOL_SELECTION = "tool_selection"
    TOOL_EXECUTION = "tool_execution"
    TOOL_INTERPRETATION = "tool_interpretation"
    ANSWER_SHAPING = "answer_shaping"
    PLATFORM_RENDERING = "platform_rendering"
    HIDDEN_REPAIR_LOOPS = "hidden_repair_loops"
    PERSISTENCE = "persistence"


ALL_LAYERS = tuple(Layer)


class Severity(str, Enum):
    """Severity of a finding, with a fix-priority order."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# Severity rank for sorting: critical first.
_SEVERITY_RANK = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
}


def _text(value, field_name, maximum, *, empty=False):
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise ArchitectureAuditError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise ArchitectureAuditError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class AuditFinding:
    """One severity-ranked finding from an architecture audit."""

    symptom: str
    mechanism: str
    layer: Layer
    root_cause: str
    evidence: str
    severity: Severity
    confidence: float

    def __post_init__(self) -> None:
        _text(self.symptom, "symptom", 512)
        _text(self.mechanism, "mechanism", 512)
        if not isinstance(self.layer, Layer):
            raise ArchitectureAuditError("layer must be a Layer")
        _text(self.root_cause, "root_cause", 512)
        _text(self.evidence, "evidence", 512, empty=True)
        if not isinstance(self.severity, Severity):
            raise ArchitectureAuditError("severity must be a Severity")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, float) \
                or not 0.0 <= self.confidence <= 1.0:
            raise ArchitectureAuditError("confidence must be a float in [0, 1]")


@dataclass(frozen=True, slots=True)
class ArchitectureAudit:
    """A severity-ranked architecture audit with a code-first fix plan."""

    target: str
    findings: tuple
    fix_plan: tuple

    def __post_init__(self) -> None:
        _text(self.target, "target", 256)
        if type(self.findings) is not tuple or any(
                type(f) is not AuditFinding for f in self.findings):
            raise ArchitectureAuditError("findings must be a tuple of AuditFinding")
        if type(self.fix_plan) is not tuple or any(
                type(x) is not str or len(x) > 512 for x in self.fix_plan):
            raise ArchitectureAuditError("fix_plan must be a tuple of strings")

    @property
    def ranked_findings(self) -> tuple:
        """Findings ordered by severity (critical first), then confidence."""
        return tuple(sorted(
            self.findings,
            key=lambda f: (_SEVERITY_RANK[f.severity], -f.confidence),
        ))

    @property
    def highest_severity(self) -> Severity | None:
        """The most severe level present, or None if there are no findings."""
        if not self.findings:
            return None
        return min(self.findings, key=lambda f: _SEVERITY_RANK[f.severity]).severity

    def findings_at(self, severity: Severity) -> tuple:
        """Findings at a given severity, in ranked order."""
        if not isinstance(severity, Severity):
            raise ArchitectureAuditError("severity must be a Severity")
        return tuple(f for f in self.ranked_findings if f.severity is severity)


def build_audit(target, findings, fix_plan=()) -> ArchitectureAudit:
    """Construct an :class:`ArchitectureAudit`, validating the inputs.

    ``findings`` is a tuple of :class:`AuditFinding`; ``fix_plan`` is a tuple
    of fix-step strings (code-first). The audit ranks findings internally via
    ``ranked_findings``.
    """
    if type(target) is not str or not target.strip() or len(target) > 256:
        raise ArchitectureAuditError("target is invalid")
    if contains_surrogate(target):
        raise ArchitectureAuditError("target contains invalid Unicode")
    if type(findings) is not tuple or any(type(f) is not AuditFinding for f in findings):
        raise ArchitectureAuditError("findings must be a tuple of AuditFinding")
    if type(fix_plan) is not tuple or any(
            type(x) is not str or len(x) > 512 for x in fix_plan):
        raise ArchitectureAuditError("fix_plan must be a tuple of strings")
    return ArchitectureAudit(target, findings, fix_plan)


@dataclass(slots=True)
class AuditLedger:
    """A bounded FIFO history of architecture audits."""

    max_size: int = 16
    _audits: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) \
                or not 1 <= self.max_size <= 64:
            raise ArchitectureAuditError("max_size must be an integer from 1 through 64")

    def record(self, target, findings, fix_plan=()) -> ArchitectureAudit:
        """Build and record an audit, evicting the oldest if bounded."""
        audit = build_audit(target, findings, fix_plan)
        self._audits.append(audit)
        if len(self._audits) > self.max_size:
            del self._audits[: len(self._audits) - self.max_size]
        return audit

    def all(self) -> tuple:
        return tuple(self._audits)

    def count(self) -> int:
        return len(self._audits)
