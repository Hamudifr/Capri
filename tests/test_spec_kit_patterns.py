"""Tests for spec_kit_patterns."""

import pytest

from capri_runtime import spec_kit_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SPEC_FIRST, m.AREA_CLARIFICATION, m.AREA_CONSTITUTION,
        m.AREA_CHECKLIST, m.AREA_TASKS, m.AREA_TRACEABILITY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SPEC_FIRST", "AREA_CLARIFICATION", "AREA_CONSTITUTION",
        "AREA_CHECKLIST", "AREA_TASKS", "AREA_TRACEABILITY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Specifications are the source of truth and code is the generated output.') == m.AREA_SPEC_FIRST
    assert m.classify_pattern_area('Mark every ambiguity with a clarification marker, never guess.') == m.AREA_CLARIFICATION
    assert m.classify_pattern_area('Gate every plan against a constitutional article before implementing.') == m.AREA_CONSTITUTION
    assert m.classify_pattern_area('Run the spec completeness checklist as a unit test.') == m.AREA_CHECKLIST
    assert m.classify_pattern_area('Derive tasks from the plan and mark task parallelization.') == m.AREA_TASKS
    assert m.classify_pattern_area('Keep bidirectional traceability from requirements to tests.') == m.AREA_TRACEABILITY


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated request") == m.AREA_SPEC_FIRST


def test_select_idiom_by_area():
    for area in (
        m.AREA_SPEC_FIRST, m.AREA_CLARIFICATION, m.AREA_CONSTITUTION,
        m.AREA_CHECKLIST, m.AREA_TASKS, m.AREA_TRACEABILITY,
    ):
        assert m.select_idiom(area) == m.IDIOMS[area]
    assert m.select_idiom("unknown") == m.IDIOMS[m.AREA_SPEC_FIRST]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("implementation written before the specification is stable", ["code_first"]),
        ("unspecified detail silently guessed instead of marked for clarification", ["guessed_assumption"]),
        ("constitutional gate skipped without passing or justification", ["gate_skipped"]),
        ("spec completeness checklist skipped without self-review", ["checklist_skipped"]),
        ("task parallelization or story independence broken", ["task_serialized"]),
        ("decision or test that does not trace back to a requirement", ["traceability_broken"]),
    ],
)
def test_detect_anti_pattern_fires(text, expected):
    assert m.detect_anti_pattern(text) == expected


def test_detect_anti_pattern_guard_suppresses():
    assert m.detect_anti_pattern("specification stable before implementation begins") == []
    assert m.detect_anti_pattern("unspecified detail marked for clarification explicitly") == []


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern("the specification is stable and every decision traces back to a requirement") == []


def test_sdd_ladder_stages():
    assert m.SDD_STAGES == ("specify", "plan", "tasks", "implement")


def test_sdd_ladder_specify_is_ready():
    assert m.sdd_ladder("specify") == "ready"


def test_sdd_ladder_plan_blocked_without_spec():
    assert m.sdd_ladder("plan") == "blocked"
    assert m.sdd_ladder("plan", prerequisites_met=["specify"]) == "ready"


def test_sdd_ladder_tasks_requires_plan():
    assert m.sdd_ladder("tasks", prerequisites_met=["specify"]) == "blocked"
    assert m.sdd_ladder("tasks", prerequisites_met=["plan"]) == "ready"


def test_sdd_ladder_implement_requires_tasks():
    assert m.sdd_ladder("implement", prerequisites_met=["plan"]) == "blocked"
    assert m.sdd_ladder("implement", prerequisites_met=["tasks"]) == "ready"


def test_sdd_ladder_unknown_stage():
    assert m.sdd_ladder("deploy") == "unknown_stage"


def test_mark_clarification_finds_markers():
    text = "The system MUST authenticate users via [NEEDS CLARIFICATION: auth method - email/password, SSO?] and retain data for [NEEDS CLARIFICATION: retention period]."
    markers = m.mark_clarification(text)
    assert len(markers) == 2
    assert "[NEEDS CLARIFICATION: auth method - email/password, SSO?]" in markers


def test_mark_clarification_none():
    assert m.mark_clarification("every requirement is fully specified and testable") == []


def test_constitution_articles_shape():
    assert len(m.CONSTITUTION_ARTICLES) == 6
    for article in ("library_first", "cli_mandate", "test_first",
                    "simplicity", "anti_abstraction", "integration_first"):
        assert article in m.CONSTITUTION_ARTICLES


