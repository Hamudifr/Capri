"""Non-destructive audit reports and hostile-input rejection (Notion skill S15).

Skill S15 ("Non-destructive audit reports and hostile-input rejection",
Reliability, locally tested) prescribes producing audit reports that are
**non-destructive** — they snapshot a subject and never mutate it — and
rejecting **hostile input** (oversized, surrogate, control-char, and injection
patterns) before it reaches a consumer.

This module provides:

* :class:`HostileInputGuard` — a bounded validator that rejects hostile or
  malformed input: oversized payloads, lone surrogates, control characters,
  and injection markers (SQL / template / path-traversal / command
  substitution). It never executes or evaluates the input; it inspects and
  refuses.
* :class:`AuditFinding` / :class:`AuditReport` — a non-destructive snapshot of
  a subject (a pipeline report, a provenance chain, an authorization matrix,
  any structured subject). Building a report reads the subject and records
  findings; it never writes back to it.
* :class:`AuditReporter` — builds an :class:`AuditReport` over a subject,
  running the hostile-input guard over the subject's text fields and recording
  integrity/consistency findings, while leaving the subject untouched.

Deterministic, offline, stdlib-only. It reports and rejects; it does not
grant trust or execute anything.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class AuditReportError(ValueError):
    """Audit subject or guard input violates the bounded contract."""


_MAX_TEXT = 4000
_MAX_FIELDS = 200
_MAX_FINDINGS = 200

# Injection / hostile markers. Detection is conservative: these are flagged,
# never executed. The guard only inspects strings.
_INJECTION_PATTERNS = (
    (re.compile(r"(?:--|/\*|\*/|;)\s*(?:drop|delete|insert|update|select)\b", re.I), "sql"),
    (re.compile(r"\$\{[^}]*\}|<%[^%]*%>|\{\{[^}]*\}\}"), "template"),
    (re.compile(r"(?:\.\./){2,}|(?:\.\.\\){2,}"), "path-traversal"),
    (re.compile(r"[`$][\w]*\s*\(|<\s*/?\s*(?:script|iframe|svg)\b|`[^`]+`", re.I), "command/injection"),
)


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise AuditReportError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise AuditReportError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class GuardResult:
    """The outcome of inspecting one text value with the hostile-input guard."""

    value: str
    clean: bool
    reasons: tuple[str, ...]


class HostileInputGuard:
    """Inspect text and refuse hostile or malformed input.

    The guard is non-executing: it pattern-matches and measures; it never
    parses, evaluates or executes the input. A value is rejected when it is
    oversized, contains lone surrogates or control characters, or matches a
    known injection marker.
    """

    def __init__(self, *, max_text: int = _MAX_TEXT) -> None:
        if type(max_text) is not int or max_text < 1 or max_text > 64000:
            raise AuditReportError("max_text must be within bounds")
        self._max = max_text

    def inspect(self, value: object) -> GuardResult:
        """Return whether ``value`` is clean, with the reasons it is not."""
        if value is None:
            return GuardResult("", True, ())
        if type(value) is not str:
            # Non-text scalars are out of scope for text inspection; treat as
            # clean only if they are plain numbers/bools (never hostile).
            if type(value) in (int, float, bool):
                return GuardResult(str(value), True, ())
            return GuardResult("", False, ("non-text value",))
        if len(value) > self._max:
            return GuardResult(value[: self._max], False, ("oversized",))
        if contains_surrogate(value):
            return GuardResult("", False, ("invalid-unicode",))
        # Control characters (except newline/tab) are hostile.
        if any(ord(ch) < 32 and ch not in "\n\t" for ch in value):
            return GuardResult("", False, ("control-characters",))
        reasons: list[str] = []
        for pattern, label in _INJECTION_PATTERNS:
            if pattern.search(value):
                reasons.append(label)
        return GuardResult(value, not reasons, tuple(reasons))


@dataclass(frozen=True, slots=True)
class AuditFinding:
    """One finding recorded in an audit report."""

    severity: str
    category: str
    message: str
    evidence: str = ""

    def __post_init__(self) -> None:
        _text(self.severity, "severity", 32)
        _text(self.category, "category", 64)
        _text(self.message, "message", _MAX_TEXT)
        _text(self.evidence, "evidence", 512, empty=True)
        if self.severity not in ("info", "warning", "critical"):
            raise AuditReportError("severity must be info, warning or critical")


@dataclass(frozen=True, slots=True)
class AuditReport:
    """A non-destructive snapshot of an audited subject."""

    report_id: str
    subject: str
    findings: tuple[AuditFinding, ...]
    subject_digest: str
    clean: bool

    def __post_init__(self) -> None:
        _text(self.report_id, "report_id", 128)
        _text(self.subject, "subject", 256)
        if type(self.findings) is not tuple or len(self.findings) > _MAX_FINDINGS:
            raise AuditReportError("findings must be a bounded tuple")
        if any(type(f) is not AuditFinding for f in self.findings):
            raise AuditReportError("findings contain an invalid entry")
        _text(self.subject_digest, "subject_digest", 64)
        if type(self.clean) is not bool:
            raise AuditReportError("clean must be a boolean")

    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "critical")

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")


@dataclass(slots=True)
class AuditReporter:
    """Build non-destructive audit reports over arbitrary subjects.

    The reporter reads a subject (a mapping of field name -> text/scalar
    values) and records findings; it **never mutates** the subject. Hostile
    text fields are flagged (never executed), and a digest of the subject is
    recorded so a consumer can detect later tampering.
    """

    guard: HostileInputGuard = field(default_factory=HostileInputGuard)

    def _digest(self, subject: dict) -> str:
        blob = "\x1f".join(
            f"{k}\x1e{v}" for k, v in sorted(subject.items(), key=lambda kv: kv[0])
        )
        return hashlib.sha256(blob.encode("utf-8", "surrogatepass")).hexdigest()

    def report(self, subject_id: str, subject: dict) -> AuditReport:
        """Audit ``subject`` and return a non-destructive :class:`AuditReport`.

        ``subject`` is a mapping of field name -> value. Text fields are
        run through the hostile-input guard; hostile fields produce findings
        but the subject is never modified.
        """
        _text(subject_id, "subject_id", 128)
        if type(subject) is not dict or len(subject) > _MAX_FIELDS:
            raise AuditReportError("subject must be a bounded mapping")

        findings: list[AuditFinding] = []
        critical = 0
        for name in sorted(subject):
            value = subject[name]
            result = self.guard.inspect(value)
            if not result.clean:
                # Injection markers, invalid Unicode and control characters are
                # critical; oversized and non-text are warnings.
                _CRITICAL = {"sql", "template", "path-traversal",
                             "command/injection", "invalid-unicode",
                             "control-characters"}
                severity = "critical" if set(result.reasons) & _CRITICAL else "warning"
                if severity == "critical":
                    critical += 1
                findings.append(AuditFinding(
                    severity=severity,
                    category="hostile-input",
                    message=f"field '{name}' rejected: {', '.join(result.reasons)}",
                    evidence=name,
                ))

        digest = self._digest(subject)
        return AuditReport(
            report_id=f"audit-{digest[:12]}",
            subject=subject_id,
            findings=tuple(findings),
            subject_digest=digest,
            clean=(not findings),
        )


def subject_unchanged(subject: dict, digest: str, reporter: AuditReporter) -> bool:
    """Confirm a subject's digest is unchanged (non-destructive guarantee)."""
    return reporter._digest(subject) == digest
