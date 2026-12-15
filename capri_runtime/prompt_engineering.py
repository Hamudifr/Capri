"""
S220 — Prompt engineering.

Prompt engineering governs how a language model is instructed: the
template and system prompt, the chosen strategy (chain-of-thought,
few-shot, self-consistency), and the token budget. This module models
the engineering posture of a prompt request, the verification surfaces
of the prompt template and the prompt strategy, and a composite
prompt-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class PromptError(Exception):
    """Raised for invalid prompt-engineering inputs."""


@dataclass(frozen=True)
class PromptTemplate:
    """A prompt template with its structure and budget posture."""
    template_id: str
    system_prompt_present: bool
    variables_declared: bool
    token_budget_valid: bool
    output_format_declared: bool


    def __post_init__(self) -> None:
        if not self.template_id or not self.template_id.strip():
            raise PromptError("PromptTemplate requires a template_id")


@dataclass(frozen=True)
class PromptStrategy:
    """A prompt strategy with its technique posture."""
    strategy_id: str
    chain_of_thought: bool
    few_shot_examples: bool
    self_consistency: bool
    delimiters_safe: bool


    def __post_init__(self) -> None:
        if not self.strategy_id or not self.strategy_id.strip():
            raise PromptError("PromptStrategy requires a strategy_id")


@dataclass(frozen=True)
class PromptRequest:
    """A prompt request combining a template and a strategy."""
    request_id: str
    template: PromptTemplate
    strategy: PromptStrategy
    user_prompt_present: bool
    instruction_clear: bool


    def __post_init__(self) -> None:
        if not self.request_id or not self.request_id.strip():
            raise PromptError("PromptRequest requires a request_id")


@dataclass(frozen=True)
class TemplateVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class StrategyVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PromptRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_template(template: PromptTemplate) -> TemplateVerdict:
    reasons: List[str] = []
    if not template.system_prompt_present:
        reasons.append("system-prompt-missing")
    if not template.variables_declared:
        reasons.append("variables-undeclared")
    if not template.token_budget_valid:
        reasons.append("token-budget-invalid")
    if not template.output_format_declared:
        reasons.append("output-format-undeclared")
    return TemplateVerdict(not reasons, reasons)


def check_strategy(strategy: PromptStrategy) -> StrategyVerdict:
    reasons: List[str] = []
    if not strategy.chain_of_thought:
        reasons.append("chain-of-thought-absent")
    if not strategy.few_shot_examples:
        reasons.append("few-shot-absent")
    if not strategy.self_consistency:
        reasons.append("self-consistency-absent")
    if not strategy.delimiters_safe:
        reasons.append("delimiters-unsafe")
    return StrategyVerdict(not reasons, reasons)


def score_prompt_risk(
    request: PromptRequest, template_verdict: TemplateVerdict,
    strategy_verdict: StrategyVerdict, degradation: bool = False,
) -> PromptRisk:
    """Score a prompt request's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degradation:
        score += 30.0
        factors.append("prompt-degradation")
    for reason in template_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in strategy_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not request.user_prompt_present:
        score += 15.0
        factors.append("user-prompt-missing")
    if not request.instruction_clear:
        score += 10.0
        factors.append("instruction-unclear")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return PromptRisk(score, level, factors)


__all__ = [
    "PromptTemplate",
    "PromptStrategy",
    "PromptRequest",
    "PromptError",
    "TemplateVerdict",
    "StrategyVerdict",
    "PromptRisk",
    "check_template",
    "check_strategy",
    "score_prompt_risk",
]
