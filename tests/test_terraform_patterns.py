import dataclasses

import pytest

from capri_runtime.terraform_patterns import (
    AREA_LAYOUT, AREA_STATE, AREA_VARIABLES, AREA_SECRETS,
    AREA_RESOURCES, AREA_MODULES, AREA_WORKFLOW,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    TerraformReview, review_terraform_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 7
        assert set(PATTERN_AREAS) == {
            AREA_LAYOUT, AREA_STATE, AREA_VARIABLES, AREA_SECRETS,
            AREA_RESOURCES, AREA_MODULES, AREA_WORKFLOW,
        }

    def test_layout(self):
        assert classify_pattern_area("project layout environment thin root repo layout module layout") == AREA_LAYOUT

    def test_state(self):
        assert classify_pattern_area("remote state state backend state locking state migration lockfile") == AREA_STATE

    def test_variables(self):
        assert classify_pattern_area("variable output validation typed input sensitive output") == AREA_VARIABLES

    def test_secrets(self):
        assert classify_pattern_area("secret credential tf_var secret manager ephemeral") == AREA_SECRETS

    def test_resources(self):
        assert classify_pattern_area("resource for_each count lifecycle prevent_destroy secure default tagging") == AREA_RESOURCES

    def test_modules(self):
        assert classify_pattern_area("module module version registry module composition single-purpose") == AREA_MODULES

    def test_workflow(self):
        assert classify_pattern_area("safe workflow plan apply ci plan review plan -out apply tfplan") == AREA_WORKFLOW

    def test_default_layout(self):
        assert classify_pattern_area("some unrelated topic") == AREA_LAYOUT


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_layout_idiom(self):
        assert "thin roots" in select_idiom(AREA_LAYOUT)

    def test_resources_idiom(self):
        assert "for_each" in select_idiom(AREA_RESOURCES)

    def test_state_idiom(self):
        assert "encrypted" in select_idiom(AREA_STATE)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_LAYOUT]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "apply_no_saved_plan", "auto_approve", "local_state",
            "one_huge_state", "secrets_in_code", "unpinned_providers",
            "count_over_list", "routine_target", "edit_state_by_hand",
            "locking_disabled",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "terraform {\n"
            "    required_version = \">= 1.10.0, < 2.0.0\"\n"
            "    required_providers {\n"
            "      aws = {\n"
            "        source  = \"hashicorp/aws\"\n"
            "        version = \"~> 5.40\"\n"
            "      }\n"
            "    }\n"
            "  }\n"
            "resource \"aws_s3_bucket\" \"data\" {\n"
            "    bucket = \"example-org-data-${var.environment}\"\n"
            "    lifecycle {\n"
            "      prevent_destroy = true\n"
            "    }\n"
            "  }\n"
        )
        assert detect_anti_pattern(code) == []

    def test_apply_no_saved_plan(self):
        code = "terraform apply\n"
        assert "apply_no_saved_plan" in detect_anti_pattern(code)

    def test_apply_saved_plan_not_flagged(self):
        code = "terraform apply tfplan\n"
        assert "apply_no_saved_plan" not in detect_anti_pattern(code)

    def test_auto_approve(self):
        code = "terraform apply -auto-approve\n"
        assert "auto_approve" in detect_anti_pattern(code)

    def test_local_state(self):
        code = "backend \"local\"\n"
        assert "local_state" in detect_anti_pattern(code)

    def test_remote_state_not_flagged(self):
        code = "backend \"s3\" {\n  encrypt = true\n}\n"
        assert "local_state" not in detect_anti_pattern(code)

    def test_one_huge_state(self):
        code = "# one huge state for everything\n"
        assert "one_huge_state" in detect_anti_pattern(code)

    def test_secrets_in_code(self):
        code = "PASSWORD = \"supersecretvalue\"\n"
        assert "secrets_in_code" in detect_anti_pattern(code)

    def test_unpinned_providers(self):
        code = "required_providers {\n  aws = { source = \"hashicorp/aws\" }\n}\n"
        assert "unpinned_providers" in detect_anti_pattern(code)

    def test_pinned_providers_not_flagged(self):
        code = "required_providers {\n  aws = { source = \"hashicorp/aws\" version = \"~> 5.40\" }\n}\n"
        assert "unpinned_providers" not in detect_anti_pattern(code)

    def test_count_over_list(self):
        code = "resource \"aws_iam_user\" \"bad\" {\n  count = length(var.users)\n}\n"
        assert "count_over_list" in detect_anti_pattern(code)

    def test_routine_target(self):
        code = "terraform plan -target=aws_instance.web\n"
        assert "routine_target" in detect_anti_pattern(code)

    def test_edit_state_by_hand(self):
        code = "terraform state rm aws_instance.web\n"
        assert "edit_state_by_hand" in detect_anti_pattern(code)

    def test_locking_disabled(self):
        code = "terraform plan -lock=false\n"
        assert "locking_disabled" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "backend \"local\"\n"
            "PASSWORD = \"supersecretvalue\"\n"
            "terraform apply\n"
        )
        review = review_terraform_code(code)
        assert review.area == AREA_STATE
        assert "local_state" in review.anti_patterns
        assert "apply_no_saved_plan" in review.anti_patterns
        assert "secrets_in_code" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "terraform plan -out=tfplan\nterraform show tfplan\nterraform apply tfplan\n"
        review = review_terraform_code(code)
        assert review.area == AREA_WORKFLOW
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_terraform_code("terraform {\n}\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_terraform_code("variable output validation typed input")
        assert review.area == AREA_VARIABLES
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = TerraformReview(
            area=AREA_MODULES,
            anti_patterns=("unpinned_providers",),
            idiom="Make modules small and single-purpose, pin versions",
        )
        text = format_review(review)
        assert "Terraform Pattern Review" in text
        assert "modules" in text
        assert "unpinned_providers" in text
        assert "Make modules small" in text

    def test_format_review_no_anti_patterns(self):
        review = TerraformReview(area=AREA_SECRETS, anti_patterns=(), idiom="keep secrets out of code")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_terraform_project_layout_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_project_layout_decision(True)["thin"] is True
    assert m.terraform_project_layout_decision(False)["thin"] is False


def test_terraform_remote_state_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_remote_state_decision(True)["remote_locked"] is True
    assert m.terraform_remote_state_decision(False)["remote_locked"] is False


def test_terraform_variables_outputs_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_variables_outputs_decision(True)["typed"] is True
    assert m.terraform_variables_outputs_decision(False)["typed"] is False


def test_terraform_secrets_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_secrets_decision(True)["clean"] is True
    assert m.terraform_secrets_decision(False)["clean"] is False


def test_terraform_resources_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_resources_decision(True)["for_each"] is True
    assert m.terraform_resources_decision(False)["for_each"] is False


def test_terraform_modules_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_modules_decision(True)["small_pinned"] is True
    assert m.terraform_modules_decision(False)["small_pinned"] is False


def test_terraform_safe_workflow_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_safe_workflow_decision(True)["planned"] is True
    assert m.terraform_safe_workflow_decision(False)["planned"] is False


def test_terraform_apply_plan_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_apply_plan_decision(True)["clean"] is True
    assert m.terraform_apply_plan_decision(False)["clean"] is False


def test_terraform_auto_approve_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_auto_approve_decision(True)["explicit"] is True
    assert m.terraform_auto_approve_decision(False)["explicit"] is False


def test_terraform_unpinned_providers_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_unpinned_providers_decision(True)["pinned"] is True
    assert m.terraform_unpinned_providers_decision(False)["pinned"] is False


def test_terraform_locking_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_locking_decision(True)["lock_enabled"] is True
    assert m.terraform_locking_decision(False)["lock_enabled"] is False


def test_terraform_one_huge_state_decision():
    import capri_runtime.terraform_patterns as m
    assert m.terraform_one_huge_state_decision(True)["split"] is True
    assert m.terraform_one_huge_state_decision(False)["split"] is False