def test_constitution_gate_passes():
    result = m.constitution_gate("simplicity", checks=[True, True])
    assert result["passed"] is True
    assert result["justification_required"] is False
    assert result["failed"] == []


def test_constitution_gate_fails_requires_justification():
    result = m.constitution_gate("simplicity", checks=[True, False])
    assert result["passed"] is False
    assert result["justification_required"] is True
    assert result["failed"] == [1]


def test_constitution_gate_unknown_article():
    result = m.constitution_gate("not_an_article")
    assert result["passed"] is False
    assert result["justification_required"] is True


def test_constitution_gate_no_checks_fails():
    # No checks provided means nothing passed the gate.
    result = m.constitution_gate("test_first")
    assert result["passed"] is False
    assert result["justification_required"] is True


def test_checklist_review_pending_items():
    items = ["[x] No needs clarification markers remain", "[ ] Requirements are testable", "[X] Success criteria measurable"]
    pending = m.checklist_review(items)
    assert pending == ["[ ] Requirements are testable"]


def test_checklist_review_all_checked():
    items = ["[x] item one", "[X] item two"]
    assert m.checklist_review(items) == []


def test_checklist_review_empty():
    assert m.checklist_review([]) == []
    assert m.checklist_review() == []


def test_task_parallelizable_true():
    assert m.task_parallelizable("Create model in src/models/user.py") is True


def test_task_parallelizable_blocked_by_dependency():
    assert m.task_parallelizable("Implement service", depends_on=["T012"]) is False


def test_task_parallelizable_blocked_by_same_file():
    assert m.task_parallelizable("Edit user.py", same_file=["user.py"]) is False


def test_task_parallelizable_blocked_by_both():
    assert m.task_parallelizable("Edit user.py", depends_on=["T001"], same_file=["user.py"]) is False


def test_story_order_mvp_first():
    stories = [
        {"id": "US3", "priority": "P3"},
        {"id": "US1", "priority": "P1"},
        {"id": "US2", "priority": "P2"},
    ]
    assert m.story_order(stories) == ["US1", "US2", "US3"]


def test_story_order_empty():
    assert m.story_order([]) == []
    assert m.story_order() == []


def test_story_order_unknown_priority_last():
    stories = [
        {"id": "USX", "priority": "???"},
        {"id": "US1", "priority": "P1"},
    ]
    assert m.story_order(stories) == ["US1", "USX"]


def test_review_spec_kit_code():
    text = "Mark every ambiguity with a clarification marker, never guess."
    review = m.review_spec_kit_code(text)
    assert review.area == m.AREA_CLARIFICATION
    assert review.idiom == m.IDIOMS[m.AREA_CLARIFICATION]
    assert review.anti_patterns == ()


def test_review_spec_kit_code_detects_anti():
    text = "implementation written before the specification is stable"
    review = m.review_spec_kit_code(text)
    assert "code_first" in review.anti_patterns


def test_format_review():
    review = m.SpecKitReview(
        area=m.AREA_CONSTITUTION,
        anti_patterns=("gate_skipped",),
        idiom=m.IDIOMS[m.AREA_CONSTITUTION],
    )
    out = m.format_review(review)
    assert "Spec Kit Review" in out
    assert "area: constitution" in out
    assert "gate_skipped" in out
    assert "idiom:" in out


def test_format_review_no_anti():
    review = m.SpecKitReview(area=m.AREA_TASKS, anti_patterns=(), idiom=m.IDIOMS[m.AREA_TASKS])
    out = m.format_review(review)
    assert "anti-patterns: none" in out


def test_spec_kit_patterns_spec_first_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_spec_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_spec_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_clarification_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_clarification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_clarification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_constitution_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_constitution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_constitution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_checklist_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_tasks_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_tasks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_tasks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_traceability_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_traceability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_traceability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_anti_code_first_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_anti_code_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_anti_code_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_anti_guessed_assumption_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_anti_guessed_assumption_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_anti_guessed_assumption_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_anti_gate_skipped_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_anti_gate_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_anti_gate_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_anti_checklist_skipped_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_anti_checklist_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_anti_checklist_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_anti_task_serialized_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_anti_task_serialized_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_anti_task_serialized_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_kit_patterns_anti_traceability_broken_decision():
    import capri_runtime.spec_kit_patterns as m
    r1 = m.spec_kit_patterns_anti_traceability_broken_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_kit_patterns_anti_traceability_broken_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
