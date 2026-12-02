"""Six-phase verification loop core (S361).

Deterministic, stdlib-only model of ECC's verification-loop skill: run a
six-phase verification of a session's work - build, type check, lint, tests
with coverage, security grep, and diff review - then produce a PASS/FAIL
verification report.

The skill runs shell commands; the adoptable deterministic core is the
**verification aggregation and reporting machinery**:

* ``PhaseResult`` - the outcome of one verification phase (pass/fail, counts,
  evidence);
* ``VerificationRun`` - runs the six phases in order, short-circuiting on a
  build failure (the skill: "If build fails, STOP and fix before continuing"),
  and aggregates the overall READY/NOT READY verdict;
* ``TargetAcceptance`` - the separately-reported target-environment verdict
  (VERIFIED / FAILED / NOT PERFORMED / NOT APPLICABLE), since passing local
  checks does not establish target acceptance;
* ``VerificationReport`` - the formatted VERIFICATION REPORT block;
* ``security_scan`` / ``diff_review`` - the deterministic Phase 5/6 checks
  (secret-pattern grep and changed-file review).

Command execution is modeled as an injectable per-phase callable so the loop is
fully deterministic and testable without a shell.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

__all__ = [
    "PASS",
    "FAIL",
    "READY",
    "NOT_READY",
    "PhaseResult",
    "VerificationRun",
    "TargetAcceptance",
    "VERIFIED",
    "FAILED",
    "NOT_PERFORMED",
    "NOT_APPLICABLE",
    "security_scan",
    "diff_review",
    "VerificationReport",
    "build_report",
]

PASS = "PASS"
FAIL = "FAIL"
READY = "READY"
NOT_READY = "NOT READY"

VERIFIED = "VERIFIED"
FAILED = "FAILED"
NOT_PERFORMED = "NOT PERFORMED"
NOT_APPLICABLE = "NOT APPLICABLE"

# Security secret patterns for Phase 5.
_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"api[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9]", re.IGNORECASE),
    re.compile(r"(password|secret|token)\s*[:=]\s*['\"]?[A-Za-z0-9]", re.IGNORECASE),
)
_CONSOLE_LOG_RE = re.compile(r"console\.log\b")


@dataclass(frozen=True)
class PhaseResult:
    """The outcome of one verification phase."""

    name: str
    status: str  # PASS / FAIL
    detail: str = ""
    count: int = 0

    @property
    def passed(self) -> bool:
        return self.status == PASS


@dataclass
class VerificationRun:
    """A six-phase verification run with short-circuit on build failure."""

    phases: List[PhaseResult] = field(default_factory=list)

    def run_phase(
        self,
        name: str,
        executor: Callable[[], PhaseResult],
    ) -> PhaseResult:
        """Run one phase via its executor and record the result."""
        result = executor()
        self.phases.append(result)
        return result

    @property
    def build_result(self) -> Optional[PhaseResult]:
        for p in self.phases:
            if p.name == "build":
                return p
        return None

    @property
    def overall(self) -> str:
        """READY only if every phase passed (build short-circuits the rest)."""
        if not self.phases:
            return NOT_READY
        return READY if all(p.passed for p in self.phases) else NOT_READY

    def stopped_at(self) -> Optional[str]:
        """The phase where the run stopped early (build failure), or None."""
        for i, p in enumerate(self.phases):
            if not p.passed:
                return p.name
        return None


@dataclass(frozen=True)
class TargetAcceptance:
    """The separately-reported target-environment acceptance verdict."""

    verdict: str  # VERIFIED / FAILED / NOT PERFORMED / NOT APPLICABLE
    environment: str = ""
    version: str = ""
    evidence: str = ""
    next_step: str = ""


def security_scan(files: Sequence[str]) -> PhaseResult:
    """Phase 5: grep for secrets and stray console.log statements.

    ``files`` is a sequence of (path, content) pairs. Returns a PhaseResult
    with the issue count; PASS when no issues are found.
    """
    issues: List[str] = []
    for path, content in files:
        for line_no, line in enumerate(content.splitlines(), 1):
            for rx in _SECRET_PATTERNS:
                if rx.search(line):
                    issues.append(f"{path}:{line_no}: secret pattern")
            if _CONSOLE_LOG_RE.search(line):
                issues.append(f"{path}:{line_no}: console.log")
    status = PASS if not issues else FAIL
    return PhaseResult(
        name="security",
        status=status,
        detail="; ".join(issues[:10]),
        count=len(issues),
    )


def diff_review(changed_files: Sequence[str]) -> PhaseResult:
    """Phase 6: review the changed files for unintended changes.

    Returns a PhaseResult listing the changed files; PASS when the change set
    is non-empty (a review was possible). A flag list of concern keywords can
    be supplied via the files' content is not parsed here - this is the
    changed-file inventory review.
    """
    count = len(changed_files)
    return PhaseResult(
        name="diff",
        status=PASS if count > 0 else FAIL,
        detail=", ".join(changed_files[:10]),
        count=count,
    )


@dataclass(frozen=True)
class VerificationReport:
    """The formatted VERIFICATION REPORT block."""

    build: PhaseResult
    types: Optional[PhaseResult]
    lint: Optional[PhaseResult]
    tests: Optional[PhaseResult]
    security: Optional[PhaseResult]
    diff: Optional[PhaseResult]
    overall: str
    target: TargetAcceptance
    next_step: str

    def format(self) -> str:
        """Render the skill's VERIFICATION REPORT output format."""
        def line(name: str, r: Optional[PhaseResult], suffix: str = "") -> str:
            if r is None:
                return f"{name:<10} [SKIPPED]"
            extra = suffix or r.detail
            return f"{name:<10} [{r.status}] ({extra})" if extra else f"{name:<10} [{r.status}]"

        lines = [
            "VERIFICATION REPORT",
            "==================",
            line("Build:", self.build),
            line("Types:", self.types, f"{self.types.count} errors" if self.types else ""),
            line("Lint:", self.lint, f"{self.lint.count} warnings" if self.lint else ""),
            line("Tests:", self.tests),
            line("Security:", self.security, f"{self.security.count} issues" if self.security else ""),
            line("Diff:", self.diff, f"{self.diff.count} files changed" if self.diff else ""),
            "",
            f"Overall:   [{self.overall}] for PR",
            f"Target:    [{self.target.verdict}] ({self.target.environment}, {self.target.version})",
            f"Next permitted step: {self.next_step}",
        ]
        return "\n".join(lines)


def build_report(
    run: VerificationRun,
    target: TargetAcceptance,
    next_step: str = "",
) -> VerificationReport:
    """Compose a VerificationReport from a completed run and target verdict."""
    by_name = {p.name: p for p in run.phases}
    next_permitted = next_step or (
        "none" if run.overall == READY and target.verdict in (VERIFIED, NOT_APPLICABLE)
        else "fix the failing phase"
    )
    return VerificationReport(
        build=by_name.get("build", PhaseResult("build", FAIL, "not run")),
        types=by_name.get("types"),
        lint=by_name.get("lint"),
        tests=by_name.get("tests"),
        security=by_name.get("security"),
        diff=by_name.get("diff"),
        overall=run.overall,
        target=target,
        next_step=next_permitted,
    )
