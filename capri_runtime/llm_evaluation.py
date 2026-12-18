"""
S222 — LLM evaluation and benchmark engineering.

LLM evaluation turns model behavior into measurable signal: eval cases
with expected outputs, computed metrics, and regression-gated suites.
This module models the engineering posture of an evaluation suite, the
verification surfaces of an eval case and the computed metrics, and a
composite evaluation-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class LlmEvalError(Exception):
    """Raised for invalid LLM-evaluation inputs."""


@dataclass(frozen=True)
class EvalCase:
    """An evaluation case with its construction and grounding posture."""
    case_id: str
    prompt_present: bool
    expected_present: bool
    deterministic: bool
    rubric_defined: bool


    def __post_init__(self) -> None:
        if not self.case_id or not self.case_id.strip():
            raise LlmEvalError("EvalCase requires a case_id")


@dataclass(frozen=True)
class EvalMetric:
    """A computed evaluation metric with its validity posture."""
    metric_id: str
    metric_defined: bool
    value_finite: bool
    threshold_set: bool
    aggregated_correctly: bool


    def __post_init__(self) -> None:
        if not self.metric_id or not self.metric_id.strip():
            raise LlmEvalError("EvalMetric requires a metric_id")


@dataclass(frozen=True)
class EvalSuite:
    """An evaluation suite combining a case and a metric."""
    suite_id: str
    case: EvalCase
    metric: EvalMetric
    coverage_sufficient: bool
    regression_gated: bool


    def __post_init__(self) -> None:
        if not self.suite_id or not self.suite_id.strip():
            raise LlmEvalError("EvalSuite requires a suite_id")


@dataclass(frozen=True)
class CaseVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MetricVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EvalRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_case(case: EvalCase) -> CaseVerdict:
    reasons: List[str] = []
    if not case.prompt_present:
        reasons.append("case-prompt-missing")
    if not case.expected_present:
        reasons.append("case-expected-missing")
    if not case.deterministic:
        reasons.append("case-nondeterministic")
    if not case.rubric_defined:
        reasons.append("case-rubric-undefined")
    return CaseVerdict(not reasons, reasons)


def check_metric(metric: EvalMetric) -> MetricVerdict:
    reasons: List[str] = []
    if not metric.metric_defined:
        reasons.append("metric-undefined")
    if not metric.value_finite:
        reasons.append("metric-value-nonfinite")
    if not metric.threshold_set:
        reasons.append("metric-threshold-unset")
    if not metric.aggregated_correctly:
        reasons.append("metric-aggregation-invalid")
    return MetricVerdict(not reasons, reasons)


def score_eval_risk(
    suite: EvalSuite, case_verdict: CaseVerdict,
    metric_verdict: MetricVerdict, regression: bool = False,
) -> EvalRisk:
    """Score an evaluation suite's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if regression:
        score += 30.0
        factors.append("eval-regression")
    for reason in case_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in metric_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not suite.coverage_sufficient:
        score += 15.0
        factors.append("coverage-insufficient")
    if not suite.regression_gated:
        score += 10.0
        factors.append("regression-ungated")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return EvalRisk(score, level, factors)


__all__ = [
    "EvalCase",
    "EvalMetric",
    "EvalSuite",
    "LlmEvalError",
    "CaseVerdict",
    "MetricVerdict",
    "EvalRisk",
    "check_case",
    "check_metric",
    "score_eval_risk",
]
