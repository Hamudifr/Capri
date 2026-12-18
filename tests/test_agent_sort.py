"""Tests for capri_runtime.agent_sort (S333)."""
import pytest

from capri_runtime.agent_sort import (
    AgentSortError, Component, DAILY, LIBRARY,
    build_evidence_table, classify_component, verify_plan,
)


def comp(path, type_="skill", evidence="", matched=False, general=False):
    return Component(path, type_, evidence, matched, general)


# --- component construction -------------------------------------------

def test_component_fields():
    c = comp("skills/x", "skill", "10 .tsx files", True)
    assert c.path == "skills/x"
    assert c.evidence == "10 .tsx files"
    assert c.matched is True


def test_component_empty_path():
    with pytest.raises(AgentSortError):
        Component("", "skill")


def test_component_empty_type():
    with pytest.raises(AgentSortError):
        Component("p", "")


def test_component_bad_evidence():
    with pytest.raises(AgentSortError):
        Component("p", "skill", evidence=5)


def test_component_bad_matched():
    with pytest.raises(AgentSortError):
        Component("p", "skill", matched="yes")


def test_component_bad_general():
    with pytest.raises(AgentSortError):
        Component("p", "skill", general=1)


# --- classification ---------------------------------------------------

def test_matched_with_citation_is_daily():
    c = comp("skills/ts", evidence="84 .tsx files", matched=True)
    assert classify_component(c) == DAILY


def test_off_stack_is_library():
    c = comp("skills/django", evidence="no .py files", matched=False)
    assert classify_component(c) == LIBRARY


def test_general_is_daily():
    assert classify_component(comp("rules/core", general=True)) == DAILY


def test_matched_without_citation_is_library():
    # DAILY requires a concrete citation, not just a matched flag
    c = comp("skills/x", evidence="", matched=True)
    assert classify_component(c) == LIBRARY


def test_no_evidence_is_library():
    assert classify_component(comp("skills/x")) == LIBRARY


def test_classify_bad_type():
    with pytest.raises(AgentSortError):
        classify_component("not-a-component")


# --- evidence table --------------------------------------------------

def test_build_evidence_table_split():
    plan = build_evidence_table([
        comp("skills/ts", evidence=".tsx", matched=True),
        comp("skills/django", evidence="no .py", matched=False),
        comp("rules/core", general=True),
    ])
    assert plan.daily_count == 2
    assert plan.library_count == 1
    assert [c.path for c in plan.library] == ["skills/django"]


def test_build_evidence_table_preserves_order():
    plan = build_evidence_table([
        comp("a", evidence="x", matched=True),
        comp("b", general=True),
    ])
    assert [c.path for c in plan.daily] == ["a", "b"]


def test_build_evidence_table_counts():
    plan = build_evidence_table([
        comp("a", evidence="x", matched=True),
        comp("b"),
        comp("c"),
    ])
    assert plan.total == 3
    assert plan.daily_count == 1
    assert plan.library_count == 2


def test_empty_table():
    plan = build_evidence_table(())
    assert plan.total == 0
    assert plan.daily == ()
    assert plan.library == ()


def test_build_evidence_table_bad_type():
    with pytest.raises(AgentSortError):
        build_evidence_table("not-components")


def test_build_evidence_table_bad_element():
    with pytest.raises(AgentSortError):
        build_evidence_table([comp("a"), "x"])


# --- verification -----------------------------------------------------

def test_verify_plan_ok():
    plan = build_evidence_table([comp("a", evidence="x", matched=True)])
    rep = verify_plan(plan, 1, 0)
    assert rep["ok"] is True
    assert rep["daily_ok"] is True and rep["library_ok"] is True


def test_verify_plan_daily_mismatch():
    plan = build_evidence_table([comp("a", evidence="x", matched=True)])
    rep = verify_plan(plan, 2, 0)
    assert rep["ok"] is False
    assert rep["daily_ok"] is False


def test_verify_plan_library_mismatch():
    plan = build_evidence_table([comp("a")])
    rep = verify_plan(plan, 0, 2)
    assert rep["ok"] is False
    assert rep["library_ok"] is False


def test_verify_plan_bad_count_type():
    plan = build_evidence_table([comp("a")])
    with pytest.raises(AgentSortError):
        verify_plan(plan, "1", 0)


def test_verify_plan_bad_plan_type():
    with pytest.raises(AgentSortError):
        verify_plan("not-a-plan", 0, 0)
