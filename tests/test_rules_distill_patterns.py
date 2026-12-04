"""Tests for rules_distill_patterns."""

import pytest

from capri_runtime import rules_distill_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INVENTORY, m.AREA_CROSSREAD, m.AREA_MATCH,
        m.AREA_VERDICT, m.AREA_EXCLUDE, m.AREA_MAINT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INVENTORY", "AREA_CROSSREAD", "AREA_MATCH",
        "AREA_VERDICT", "AREA_EXCLUDE", "AREA_MAINT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Inventory phase collects the skill inventory and rules index.') == m.AREA_INVENTORY
    assert m.classify_pattern_area('Cross-read phase reads the full context with cross reading.') == m.AREA_CROSSREAD
    assert m.classify_pattern_area('Matching verdicts assigns verdict assignment in candidate matching.') == m.AREA_MATCH
    assert m.classify_pattern_area('Verdict types choose append revise or a new file verdict.') == m.AREA_VERDICT
    assert m.classify_pattern_area('Exclusion rules drop excluded candidates that are too specific.') == m.AREA_EXCLUDE
    assert m.classify_pattern_area('Maintenance cycle runs periodic maintenance for rules maintenance.') == m.AREA_MAINT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INVENTORY) == m.IDIOMS[m.AREA_INVENTORY]
    assert m.select_idiom(m.AREA_CROSSREAD) == m.IDIOMS[m.AREA_CROSSREAD]
    assert m.select_idiom(m.AREA_MATCH) == m.IDIOMS[m.AREA_MATCH]
    assert m.select_idiom(m.AREA_VERDICT) == m.IDIOMS[m.AREA_VERDICT]
    assert m.select_idiom(m.AREA_EXCLUDE) == m.IDIOMS[m.AREA_EXCLUDE]
    assert m.select_idiom(m.AREA_MAINT) == m.IDIOMS[m.AREA_MAINT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('principle found in a single skill promoted to rules', ['single_skill_principle'])),
        (('principle promoted without actionable behavior change', ['vague_principle'])),
        (('candidate promoted without a clear violation risk statement', ['no_risk_statement'])),
        (('candidate added that duplicates existing rules content', ['duplicate_rules'])),
        (('rules text pre-filtered with grep instead of full context', ['prefiltered_read'])),
        (('batch candidates merged without deduplication across batches', ['no_batch_merge'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Collect the skill inventory and rules index deterministically first; Cross-read the full skills and rules text without grep pre-filtering; Extract and match candidates in one unified pass; Assign each candidate a verdict of append revise new section new file or excluded; Exclude candidates already covered or too specific for rules; Run rules maintenance periodically and after installing new skills') == []


def test_review_is_frozen_dataclass():
    review = m.review_rules_distill_code('Collect the skill inventory and rules index deterministically first; Cross-read the full skills and rules text without grep pre-filtering; Extract and match candidates in one unified pass; Assign each candidate a verdict of append revise new section new file or excluded; Exclude candidates already covered or too specific for rules; Run rules maintenance periodically and after installing new skills')
    assert review.area == m.classify_pattern_area('Collect the skill inventory and rules index deterministically first; Cross-read the full skills and rules text without grep pre-filtering; Extract and match candidates in one unified pass; Assign each candidate a verdict of append revise new section new file or excluded; Exclude candidates already covered or too specific for rules; Run rules maintenance periodically and after installing new skills')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_rules_distill_code('Collect the skill inventory and rules index deterministically first; Cross-read the full skills and rules text without grep pre-filtering; Extract and match candidates in one unified pass; Assign each candidate a verdict of append revise new section new file or excluded; Exclude candidates already covered or too specific for rules; Run rules maintenance periodically and after installing new skills')
    out = m.format_review(review)
    assert "# Rules Distill Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['principle found in a single skill promoted to rules', 'principle promoted without actionable behavior change', 'candidate promoted without a clear violation risk statement', 'candidate added that duplicates existing rules content', 'rules text pre-filtered with grep instead of full context', 'batch candidates merged without deduplication across batches'])
    review = m.review_rules_distill_code(code)
    assert set(review.anti_patterns) == {'prefiltered_read', 'duplicate_rules', 'single_skill_principle', 'no_risk_statement', 'vague_principle', 'no_batch_merge'}


def test_rules_distill_patterns_inventory_phase_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_inventory_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_inventory_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_cross_read_phase_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_cross_read_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_cross_read_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_matching_verdicts_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_matching_verdicts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_matching_verdicts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_verdict_types_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_verdict_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_verdict_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_exclusion_rules_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_exclusion_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_exclusion_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_maintenance_cycle_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_maintenance_cycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_maintenance_cycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_anti_single_skill_principle_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_anti_single_skill_principle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_anti_single_skill_principle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_anti_vague_principle_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_anti_vague_principle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_anti_vague_principle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_anti_no_risk_statement_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_anti_no_risk_statement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_anti_no_risk_statement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_anti_duplicate_rules_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_anti_duplicate_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_anti_duplicate_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_anti_prefiltered_read_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_anti_prefiltered_read_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_anti_prefiltered_read_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rules_distill_patterns_anti_no_batch_merge_decision():
    import capri_runtime.rules_distill_patterns as m
    r1 = m.rules_distill_patterns_anti_no_batch_merge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rules_distill_patterns_anti_no_batch_merge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
