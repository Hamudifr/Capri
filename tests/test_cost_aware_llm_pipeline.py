"""Tests for capri_runtime.cost_aware_llm_pipeline (S329)."""
import contextlib, unittest
class _PytestShim:
    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc.__name__}")
pytest = _PytestShim()

from capri_runtime.cost_aware_llm_pipeline import (
    CostPipelineError, CostRecord, CostTracker, ErrorKind, MODEL_HAIKU,
    MODEL_SONNET, PipelineStep, is_retryable, plan_pipeline, retry_decision,
    select_model,
)


# --- model routing -----------------------------------------------------

def test_select_model_simple():
    assert select_model(100, 5) == MODEL_HAIKU


def test_select_model_text_threshold():
    assert select_model(20000, 5) == MODEL_SONNET


def test_select_model_item_threshold():
    assert select_model(100, 40) == MODEL_SONNET


def test_select_model_override():
    assert select_model(100, 5, force_model="opus") == "opus"


def test_select_model_custom_thresholds():
    assert select_model(10, 0, text_threshold=5) == MODEL_SONNET


# --- immutable cost tracker -------------------------------------------

def test_tracker_add_is_immutable():
    t = CostTracker(budget_limit=1.0)
    t2 = t.add(CostRecord(MODEL_HAIKU, 100, 50, 0.1))
    assert t.count == 0
    assert t2.count == 1


def test_tracker_totals():
    t = CostTracker(budget_limit=1.0).add(CostRecord(MODEL_HAIKU, 1, 1, 0.2))
    assert t.total_cost == 0.2
    assert t.remaining == 0.8
    assert not t.over_budget


def test_tracker_over_budget():
    t = CostTracker(budget_limit=1.0)
    t = t.add(CostRecord(MODEL_HAIKU, 1, 1, 0.6))
    t = t.add(CostRecord(MODEL_SONNET, 1, 1, 0.6))
    assert t.over_budget
    assert t.total_cost == 1.2


# --- retry classification ----------------------------------------------

def test_is_retryable():
    assert is_retryable(ErrorKind.TRANSIENT) is True
    assert is_retryable(ErrorKind.PERMANENT) is False
    assert is_retryable(ErrorKind.AUTH) is False
    assert is_retryable(ErrorKind.VALIDATION) is False


def test_retry_decision():
    assert retry_decision(ErrorKind.TRANSIENT, 0, 3) is True
    assert retry_decision(ErrorKind.TRANSIENT, 2, 3) is True
    assert retry_decision(ErrorKind.TRANSIENT, 3, 3) is False
    assert retry_decision(ErrorKind.AUTH, 0, 3) is False


def test_retry_decision_max_zero():
    assert retry_decision(ErrorKind.TRANSIENT, 0, 0) is False


# --- pipeline selection ------------------------------------------------

def test_plan_pipeline_selects_by_priority():
    steps = (
        PipelineStep("low", 0.1, priority=1),
        PipelineStep("high", 0.5, priority=5),
        PipelineStep("mid", 0.3, priority=3),
        PipelineStep("toobig", 2.0, priority=9),
    )
    plan = plan_pipeline(steps, budget=0.8)
    assert [s.name for s in plan.included] == ["high", "mid"]
    assert [s.name for s in plan.skipped] == ["toobig", "low"]
    assert plan.total_cost == 0.8


def test_plan_pipeline_all_fit():
    steps = (PipelineStep("a", 0.1, 1), PipelineStep("b", 0.2, 2))
    plan = plan_pipeline(steps, budget=1.0)
    assert len(plan.included) == 2
    assert plan.skipped == ()


def test_plan_pipeline_none_fit():
    steps = (PipelineStep("a", 5.0, 1),)
    plan = plan_pipeline(steps, budget=1.0)
    assert plan.included == ()
    assert len(plan.skipped) == 1


def test_plan_pipeline_tie_break_stable():
    steps = (PipelineStep("a", 0.1, 1), PipelineStep("b", 0.1, 1))
    plan = plan_pipeline(steps, budget=0.2)
    assert {s.name for s in plan.included} == {"a", "b"}


# --- errors ------------------------------------------------------------

def test_bad_routing():
    with pytest.raises(CostPipelineError):
        select_model(-1, 5)
    with pytest.raises(CostPipelineError):
        select_model(100, 5, force_model="")


def test_bad_tracker():
    with pytest.raises(CostPipelineError):
        CostTracker(budget_limit=-1)
    with pytest.raises(CostPipelineError):
        CostRecord("m", -1, 0, 0.1)
    with pytest.raises(CostPipelineError):
        CostRecord("m", 0, 0, -0.1)


def test_bad_retry():
    with pytest.raises(CostPipelineError):
        is_retryable("bogus")
    with pytest.raises(CostPipelineError):
        retry_decision(ErrorKind.TRANSIENT, 0, 99)


def test_bad_pipeline():
    with pytest.raises(CostPipelineError):
        plan_pipeline((), 1.0)
    with pytest.raises(CostPipelineError):
        plan_pipeline((PipelineStep("a", -1),), 1.0)
    with pytest.raises(CostPipelineError):
        plan_pipeline((PipelineStep("a", 0.1),), -1)

import unittest as _ut
class _ArenaTests(_ut.TestCase):
    pass
for _n,_f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(_ArenaTests,_n,lambda self,_f=_f:_f())
