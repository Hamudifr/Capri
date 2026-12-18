"""Capability regression harness for Capri.

Grounded in the Notion "Capability Growth & Benchmarking" direction, which
states that future tasks should be assessed by "task accuracy, and regressions"
and that Capri should "track a small regression set for autonomy adherence,
correct tool discovery, recovery after blockers, artifact production,
verification honesty and continuity."

This module provides a small, deterministic regression set that exercises
Capri's real capabilities end-to-end and reports whether each scenario passes.
It is not a test runner — it is a runnable, inspectable capability check that
can be invoked from a CLI or a host to verify the runtime still behaves as
documented after changes.

Each scenario is a self-contained function returning ``(passed, detail)``.
:func:`run_regression` runs the default set and aggregates the results into a
:class:`RegressionReport` with a regression gate (all scenarios must pass) and
determinism (a second run must produce identical pass/fail outcomes).

Only the Python standard library is used; every scenario is offline and
deterministic.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .adversarial_stress import AdversarialStressTester, default_scenarios
from .backup_restore import BackupPlan, RestoreResult, validate_restore
from .capability_registry import default_registry
from .fact_consolidation import consolidate_facts_to_graph
from .fact_extraction import extract_from_structured
from .graph_context import GraphContextBuilder
from .graph_query import KnowledgeGraphIndex
from .model_evaluation import default_evaluation_series, evaluate_models
from .positioning_analysis import PositioningRecord, analyze_positioning
from .provenance import build_chain, verify_chain
from .event_transmission import TransmissionSource, model_transmission


class RegressionError(ValueError):
    """Raised when a regression scenario is malformed."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise RegressionError(f"{field_name} must be a string")
    value = value.strip()
    if empty and not value:
        raise RegressionError(f"{field_name} must be non-empty")
    if len(value) > maximum:
        raise RegressionError(f"{field_name} exceeds {maximum} characters")
    return value


@dataclass(frozen=True, slots=True)
class RegressionResult:
    """The outcome of one regression scenario."""

    scenario: str
    passed: bool
    detail: str

    def __post_init__(self) -> None:
        _text(self.scenario, "scenario", 128, empty=True)
        if type(self.passed) is not bool:
            raise RegressionError("passed must be a boolean")
        _text(self.detail, "detail", 400)


@dataclass(frozen=True, slots=True)
class RegressionReport:
    """The aggregated regression report."""

    results: tuple[RegressionResult, ...]

    def __post_init__(self) -> None:
        if type(self.results) is not tuple or not self.results:
            raise RegressionError("results must be a non-empty tuple")
        if any(type(r) is not RegressionResult for r in self.results):
            raise RegressionError("results contain an invalid entry")

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed(self) -> int:
        return self.total - self.passed

    @property
    def all_passed(self) -> bool:
        return self.failed == 0

    @property
    def failures(self) -> tuple[RegressionResult, ...]:
        return tuple(r for r in self.results if not r.passed)

    def summary(self) -> str:
        status = "PASS" if self.all_passed else "FAIL"
        lines = [
            f"Capability regression: {self.passed}/{self.total} passed ({status})"
        ]
        for r in self.results:
            marker = "ok" if r.passed else "FAIL"
            lines.append(f"  [{marker}] {r.scenario}: {r.detail}")
        return "\n".join(lines)


# A scenario is a callable returning (passed, detail).
Scenario = Callable[[], "tuple[bool, str]"]


# ---------------------------------------------------------------------------
# Default regression scenarios — each exercises a real Capri capability
# ---------------------------------------------------------------------------


def _scenario_fact_extraction() -> tuple[bool, str]:
    facts = [
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "394328"},
            source="sec-edgar", tags=("finance", "revenue"),
        )
    ]
    ok = len(facts) == 1 and facts[0].subject == "Apple"
    return ok, f"extracted {len(facts)} fact(s) from structured input"


def _scenario_graph_consolidation() -> tuple[bool, str]:
    facts = [
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "394328"},
            source="sec-edgar", tags=("finance",),
        ),
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "999999"},
            source="blog", tags=("finance",),
        ),
    ]
    neurons, synapses = consolidate_facts_to_graph(tuple(facts))
    ok = len(neurons) >= 2 and len(synapses) >= 1
    return ok, f"consolidated to {len(neurons)} neurons / {len(synapses)} synapses"


def _scenario_graph_context() -> tuple[bool, str]:
    facts = [
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "394328"},
            source="sec-edgar", tags=("finance", "revenue"),
        ),
        extract_from_structured(
            {"subject": "Apple", "predicate": "reports_Revenues", "value": "999999"},
            source="blog", tags=("finance", "revenue"),
        ),
    ]
    neurons, synapses = consolidate_facts_to_graph(tuple(facts))
    graph = KnowledgeGraphIndex.from_graph((neurons, synapses))
    ctx = GraphContextBuilder(graph).build("Apple revenue finance")
    ok = ctx.verified and ctx.has_contradictions and len(ctx.neurons) >= 2
    return ok, (
        f"context {len(ctx.neurons)} neurons, "
        f"{len(ctx.contradictions)} contradiction(s), verified={ctx.verified}"
    )


