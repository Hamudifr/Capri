"""Cost-aware LLM pipeline - routing, budget, retry, and selection, deterministic.

ECC's ``cost-aware-llm-pipeline`` skill controls LLM API spend while keeping
quality: model routing by task complexity (cheap model for simple tasks,
expensive for complex), immutable cost tracking against a budget, narrow retry
logic (retry only transient errors, fail fast on permanent ones), and prompt
caching. Its buildable core is the **deterministic cost machinery**: route a
task to a model tier by thresholds, track cumulative spend with an immutable
tracker that never mutates, classify an error as retryable or not, and select
pipeline steps to run within a budget.

This module turns that into deterministic, offline components. `select_model`
picks a model by text length / item count against thresholds (with an explicit
override). `CostRecord` captures one call's spend; `CostTracker` is a frozen,
immutable tracker whose `add` returns a new tracker (never mutates), exposing
`total_cost`, `remaining`, and `over_budget`. `is_retryable` classifies an error
kind (transient vs permanent/auth/validation) and `retry_decision` decides
whether to retry given the attempt count. `plan_pipeline` greedily selects
steps by priority to fit a budget, returning the included and skipped steps.

The point is that "which model, and does this fit the budget, and should I
retry?" become computed answers rather than guesses. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class CostPipelineError(ValueError):
    """Cost-aware-pipeline input violates the contract."""


# Model tiers (relative cost is the routing signal).
MODEL_HAIKU = "haiku"
MODEL_SONNET = "sonnet"

DEFAULT_TEXT_THRESHOLD = 10_000
DEFAULT_ITEM_THRESHOLD = 30


def select_model(text_length, item_count, force_model=None,
                 text_threshold=DEFAULT_TEXT_THRESHOLD,
                 item_threshold=DEFAULT_ITEM_THRESHOLD) -> str:
    """Route a task to a model tier by complexity thresholds.

    An explicit ``force_model`` overrides routing. Otherwise a task at or above
    either threshold is routed to the expensive model; everything else to the
    cheap one.
    """
    if isinstance(text_length, bool) or not isinstance(text_length, int) \
            or text_length < 0:
        raise CostPipelineError("text_length must be a non-negative integer")
    if isinstance(item_count, bool) or not isinstance(item_count, int) \
            or item_count < 0:
        raise CostPipelineError("item_count must be a non-negative integer")
    if force_model is not None:
        if not isinstance(force_model, str) or not force_model.strip():
            raise CostPipelineError("force_model must be a non-empty string")
        return force_model
    if text_length >= text_threshold or item_count >= item_threshold:
        return MODEL_SONNET
    return MODEL_HAIKU


@dataclass(frozen=True, slots=True)
class CostRecord:
    """One API call's spend."""

    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float

    def __post_init__(self) -> None:
        if type(self.model) is not str or not self.model.strip():
            raise CostPipelineError("model must be a non-empty string")
        if contains_surrogate(self.model):
            raise CostPipelineError("model contains invalid Unicode")
        for label, value in (("input_tokens", self.input_tokens),
                              ("output_tokens", self.output_tokens)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise CostPipelineError(f"{label} must be a non-negative integer")
        if isinstance(self.cost_usd, bool) or not isinstance(self.cost_usd, (int, float)) \
                or self.cost_usd < 0:
            raise CostPipelineError("cost_usd must be a non-negative number")


@dataclass(frozen=True, slots=True)
class CostTracker:
    """An immutable cumulative spend tracker against a budget."""

    budget_limit: float
    records: tuple = ()

    def __post_init__(self) -> None:
        if isinstance(self.budget_limit, bool) or not isinstance(
                self.budget_limit, (int, float)) or self.budget_limit < 0:
            raise CostPipelineError("budget_limit must be a non-negative number")
        if type(self.records) is not tuple or any(
                type(r) is not CostRecord for r in self.records):
            raise CostPipelineError("records must be a tuple of CostRecord")

    def add(self, record: CostRecord) -> "CostTracker":
        """Return a new tracker with the record added (never mutates self)."""
        if type(record) is not CostRecord:
            raise CostPipelineError("record must be a CostRecord")
        return CostTracker(budget_limit=self.budget_limit,
                           records=(*self.records, record))

    @property
    def total_cost(self) -> float:
        return sum(r.cost_usd for r in self.records)

    @property
    def remaining(self) -> float:
        return self.budget_limit - self.total_cost

    @property
    def over_budget(self) -> bool:
        return self.total_cost > self.budget_limit

    @property
    def count(self) -> int:
        return len(self.records)


class ErrorKind:
    TRANSIENT = "transient"      # retryable: network, rate limit, server error
    PERMANENT = "permanent"      # not retryable
    AUTH = "auth"                # not retryable
    VALIDATION = "validation"    # not retryable

    RETRYABLE = frozenset((TRANSIENT,))


def is_retryable(error_kind: str) -> bool:
    """Whether an error kind warrants a retry (only transient errors do)."""
    if not isinstance(error_kind, str) or error_kind not in ErrorKind.RETRYABLE \
            and error_kind not in (ErrorKind.PERMANENT, ErrorKind.AUTH,
                                   ErrorKind.VALIDATION):
        raise CostPipelineError("error_kind is invalid")
    return error_kind in ErrorKind.RETRYABLE


def retry_decision(error_kind: str, attempt: int, max_retries: int = 3) -> bool:
    """Decide whether to retry: only transient errors, up to max_retries."""
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 0:
        raise CostPipelineError("attempt must be a non-negative integer")
    if isinstance(max_retries, bool) or not isinstance(max_retries, int) \
            or not 0 <= max_retries <= 10:
        raise CostPipelineError("max_retries must be an integer from 0 through 10")
    return is_retryable(error_kind) and attempt < max_retries


@dataclass(frozen=True, slots=True)
class PipelineStep:
    """One pipeline step with a cost and a priority (higher runs first)."""

    name: str
    cost: float
    priority: int = 0

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise CostPipelineError("step name is invalid")
        if contains_surrogate(self.name):
            raise CostPipelineError("step name contains invalid Unicode")
        if isinstance(self.cost, bool) or not isinstance(self.cost, (int, float)) \
                or self.cost < 0:
            raise CostPipelineError("step cost must be a non-negative number")
        if isinstance(self.priority, bool) or not isinstance(self.priority, int):
            raise CostPipelineError("priority must be an integer")


@dataclass(frozen=True, slots=True)
class PipelinePlan:
    """The budget-gated selection: included and skipped steps + total cost."""

    included: tuple
    skipped: tuple
    total_cost: float

    @property
    def fits(self) -> bool:
        return True  # included steps always fit by construction


def plan_pipeline(steps, budget) -> PipelinePlan:
    """Greedily select steps by priority (higher first) to fit a budget.

    Steps are sorted by descending priority (stable for ties), then included
    one by one while the cumulative cost stays within ``budget``. The rest are
    skipped.
    """
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or budget < 0:
        raise CostPipelineError("budget must be a non-negative number")
    if type(steps) is not tuple or not steps or any(
            type(s) is not PipelineStep for s in steps):
        raise CostPipelineError("steps must be a non-empty tuple of PipelineStep")

    ordered = sorted(steps, key=lambda s: s.priority, reverse=True)
    included = []
    skipped = []
    spent = 0.0
    for step in ordered:
        if spent + step.cost <= budget:
            included.append(step)
            spent += step.cost
        else:
            skipped.append(step)
    return PipelinePlan(tuple(included), tuple(skipped), spent)
