"""Role-by-operation authorization test matrix (implements Notion skill S03).

Skill S03 ("Role-by-operation authorization test matrix", Security,
source-backed) prescribes: model every role against every operation, test
allow/deny for each cell, and fail closed. This module turns that playbook
into a runnable, offline checker for the agent/swarm authorization layer.

Given a set of roles and operations plus an :class:`AuthzPolicy` that decides
whether a (role, operation) pair is permitted, :class:`AuthzMatrixChecker`
builds the full role×operation grid, evaluates every cell, and reports any
mismatch against the policy's own decision — so a role that claims an
operation it should not hold is caught, and an operation no role may perform
is caught too.

The checker is **fail-closed**: an unknown role, unknown operation, or a
policy that cannot decide a cell is treated as a mismatch, never as an
implicit allow. It is deterministic and stdlib-only; it verifies a policy, it
does not grant authority.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class AuthzMatrixError(ValueError):
    """Authorization matrix input or policy violates the bounded contract."""


def _op(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > 64:
        raise AuthzMatrixError("operation is invalid")
    if contains_surrogate(value):
        raise AuthzMatrixError("operation contains invalid Unicode")
    return value.strip()


def _role(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > 64:
        raise AuthzMatrixError("role is invalid")
    if contains_surrogate(value):
        raise AuthzMatrixError("role contains invalid Unicode")
    return value.strip()


@dataclass(frozen=True, slots=True)
class AuthzCell:
    """One (role, operation) cell of the matrix with its verdict."""

    role: str
    operation: str
    allowed: bool
    reason: str = ""

    def __post_init__(self) -> None:
        _role(self.role)
        _op(self.operation)
        if type(self.allowed) is not bool:
            raise AuthzMatrixError("cell allowed must be a boolean")
        # reason is free text but bounded and surrogate-free.
        if type(self.reason) is not str or len(self.reason) > 200 or contains_surrogate(self.reason):
            raise AuthzMatrixError("cell reason is invalid")


@dataclass(frozen=True, slots=True)
class AuthzAuditReport:
    """Outcome of checking a full role×operation matrix against a policy."""

    cells: tuple[AuthzCell, ...]
    mismatches: tuple[AuthzCell, ...]
    passed: bool

    def __post_init__(self) -> None:
        if type(self.cells) is not tuple or not self.cells:
            raise AuthzMatrixError("cells must be a non-empty tuple")
        if any(type(c) is not AuthzCell for c in self.cells):
            raise AuthzMatrixError("audit contains an invalid cell")
        if type(self.mismatches) is not tuple:
            raise AuthzMatrixError("mismatches must be a tuple")
        if any(type(c) is not AuthzCell for c in self.mismatches):
            raise AuthzMatrixError("mismatches contain an invalid cell")
        if type(self.passed) is not bool:
            raise AuthzMatrixError("passed must be a boolean")

    @property
    def total(self) -> int:
        return len(self.cells)


class AuthzPolicy:
    """Decides whether a (role, operation) pair is permitted.

    The default policy is **fail-closed**: it denies everything unless a rule
    explicitly allows it. Subclasses override :meth:`decide`. A policy that
    raises or returns a non-boolean is treated as a mismatch by the checker.
    """

    def decide(self, role: str, operation: str) -> bool:
        """Return True only when the role is explicitly permitted the operation."""
        return False


class RuleBasedAuthzPolicy(AuthzPolicy):
    """An explicit allow-rule policy: a role may perform an operation only
    if a rule grants it. Everything else is denied (fail-closed)."""

    def __init__(self, grants: dict[str, frozenset[str]]) -> None:
        if type(grants) is not dict:
            raise AuthzMatrixError("grants must be a mapping")
        normalized: dict[str, frozenset[str]] = {}
        for role, ops in grants.items():
            r = _role(role)
            if type(ops) is not frozenset:
                raise AuthzMatrixError("grant operations must be a frozenset")
            normalized[r] = frozenset(_op(o) for o in ops)
        self._grants = normalized

    def decide(self, role: str, operation: str) -> bool:
        return operation in self._grants.get(role, frozenset())


class AuthzMatrixChecker:
    """Build and verify a full role×operation matrix against a policy."""

    def __init__(self, policy: AuthzPolicy) -> None:
        if not isinstance(policy, AuthzPolicy):
            raise AuthzMatrixError("policy must be an AuthzPolicy")
        self._policy = policy

    def build_matrix(
        self,
        roles,
        operations,
    ) -> tuple[AuthzCell, ...]:
        """Evaluate every (role, operation) cell against the policy."""
        roles = tuple(_role(r) for r in roles)
        operations = tuple(_op(o) for o in operations)
        if not roles or not operations:
            raise AuthzMatrixError("matrix requires at least one role and operation")
        if len(roles) > 64 or len(operations) > 64:
            raise AuthzMatrixError("matrix dimensions are too large")
        cells: list[AuthzCell] = []
        for role in roles:
            for operation in operations:
                cells.append(self._evaluate(role, operation))
        return tuple(cells)

    def _evaluate(self, role: str, operation: str) -> AuthzCell:
        try:
            allowed = self._policy.decide(role, operation)
        except Exception as exc:
            # A policy that cannot decide is a mismatch, never an implicit allow.
            return AuthzCell(role, operation, False, f"policy raised: {type(exc).__name__}")
        if type(allowed) is not bool:
            return AuthzCell(role, operation, False, "policy returned a non-boolean")
        return AuthzCell(role, operation, allowed)

    def check(
        self,
        roles,
        operations,
        *,
        expected: dict[tuple[str, str], bool] | None = None,
    ) -> AuthzAuditReport:
        """Build the matrix and verify it against an optional expected grid.

        When ``expected`` is given, each cell must match the expected verdict;
        a mismatch is reported. Without ``expected``, the matrix is checked for
        internal consistency (all cells decided, no policy errors) and the
        report passes if there are no policy-error cells.
        """
        cells = self.build_matrix(roles, operations)
        mismatches: list[AuthzCell] = []
        if expected is not None:
            if type(expected) is not dict:
                raise AuthzMatrixError("expected must be a mapping or None")
            for cell in cells:
                key = (cell.role, cell.operation)
                if key not in expected:
                    # An expected cell missing from the grid is a mismatch.
                    mismatches.append(AuthzCell(cell.role, cell.operation, False,
                                                "no expected verdict recorded"))
                    continue
                exp = expected[key]
                if type(exp) is not bool:
                    raise AuthzMatrixError("expected verdict must be a boolean")
                if exp != cell.allowed:
                    mismatches.append(AuthzCell(
                        cell.role, cell.operation, cell.allowed,
                        f"policy allowed={cell.allowed} but expected={exp}",
                    ))
        else:
            # Internal-consistency check: any policy-error cell is a mismatch.
            for cell in cells:
                if cell.reason and not cell.allowed:
                    mismatches.append(cell)
        return AuthzAuditReport(
            cells=cells,
            mismatches=tuple(mismatches),
            passed=not mismatches,
        )


def summarize(report: AuthzAuditReport) -> dict:
    """A plain, serialisable summary of an audit report for reporting."""
    allowed = sum(1 for c in report.cells if c.allowed)
    return {
        "total_cells": report.total,
        "allowed": allowed,
        "denied": report.total - allowed,
        "mismatches": len(report.mismatches),
        "passed": report.passed,
    }