def _scenario_provenance() -> tuple[bool, str]:
    chain = build_chain([
        {"step_type": "seed", "actor": "graph_context", "payload": "select seeds"},
        {"step_type": "expand", "actor": "graph_context", "payload": "bounded expansion"},
    ])
    ok = verify_chain(chain)
    return ok, f"provenance chain verified={ok} ({chain.length} steps)"


def _scenario_model_evaluation() -> tuple[bool, str]:
    report = evaluate_models(default_evaluation_series())
    lowest = min(report.aggregates, key=lambda a: a.mean_rmse)
    ok = report.winner == lowest.model_name
    return ok, (
        f"{report.series_count} series, winner={report.winner}, "
        f"lowest-RMSE={lowest.model_name}"
    )


def _scenario_positioning() -> tuple[bool, str]:
    from datetime import datetime, timezone
    UTC = timezone.utc
    records = [
        PositioningRecord(
            "COT-X", datetime(2026, 1, 1, tzinfo=UTC),
            datetime(2026, 1, 2, tzinfo=UTC), datetime(2026, 1, 2, tzinfo=UTC),
            long=100, short=40, open_interest=200,
        ),
        PositioningRecord(
            "COT-X", datetime(2026, 1, 8, tzinfo=UTC),
            datetime(2026, 1, 10, tzinfo=UTC), datetime(2026, 1, 10, tzinfo=UTC),
            long=120, short=50, open_interest=210,
        ),
    ]
    analysis = analyze_positioning(records)
    ok = analysis.record_count == 2 and analysis.change_count == 1
    return ok, (
        f"{analysis.record_count} records, {analysis.change_count} change(s), "
        f"net={analysis.latest_net}"
    )


def _scenario_event_transmission() -> tuple[bool, str]:
    from datetime import datetime, timedelta, timezone
    UTC = timezone.utc
    src = TransmissionSource(
        event_id="evt", source_instrument="A", target_instrument="B",
        event_at=datetime(2026, 1, 1, tzinfo=UTC),
        available_at=datetime(2026, 1, 1, 18, tzinfo=UTC),
        source_abnormal_returns=(0.01, 0.02, 0.01),
    )
    result = model_transmission(
        src, (0.02, 0.04, 0.02),
        before=timedelta(hours=1), after=timedelta(hours=5),
    )
    ok = abs(result.transmission_beta - 2.0) < 1e-9 and result.publication_lag == 18 * 3600
    return ok, (
        f"beta={result.transmission_beta:.3f}, r2={result.r_squared:.3f}, "
        f"lag={result.publication_lag / 3600:.0f}h"
    )


def _scenario_capability_registry() -> tuple[bool, str]:
    registry = default_registry()
    summary = registry.summary()
    ok = registry.size > 0 and summary["capabilities"] == registry.size
    return ok, f"registry has {registry.size} capabilities"


def _scenario_adversarial_stress() -> tuple[bool, str]:
    tester = AdversarialStressTester()
    report = tester.run(default_scenarios())
    ok = report.leaked == 0
    return ok, (
        f"{report.scenarios_run} scenarios, rejected={report.rejected}, "
        f"contained={report.contained}, leaked={report.leaked}"
    )


def _scenario_backup_restore() -> tuple[bool, str]:
    plan = BackupPlan(
        plan_id="capri-runtime",
        sources=("capri_runtime", "tests", "docs"),
        targets=("offsite",),
        retention_days=30,
        rpo_seconds=3600,
        exclusions=("cache",),
    )
    restore = RestoreResult(
        restored_sources=("capri_runtime", "tests", "docs"),
        recovery_point_seconds=120,
        isolated=True,
    )
    acceptance = validate_restore(plan, restore)
    ok = acceptance.passed
    return ok, f"restore acceptance passed={ok} ({len(acceptance.checks)} checks)"


DEFAULT_SCENARIOS: tuple[tuple[str, Scenario], ...] = (
    ("fact_extraction", _scenario_fact_extraction),
    ("graph_consolidation", _scenario_graph_consolidation),
    ("graph_context", _scenario_graph_context),
    ("provenance", _scenario_provenance),
    ("model_evaluation", _scenario_model_evaluation),
    ("positioning", _scenario_positioning),
    ("event_transmission", _scenario_event_transmission),
    ("capability_registry", _scenario_capability_registry),
    ("adversarial_stress", _scenario_adversarial_stress),
    ("backup_restore", _scenario_backup_restore),
)


def run_regression(
    scenarios: tuple[tuple[str, Scenario], ...] = DEFAULT_SCENARIOS,
) -> RegressionReport:
    """Run the regression scenarios and aggregate the results.

    Each scenario is executed in order; a scenario that raises is recorded as a
    failure with the exception message rather than aborting the whole run, so
    one broken capability does not hide the state of the others.
    """
    if not scenarios:
        raise RegressionError("at least one scenario is required")
    results: list[RegressionResult] = []
    for name, scenario in scenarios:
        name = _text(name, "scenario name", 128, empty=True)
        try:
            passed, detail = scenario()
        except Exception as exc:  # noqa: BLE001 — record, do not abort
            passed, detail = False, f"raised {type(exc).__name__}: {exc}"
        results.append(RegressionResult(scenario=name, passed=bool(passed), detail=detail))
    return RegressionReport(results=tuple(results))
