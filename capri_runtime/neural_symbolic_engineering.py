"""
S258 — Neural-symbolic engineering.

Neural-symbolic engineering governs hybrid systems combining neural
perception with symbolic reasoning: symbol vocabulary, neural-symbolic
coupling, reasoning bridge, and constraint handling. This module models
the engineering posture of a neural-symbolic config and a neural-symbolic
run, and a composite neural-symbolic risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class NeuralSymbolicEngineeringError(Exception):
    """Raised for invalid neural-symbolic-engineering inputs."""


@dataclass(frozen=True)
class NeuralSymbolicConfig:
    """A neural-symbolic configuration with its hybrid-system posture."""
    config_id: str
    symbol_vocabulary_defined: bool
    neural_coupling_configured: bool
    reasoning_bridge_configured: bool
    constraints_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise NeuralSymbolicEngineeringError("NeuralSymbolicConfig requires a config_id")


@dataclass(frozen=True)
class NeuralSymbolicRun:
    """A neural-symbolic run with its execution and verification posture."""
    run_id: str
    config: NeuralSymbolicConfig
    symbolic_reasoning_executed: bool
    neural_output_verified: bool
    constraints_verified: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise NeuralSymbolicEngineeringError("NeuralSymbolicRun requires a run_id")


@dataclass(frozen=True)
class NeuralSymbolicOperation:
    """A neural-symbolic operation combining a config and a run."""
    operation_id: str
    run: NeuralSymbolicRun
    bridge_verified: bool
    consistency_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise NeuralSymbolicEngineeringError("NeuralSymbolicOperation requires an operation_id")


@dataclass(frozen=True)
class NeuralSymbolicConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class NeuralSymbolicRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class NeuralSymbolicRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: NeuralSymbolicConfig) -> NeuralSymbolicConfigVerdict:
    reasons: List[str] = []
    if not config.symbol_vocabulary_defined:
        reasons.append("symbols-undefined")
    if not config.neural_coupling_configured:
        reasons.append("coupling-unconfigured")
    if not config.reasoning_bridge_configured:
        reasons.append("bridge-unconfigured")
    if not config.constraints_configured:
        reasons.append("constraints-unconfigured")
    return NeuralSymbolicConfigVerdict(not reasons, reasons)


def check_run(run: NeuralSymbolicRun) -> NeuralSymbolicRunVerdict:
    reasons: List[str] = []
    if not run.symbolic_reasoning_executed:
        reasons.append("reasoning-unexecuted")
    if not run.neural_output_verified:
        reasons.append("neural-output-unverified")
    if not run.constraints_verified:
        reasons.append("constraints-unverified")
    return NeuralSymbolicRunVerdict(not reasons, reasons)


def score_neural_symbolic_risk(
    operation: NeuralSymbolicOperation, config_verdict: NeuralSymbolicConfigVerdict,
    run_verdict: NeuralSymbolicRunVerdict, symbol_mismatch: bool = False,
) -> NeuralSymbolicRisk:
    """Score a neural-symbolic operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if symbol_mismatch:
        score += 30.0
        factors.append("symbol-mismatch")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.bridge_verified:
        score += 15.0
        factors.append("bridge-unverified")
    if not operation.consistency_checked:
        score += 10.0
        factors.append("consistency-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return NeuralSymbolicRisk(score, level, factors)


__all__ = [
    "NeuralSymbolicConfig",
    "NeuralSymbolicRun",
    "NeuralSymbolicOperation",
    "NeuralSymbolicEngineeringError",
    "NeuralSymbolicConfigVerdict",
    "NeuralSymbolicRunVerdict",
    "NeuralSymbolicRisk",
    "check_config",
    "check_run",
    "score_neural_symbolic_risk",
]
