"""
S250 — Speech and audio-model engineering.

Speech and audio-model engineering governs models that process spoken
language: acoustic modeling, tokenization, text-to-speech, speech
recognition, and voice quality. This module models the engineering
posture of a speech config and a speech run, and a composite
speech-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class SpeechEngineeringError(Exception):
    """Raised for invalid speech-engineering inputs."""


@dataclass(frozen=True)
class SpeechConfig:
    """A speech configuration with its modeling and quality posture."""
    config_id: str
    acoustic_model_selected: bool
    speech_tokenization_set: bool
    synthesis_configured: bool
    recognition_configured: bool


    def __post_init__(self) -> None:
        if not self.config_id or not self.config_id.strip():
            raise SpeechEngineeringError("SpeechConfig requires a config_id")


@dataclass(frozen=True)
class SpeechRun:
    """A speech run with its quality and verification posture."""
    run_id: str
    config: SpeechConfig
    quality_verified: bool
    intelligibility_checked: bool
    latency_verified: bool


    def __post_init__(self) -> None:
        if not self.run_id or not self.run_id.strip():
            raise SpeechEngineeringError("SpeechRun requires a run_id")


@dataclass(frozen=True)
class SpeechOperation:
    """A speech operation combining a config and a run."""
    operation_id: str
    run: SpeechRun
    voice_consistency_checked: bool
    robustness_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise SpeechEngineeringError("SpeechOperation requires an operation_id")


@dataclass(frozen=True)
class SpeechConfigVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SpeechRunVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SpeechRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_config(config: SpeechConfig) -> SpeechConfigVerdict:
    reasons: List[str] = []
    if not config.acoustic_model_selected:
        reasons.append("acoustic-model-unselected")
    if not config.speech_tokenization_set:
        reasons.append("tokenization-unset")
    if not config.synthesis_configured:
        reasons.append("synthesis-unconfigured")
    if not config.recognition_configured:
        reasons.append("recognition-unconfigured")
    return SpeechConfigVerdict(not reasons, reasons)


def check_run(run: SpeechRun) -> SpeechRunVerdict:
    reasons: List[str] = []
    if not run.quality_verified:
        reasons.append("quality-unverified")
    if not run.intelligibility_checked:
        reasons.append("intelligibility-unchecked")
    if not run.latency_verified:
        reasons.append("latency-unverified")
    return SpeechRunVerdict(not reasons, reasons)


def score_speech_risk(
    operation: SpeechOperation, config_verdict: SpeechConfigVerdict,
    run_verdict: SpeechRunVerdict, degradation: bool = False,
) -> SpeechRisk:
    """Score a speech operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degradation:
        score += 30.0
        factors.append("speech-degradation")
    for reason in config_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in run_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.voice_consistency_checked:
        score += 15.0
        factors.append("voice-consistency-unchecked")
    if not operation.robustness_checked:
        score += 10.0
        factors.append("robustness-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return SpeechRisk(score, level, factors)


__all__ = [
    "SpeechConfig",
    "SpeechRun",
    "SpeechOperation",
    "SpeechEngineeringError",
    "SpeechConfigVerdict",
    "SpeechRunVerdict",
    "SpeechRisk",
    "check_config",
    "check_run",
    "score_speech_risk",
]
