"""Tests for research_ops_patterns."""

import pytest

from capri_runtime import research_ops_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_EVIDENCE, m.AREA_LANE, m.AREA_PATH,
        m.AREA_REPORT, m.AREA_VERIFY, m.AREA_MONITOR,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_EVIDENCE", "AREA_LANE", "AREA_PATH",
        "AREA_REPORT", "AREA_VERIFY", "AREA_MONITOR",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Evidence handling normalizes supplied evidence into already evidenced facts.') == m.AREA_EVIDENCE
    assert m.classify_pattern_area('Lane classification picks the question lane and research lane.') == m.AREA_LANE
    assert m.classify_pattern_area('Evidence path takes the lightest path with an escalation path.') == m.AREA_PATH
    assert m.classify_pattern_area('Reporting boundaries keep labeled claims within evidence boundaries.') == m.AREA_REPORT
    assert m.classify_pattern_area('Verification labels attach freshness dates and evidence labels.') == m.AREA_VERIFY
    assert m.classify_pattern_area('Monitoring decision recommends a monitor candidate for recurring monitoring.') == m.AREA_MONITOR


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_EVIDENCE) == m.IDIOMS[m.AREA_EVIDENCE]
    assert m.select_idiom(m.AREA_LANE) == m.IDIOMS[m.AREA_LANE]
    assert m.select_idiom(m.AREA_PATH) == m.IDIOMS[m.AREA_PATH]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]
    assert m.select_idiom(m.AREA_VERIFY) == m.IDIOMS[m.AREA_VERIFY]
    assert m.select_idiom(m.AREA_MONITOR) == m.IDIOMS[m.AREA_MONITOR]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('current questions answered from stale memory instead of fresh search', ['stale_memory_answer'])),
        (('inference mixed into sourced facts without labeling', ['mixed_labels'])),
        (('user provided evidence ignored during the research pass', ['ignored_context'])),
        (('heavy research lane used for a question local context can answer', ['heavy_lane_default'])),
        (('freshness sensitive claims given without dates', ['undated_claims'])),
        (('recurring research question answered as a one off without monitor', ['one_off_forever'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Normalize supplied material into facts needs-verification and open questions; Classify the ask into the right research lane before searching; Take the lightest useful evidence path and escalate only when synthesis matters; Label sourced facts user context inference and recommendation separately; Include dates on freshness-sensitive claims and label the evidence type; Recommend a monitor when the same research question will recur') == []


def test_review_is_frozen_dataclass():
    review = m.review_research_ops_code('Normalize supplied material into facts needs-verification and open questions; Classify the ask into the right research lane before searching; Take the lightest useful evidence path and escalate only when synthesis matters; Label sourced facts user context inference and recommendation separately; Include dates on freshness-sensitive claims and label the evidence type; Recommend a monitor when the same research question will recur')
    assert review.area == m.classify_pattern_area('Normalize supplied material into facts needs-verification and open questions; Classify the ask into the right research lane before searching; Take the lightest useful evidence path and escalate only when synthesis matters; Label sourced facts user context inference and recommendation separately; Include dates on freshness-sensitive claims and label the evidence type; Recommend a monitor when the same research question will recur')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_research_ops_code('Normalize supplied material into facts needs-verification and open questions; Classify the ask into the right research lane before searching; Take the lightest useful evidence path and escalate only when synthesis matters; Label sourced facts user context inference and recommendation separately; Include dates on freshness-sensitive claims and label the evidence type; Recommend a monitor when the same research question will recur')
    out = m.format_review(review)
    assert "# Research Ops Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['current questions answered from stale memory instead of fresh search', 'inference mixed into sourced facts without labeling', 'user provided evidence ignored during the research pass', 'heavy research lane used for a question local context can answer', 'freshness sensitive claims given without dates', 'recurring research question answered as a one off without monitor'])
    review = m.review_research_ops_code(code)
    assert set(review.anti_patterns) == {'mixed_labels', 'undated_claims', 'one_off_forever', 'heavy_lane_default', 'stale_memory_answer', 'ignored_context'}


def test_research_ops_patterns_evidence_handling_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_evidence_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_evidence_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_lane_classification_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_lane_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_lane_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_evidence_path_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_evidence_path_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_evidence_path_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_reporting_boundaries_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_reporting_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_reporting_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_verification_labels_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_verification_labels_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_verification_labels_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_monitoring_decision_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_monitoring_decision_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_monitoring_decision_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_anti_stale_memory_answer_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_anti_stale_memory_answer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_anti_stale_memory_answer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_anti_mixed_labels_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_anti_mixed_labels_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_anti_mixed_labels_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_anti_ignored_context_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_anti_ignored_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_anti_ignored_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_anti_heavy_lane_default_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_anti_heavy_lane_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_anti_heavy_lane_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_anti_undated_claims_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_anti_undated_claims_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_anti_undated_claims_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_research_ops_patterns_anti_one_off_forever_decision():
    import capri_runtime.research_ops_patterns as m
    r1 = m.research_ops_patterns_anti_one_off_forever_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.research_ops_patterns_anti_one_off_forever_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
