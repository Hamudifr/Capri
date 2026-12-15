"""Tests for capri_runtime.master_agreement_generator_patterns (S622)."""

import dataclasses

import pytest

from capri_runtime.master_agreement_generator_patterns import (
    AREA_TEMPLATE, AREA_SPEC, AREA_BUILD, AREA_ROLE, AREA_SCHEDULE, AREA_EXECUTION,
    ANTI_PATTERNS, PATTERN_AREAS, MasterAgreementGeneratorReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_master_agreement_generator_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('template placeholders and skeleton', AREA_TEMPLATE),
    ('validate schedule cells against the input', AREA_SPEC),
    ('build the draft with pandoc docx', AREA_BUILD),
    ('role clauses, fee and buyer supplier terms', AREA_ROLE),
    ('notice and authority approval terms', AREA_SCHEDULE),
    ('execution review and esign', AREA_EXECUTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_template():
    assert classify_pattern_area("unrelated") == AREA_TEMPLATE


@pytest.mark.parametrize("area", [AREA_TEMPLATE, AREA_SPEC, AREA_BUILD, AREA_ROLE, AREA_SCHEDULE, AREA_EXECUTION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_TEMPLATE)


@pytest.mark.parametrize("anti,code", [
    ('non_draft_label', 'output not labeled as draft'),
    ('invalid_spec_accepted', 'invalid spec accepted for schedule'),
    ('schedule_authority_ignored', 'schedule a outside the authority without notice'),
    ('execution_copy_mode', 'execution copy mode generated'),
    ('direct_file_write', 'write files directly, bypass the ledger helper'),
    ('missing_review', 'approval skipped before send, review missing'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'non_draft_label': 'output labeled as draft present',
        'invalid_spec_accepted': 'invalid spec rejected before use',
        'schedule_authority_ignored': 'notice within authority and authority confirmed',
        'execution_copy_mode': 'no execution copy, execution is separate',
        'direct_file_write': 'writes through the ledger helper used',
        'missing_review': 'review obtained with separate review done',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_master_agreement_generator_code('template placeholders and skeleton')
    assert isinstance(review, MasterAgreementGeneratorReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TEMPLATE


def test_review_clean_code_no_anti_patterns():
    review = review_master_agreement_generator_code('output labeled as draft with spec rejected and review obtained')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_master_agreement_generator_code('output not labeled as draft')
    text = format_review(review)
    assert 'Master Agreement Generator Review' in text
    assert review.area in text
    assert 'non_draft_label' in text


def test_master_agreement_generator_patterns_template_spec_setup_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_template_spec_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_template_spec_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_spec_validation_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_spec_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_spec_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_draft_build_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_draft_build_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_draft_build_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_role_clause_selection_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_role_clause_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_role_clause_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_schedule_a_workflow_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_schedule_a_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_schedule_a_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_execution_review_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_execution_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_execution_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_anti_non_draft_label_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_anti_non_draft_label_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_anti_non_draft_label_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_anti_invalid_spec_accepted_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_anti_invalid_spec_accepted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_anti_invalid_spec_accepted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_anti_schedule_authority_ignored_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_anti_schedule_authority_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_anti_schedule_authority_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_anti_execution_copy_mode_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_anti_execution_copy_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_anti_execution_copy_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_anti_direct_file_write_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_anti_direct_file_write_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_anti_direct_file_write_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_master_agreement_generator_patterns_anti_missing_review_decision():
    import capri_runtime.master_agreement_generator_patterns as m
    r1 = m.master_agreement_generator_patterns_anti_missing_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.master_agreement_generator_patterns_anti_missing_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
