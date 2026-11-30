"""
S230 — Distributed-training engineering.

Distributed training coordinates multiple workers to train a single
model: cluster topology, synchronization strategy, fault tolerance,
checkpointing, and throughput. This module models the engineering
posture of a training cluster and a distributed training job, and a
composite distributed-training risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class DistributedError(Exception):
    """Raised for invalid distributed-training-engineering inputs."""


@dataclass(frozen=True)
class ClusterSpec:
    """A training-cluster specification with its coordination posture."""
    spec_id: str
    nodes_configured: bool
    sync_verified: bool
    fault_tolerant: bool
    communication_secure: bool


    def __post_init__(self) -> None:
        if not self.spec_id or not self.spec_id.strip():
            raise DistributedError("ClusterSpec requires a spec_id")


@dataclass(frozen=True)
class TrainingJob:
    """A distributed training job with its strategy and checkpoint posture."""
    job_id: str
    spec: ClusterSpec
    strategy_set: bool
    checkpoint_interval_set: bool
    progress_tracked: bool


    def __post_init__(self) -> None:
        if not self.job_id or not self.job_id.strip():
            raise DistributedError("TrainingJob requires a job_id")


@dataclass(frozen=True)
class DistributedRun:
    """A distributed-training run with its outcome posture."""
    run_id: str
    job: TrainingJob
    throughput_verified: bool
    wall_clock_bounded: bool
    completion_verified: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise DistributedError("DistributedRun requires a run_id")


@dataclass(frozen=True)
class SpecVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class JobVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DistributedRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_spec(spec: ClusterSpec) -> SpecVerdict:
    reasons: List[str] = []
    if not spec.nodes_configured:
        reasons.append("nodes-unconfigured")
    if not spec.sync_verified:
        reasons.append("sync-unverified")
    if not spec.fault_tolerant:
        reasons.append("fault-tolerance-missing")
    if not spec.communication_secure:
        reasons.append("communication-insecure")
    return SpecVerdict(not reasons, reasons)


def check_job(job: TrainingJob) -> JobVerdict:
    reasons: List[str] = []
    if not job.strategy_set:
        reasons.append("strategy-unset")
    if not job.checkpoint_interval_set:
        reasons.append("checkpoint-unset")
    if not job.progress_tracked:
        reasons.append("progress-untracked")
    return JobVerdict(not reasons, reasons)


def score_distributed_risk(
    run: DistributedRun, spec_verdict: SpecVerdict,
    job_verdict: JobVerdict, stall: bool = False,
) -> DistributedRisk:
    """Score a distributed-training run's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if stall:
        score += 30.0
        factors.append("training-stall")
    for reason in spec_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in job_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not run.throughput_verified:
        score += 15.0
        factors.append("throughput-unverified")
    if not run.completion_verified:
        score += 10.0
        factors.append("completion-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return DistributedRisk(score, level, factors)


__all__ = [
    "ClusterSpec",
    "TrainingJob",
    "DistributedRun",
    "DistributedError",
    "SpecVerdict",
    "JobVerdict",
    "DistributedRisk",
    "check_spec",
    "check_job",
    "score_distributed_risk",
]
