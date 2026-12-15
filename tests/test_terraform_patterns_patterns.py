"""Tests for terraform_patterns_patterns."""

import pytest

from capri_runtime import terraform_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_LAYOUT, m.AREA_STATE, m.AREA_MODULES,
        m.AREA_SECRETS, m.AREA_WORKFLOW, m.AREA_REFACTOR,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_LAYOUT", "AREA_STATE", "AREA_MODULES",
        "AREA_SECRETS", "AREA_WORKFLOW", "AREA_REFACTOR",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Project layout structures the directory, versions, and provider configuration.') == m.AREA_LAYOUT
    assert m.classify_pattern_area('Remote state keeps state remote, encrypted, and locked with a shared backend.') == m.AREA_STATE
    assert m.classify_pattern_area('Module versioning pins module versions and defines explicit module interfaces.') == m.AREA_MODULES
    assert m.classify_pattern_area('Secrets handling keeps secret values out of code and marks sensitive outputs.') == m.AREA_SECRETS
    assert m.classify_pattern_area('Safe workflow plans, reviews, and applies the saved plan with human approval.') == m.AREA_WORKFLOW
    assert m.classify_pattern_area('Refactor without destroy uses moved and import instead of destroy and recreate.') == m.AREA_REFACTOR


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_LAYOUT) == m.IDIOMS[m.AREA_LAYOUT]
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_MODULES) == m.IDIOMS[m.AREA_MODULES]
    assert m.select_idiom(m.AREA_SECRETS) == m.IDIOMS[m.AREA_SECRETS]
    assert m.select_idiom(m.AREA_WORKFLOW) == m.IDIOMS[m.AREA_WORKFLOW]
    assert m.select_idiom(m.AREA_REFACTOR) == m.IDIOMS[m.AREA_REFACTOR]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('apply run directly without a saved and reviewed plan', ['apply_no_plan'])),
        (('auto-approve used in a workflow that needs human approval', ['auto_approve'])),
        (('local state used for shared infrastructure without locking', ['local_state'])),
        (('secret value defined directly in Terraform code or tfvars', ['secret_in_code'])),
        (('count used for a list of named things causing index shifts', ['count_over_each'])),
        (('state edited manually without a backup', ['hand_edit_state'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Structure the project with pinned Terraform and provider versions; Keep state remote, encrypted, and locked with a shared backend; Pin module versions and define explicit module interfaces; Keep secret values out of code and mark sensitive outputs; Plan, review, and apply the saved plan with human approval; Refactor with moved and import instead of destroy and recreate') == []


def test_review_is_frozen_dataclass():
    review = m.review_terraform_patterns_code('Structure the project with pinned Terraform and provider versions; Keep state remote, encrypted, and locked with a shared backend; Pin module versions and define explicit module interfaces; Keep secret values out of code and mark sensitive outputs; Plan, review, and apply the saved plan with human approval; Refactor with moved and import instead of destroy and recreate')
    assert review.area == m.classify_pattern_area('Structure the project with pinned Terraform and provider versions; Keep state remote, encrypted, and locked with a shared backend; Pin module versions and define explicit module interfaces; Keep secret values out of code and mark sensitive outputs; Plan, review, and apply the saved plan with human approval; Refactor with moved and import instead of destroy and recreate')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_terraform_patterns_code('Structure the project with pinned Terraform and provider versions; Keep state remote, encrypted, and locked with a shared backend; Pin module versions and define explicit module interfaces; Keep secret values out of code and mark sensitive outputs; Plan, review, and apply the saved plan with human approval; Refactor with moved and import instead of destroy and recreate')
    out = m.format_review(review)
    assert "# Terraform Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['apply run directly without a saved and reviewed plan', 'auto-approve used in a workflow that needs human approval', 'local state used for shared infrastructure without locking', 'secret value defined directly in Terraform code or tfvars', 'count used for a list of named things causing index shifts', 'state edited manually without a backup'])
    review = m.review_terraform_patterns_code(code)
    assert set(review.anti_patterns) == {'apply_no_plan', 'secret_in_code', 'count_over_each', 'hand_edit_state', 'auto_approve', 'local_state'}


def test_terraform_patterns_patterns_project_layout_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_project_layout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_project_layout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_remote_state_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_remote_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_remote_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_module_versioning_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_module_versioning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_module_versioning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_secrets_handling_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_secrets_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_secrets_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_safe_workflow_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_safe_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_safe_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_refactor_without_destroy_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_refactor_without_destroy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_refactor_without_destroy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_anti_apply_no_plan_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_anti_apply_no_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_anti_apply_no_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_anti_auto_approve_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_anti_auto_approve_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_anti_auto_approve_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_anti_local_state_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_anti_local_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_anti_local_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_anti_secret_in_code_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_anti_secret_in_code_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_anti_secret_in_code_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_anti_count_over_each_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_anti_count_over_each_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_anti_count_over_each_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_terraform_patterns_patterns_anti_hand_edit_state_decision():
    import capri_runtime.terraform_patterns_patterns as m
    r1 = m.terraform_patterns_patterns_anti_hand_edit_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.terraform_patterns_patterns_anti_hand_edit_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
