"""Tests for tasteforge_video_patterns."""

import pytest

from capri_runtime import tasteforge_video_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INTERVIEW, m.AREA_VALIDATE, m.AREA_APPLY,
        m.AREA_EXPORT, m.AREA_AUDIT, m.AREA_BOUNDARY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INTERVIEW", "AREA_VALIDATE", "AREA_APPLY",
        "AREA_EXPORT", "AREA_AUDIT", "AREA_BOUNDARY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('interview the taste and distill a profile spec') == m.AREA_INTERVIEW
    assert m.classify_pattern_area('validate the pack against its schemas') == m.AREA_VALIDATE
    assert m.classify_pattern_area('apply the plan shot durations over local clips') == m.AREA_APPLY
    assert m.classify_pattern_area('export the timeline to edl and fcpxml') == m.AREA_EXPORT
    assert m.classify_pattern_area('audit provenance with recovered digests') == m.AREA_AUDIT
    assert m.classify_pattern_area('keep the provider generation fail-closed') == m.AREA_BOUNDARY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INTERVIEW) == m.IDIOMS[m.AREA_INTERVIEW]
    assert m.select_idiom(m.AREA_VALIDATE) == m.IDIOMS[m.AREA_VALIDATE]
    assert m.select_idiom(m.AREA_APPLY) == m.IDIOMS[m.AREA_APPLY]
    assert m.select_idiom(m.AREA_EXPORT) == m.IDIOMS[m.AREA_EXPORT]
    assert m.select_idiom(m.AREA_AUDIT) == m.IDIOMS[m.AREA_AUDIT]
    assert m.select_idiom(m.AREA_BOUNDARY) == m.IDIOMS[m.AREA_BOUNDARY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the live call happens without provider authorization configured', ['live_call_unauthorized'])),
        (('the tool claims the fal workflow is saved in the local endpoint', ['claim_workflow_saved'])),
        (('look axes and the content brief merged into one document', ['merged_look_content'])),
        (('a boolean used as a number in duration and evidence data', ['boolean_as_number'])),
        (('missing asset manifest accepted instead of failing closed', ['missing_manifest'])),
        (('validation weakened or evidence deleted to repair a failed receipt', ['accept_weakened_validation'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The offline engine validates the pack, plans the durations, and exports an editable timeline with audited receipts.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_tasteforge_video_code('The offline engine validates the pack, plans the durations, and exports an editable timeline with audited receipts.')
    assert review.area == m.classify_pattern_area('The offline engine validates the pack, plans the durations, and exports an editable timeline with audited receipts.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_tasteforge_video_code('The offline engine validates the pack, plans the durations, and exports an editable timeline with audited receipts.')
    out = m.format_review(review)
    assert "# TasteForge Video Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the live call happens without provider authorization configured', 'the tool claims the fal workflow is saved in the local endpoint', 'look axes and the content brief merged into one document', 'a boolean used as a number in duration and evidence data', 'missing asset manifest accepted instead of failing closed', 'validation weakened or evidence deleted to repair a failed receipt'])
    review = m.review_tasteforge_video_code(code)
    assert set(review.anti_patterns) == {'live_call_unauthorized', 'accept_weakened_validation', 'merged_look_content', 'missing_manifest', 'boolean_as_number', 'claim_workflow_saved'}


def test_tasteforge_video_patterns_interview_distill_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_interview_distill_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_interview_distill_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_pack_validation_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_pack_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_pack_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_apply_plan_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_apply_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_apply_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_export_timeline_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_export_timeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_export_timeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_provenance_audit_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_provenance_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_provenance_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_fail_closed_boundary_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_fail_closed_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_fail_closed_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_anti_live_call_unauthorized_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_anti_live_call_unauthorized_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_anti_live_call_unauthorized_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_anti_claim_workflow_saved_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_anti_claim_workflow_saved_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_anti_claim_workflow_saved_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_anti_merged_look_content_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_anti_merged_look_content_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_anti_merged_look_content_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_anti_boolean_as_number_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_anti_boolean_as_number_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_anti_boolean_as_number_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_anti_missing_manifest_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_anti_missing_manifest_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_anti_missing_manifest_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tasteforge_video_patterns_anti_accept_weakened_validation_decision():
    import capri_runtime.tasteforge_video_patterns as m
    r1 = m.tasteforge_video_patterns_anti_accept_weakened_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tasteforge_video_patterns_anti_accept_weakened_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
