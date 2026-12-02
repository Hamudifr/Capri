"""Rust testing patterns core (S370).

Deterministic, stdlib-only model of ECC's rust-testing skill: Rust testing
patterns for unit, integration, async, property-based, doc, and benchmark
tests following TDD methodology. The skill ships code examples and guidance; the
adoptable deterministic core is the **classification, state-machine, and
planning machinery**:

* ``classify_test`` - classify a test declaration into its type (unit /
  integration / async / property / doc / benchmark) from its attributes;
* ``TDDPhase`` / ``next_phase`` - the RED -> GREEN -> REFACTOR -> REPEAT cycle;
* ``classify_assertion`` - classify a Rust assertion macro (equality /
  inequality / boolean / float / should_panic);
* ``COVERAGE_TARGETS`` / ``check_coverage`` - the per-code-type coverage targets
  and the pass/fail gate;
* ``TestCase`` / ``plan_test`` - deterministic test planning with type,
  assertions, and starting TDD phase;
* ``organize_tests`` - group tests by type into modules;
* ``format_plan`` - render the test plan.

The cargo/rustc execution is external; the classification and decisions are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

__all__ = [
    "TYPE_UNIT", "TYPE_INTEGRATION", "TYPE_ASYNC", "TYPE_PROPERTY",
    "TYPE_DOC", "TYPE_BENCHMARK",
    "TDD_RED", "TDD_GREEN", "TDD_REFACTOR", "TDD_REPEAT",
    "ASSERT_EQ", "ASSERT_NE", "ASSERT_BOOL", "ASSERT_FLOAT", "ASSERT_PANIC",
    "COVERAGE_TARGETS",
    "TestType",
    "classify_test",
    "TDDPhase",
    "next_phase",
    "classify_assertion",
    "check_coverage",
    "CoverageResult",
    "TestCase",
    "plan_test",
    "organize_tests",
    "format_plan",
]

TYPE_UNIT = "unit"
TYPE_INTEGRATION = "integration"
TYPE_ASYNC = "async"
TYPE_PROPERTY = "property"
TYPE_DOC = "doc"
TYPE_BENCHMARK = "benchmark"

TDD_RED = "RED"
TDD_GREEN = "GREEN"
TDD_REFACTOR = "REFACTOR"
TDD_REPEAT = "REPEAT"

ASSERT_EQ = "equality"
ASSERT_NE = "inequality"
ASSERT_BOOL = "boolean"
ASSERT_FLOAT = "float"
ASSERT_PANIC = "should_panic"

# Per-code-type coverage targets (from the skill's Coverage Targets table).
COVERAGE_TARGETS: Dict[str, Optional[int]] = {
    "critical": 100,
    "public_api": 90,
    "general": 80,
    "generated": None,  # exclude
}


@dataclass(frozen=True)
class TestType:
    """The classified type of a Rust test."""

    kind: str
    rationale: str = ""


def classify_test(declaration: str) -> TestType:
    """Classify a Rust test declaration into its type.

    Inspects attributes and markers: ``#[tokio::test]`` -> async,
    ``proptest!`` -> property, ``#[bench]`` / criterion -> benchmark, a doc
    example block -> doc, an integration-test path/``#[test]`` outside a
    ``#[cfg(test)]`` module -> integration, else unit.
    """
    d = declaration
    if "#[tokio::test]" in d or "async fn" in d:
        return TestType(TYPE_ASYNC, "async test attribute or async fn")
    if "proptest!" in d:
        return TestType(TYPE_PROPERTY, "proptest! property test")
    if "criterion" in d or "#[bench]" in d or "bench_function" in d:
        return TestType(TYPE_BENCHMARK, "criterion/benchmark harness")
    if "```" in d and "#[test]" not in d:
        return TestType(TYPE_DOC, "doc example block")
    if "#[test]" in d:
        # Integration vs unit: integration tests live in tests/ and use the
        # crate's public API; unit tests are in #[cfg(test)] modules.
        if "#[cfg(test)]" not in d and "tests/" in d:
            return TestType(TYPE_INTEGRATION, "integration test in tests/")
        return TestType(TYPE_UNIT, "#[test] in cfg(test) module")
    return TestType(TYPE_UNIT, "default unit test")


@dataclass(frozen=True)
class TDDPhase:
    """One phase of the RED-GREEN-REFACTOR-REPEAT cycle."""

    phase: str


def next_phase(phase: str) -> str:
    """Advance the TDD cycle: RED -> GREEN -> REFACTOR -> REPEAT -> RED."""
    order = (TDD_RED, TDD_GREEN, TDD_REFACTOR, TDD_REPEAT)
    if phase not in order:
        return TDD_RED
    idx = order.index(phase)
    return order[(idx + 1) % len(order)]


def classify_assertion(macro: str) -> str:
    """Classify a Rust assertion macro into its kind."""
    m = macro.strip()
    if m.startswith("assert_eq"):
        return ASSERT_EQ
    if m.startswith("assert_ne"):
        return ASSERT_NE
    if m.startswith("assert"):
        # Float comparisons use abs() < EPSILON within a boolean assert.
        if "EPSILON" in m or "abs()" in m:
            return ASSERT_FLOAT
        return ASSERT_BOOL
    if "should_panic" in m:
        return ASSERT_PANIC
    return ASSERT_BOOL


@dataclass(frozen=True)
class CoverageResult:
    """A coverage gate result."""

    code_type: str
    coverage: Optional[int]
    target: Optional[int]
    passed: bool


def check_coverage(coverage: Optional[int], code_type: str) -> CoverageResult:
    """Check a coverage percentage against the target for a code type.

    Generated/FFI bindings are excluded (target None -> always passes).
    """
    target = COVERAGE_TARGETS.get(code_type, COVERAGE_TARGETS["general"])
    if target is None:
        return CoverageResult(code_type, coverage, None, True)
    if coverage is None:
        return CoverageResult(code_type, coverage, target, False)
    return CoverageResult(code_type, coverage, target, coverage >= target)


@dataclass(frozen=True)
class TestCase:
    """A planned Rust test."""

    name: str
    test_type: str
    assertions: Tuple[str, ...]
    phase: str = TDD_RED


def plan_test(
    name: str,
    test_type: str,
    assertions: Sequence[str],
    phase: str = TDD_RED,
) -> TestCase:
    """Compose a deterministic test plan."""
    valid_types = (
        TYPE_UNIT, TYPE_INTEGRATION, TYPE_ASYNC, TYPE_PROPERTY,
        TYPE_DOC, TYPE_BENCHMARK,
    )
    ttype = test_type if test_type in valid_types else TYPE_UNIT
    valid_phase = phase if phase in (TDD_RED, TDD_GREEN, TDD_REFACTOR, TDD_REPEAT) else TDD_RED
    return TestCase(
        name=name,
        test_type=ttype,
        assertions=tuple(assertions),
        phase=valid_phase,
    )


def organize_tests(tests: Sequence[TestCase]) -> Dict[str, List[str]]:
    """Group test names by their type into modules."""
    groups: Dict[str, List[str]] = {}
    for t in tests:
        groups.setdefault(t.test_type, []).append(t.name)
    return groups


def format_plan(tests: Sequence[TestCase]) -> str:
    """Render the test plan, grouped by type."""
    lines = ["# Rust Test Plan", ""]
    groups = organize_tests(tests)
    order = (TYPE_UNIT, TYPE_INTEGRATION, TYPE_ASYNC, TYPE_PROPERTY, TYPE_DOC, TYPE_BENCHMARK)
    for ttype in order:
        if ttype not in groups:
            continue
        lines.append(f"## {ttype}")
        for name in groups[ttype]:
            tc = next(t for t in tests if t.name == name)
            lines.append(f"- {name} (phase: {tc.phase})")
        lines.append("")
    if not groups:
        lines.append("(no tests)")
    return "\n".join(lines).rstrip() + "\n"
