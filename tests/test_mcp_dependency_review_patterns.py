"""Tests for mcp_dependency_review_patterns."""

import pytest

from capri_runtime import mcp_dependency_review_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_REVIEW, m.AREA_MUTABLE, m.AREA_IMPACT,
        m.AREA_PINNING, m.AREA_SCOPE, m.AREA_CI,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_REVIEW", "AREA_MUTABLE", "AREA_IMPACT",
        "AREA_PINNING", "AREA_SCOPE", "AREA_CI",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Static review reviews MCP config without execution.') == m.AREA_REVIEW
    assert m.classify_pattern_area('Mutable references identify mutable package references like @latest.') == m.AREA_MUTABLE
    assert m.classify_pattern_area('Impact assessment establishes actual security impact separately.') == m.AREA_IMPACT
    assert m.classify_pattern_area('Version pinning pins reviewed versions and records uncertainty.') == m.AREA_PINNING
    assert m.classify_pattern_area('Config scope reviews repo-scoped MCP config for multiple tools.') == m.AREA_SCOPE
    assert m.classify_pattern_area('CI integration integrates MCP review into CI before approval.') == m.AREA_CI


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_REVIEW) == m.IDIOMS[m.AREA_REVIEW]
    assert m.select_idiom(m.AREA_MUTABLE) == m.IDIOMS[m.AREA_MUTABLE]
    assert m.select_idiom(m.AREA_IMPACT) == m.IDIOMS[m.AREA_IMPACT]
    assert m.select_idiom(m.AREA_PINNING) == m.IDIOMS[m.AREA_PINNING]
    assert m.select_idiom(m.AREA_SCOPE) == m.IDIOMS[m.AREA_SCOPE]
    assert m.select_idiom(m.AREA_CI) == m.IDIOMS[m.AREA_CI]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('every mutable reference called a vulnerability without impact assessment', ['overclaim_vulnerability'])),
        (('mutable selector replaced with current registry version and called fixed', ['pin_latest'])),
        (('discovered mcp servers executed during static review', ['execute_servers'])),
        (('uncertainty not recorded when reviewed version evidence unavailable', ['no_uncertainty_record'])),
        (('repo-scoped mcp config confused with global configuration', ['scope_confusion'])),
        (('mcp dependency review not integrated into ci pipelines', ['missing_ci'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('MCP config is reviewed statically without execution, mutable references like @latest are identified, security impact is assessed separately, versions are pinned to reviewed releases, and CI integrates the review before approval.') == []


def test_review_is_frozen_dataclass():
    review = m.review_mcp_dependency_review_code('MCP config is reviewed statically without execution, mutable references like @latest are identified, security impact is assessed separately, versions are pinned to reviewed releases, and CI integrates the review before approval.')
    assert review.area == m.classify_pattern_area('MCP config is reviewed statically without execution, mutable references like @latest are identified, security impact is assessed separately, versions are pinned to reviewed releases, and CI integrates the review before approval.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_mcp_dependency_review_code('MCP config is reviewed statically without execution, mutable references like @latest are identified, security impact is assessed separately, versions are pinned to reviewed releases, and CI integrates the review before approval.')
    out = m.format_review(review)
    assert "# MCP Dependency Review Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['every mutable reference called a vulnerability without impact assessment', 'mutable selector replaced with current registry version and called fixed', 'discovered mcp servers executed during static review', 'uncertainty not recorded when reviewed version evidence unavailable', 'repo-scoped mcp config confused with global configuration', 'mcp dependency review not integrated into ci pipelines'])
    review = m.review_mcp_dependency_review_code(code)
    assert set(review.anti_patterns) == {'no_uncertainty_record', 'scope_confusion', 'pin_latest', 'execute_servers', 'missing_ci', 'overclaim_vulnerability'}


def test_mcp_dependency_review_patterns_static_review_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_static_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_static_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_mutable_references_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_mutable_references_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_mutable_references_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_impact_assessment_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_impact_assessment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_impact_assessment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_version_pinning_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_version_pinning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_version_pinning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_config_scope_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_config_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_config_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_ci_integration_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_ci_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_ci_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_anti_overclaim_vulnerability_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_anti_overclaim_vulnerability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_anti_overclaim_vulnerability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_anti_pin_latest_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_anti_pin_latest_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_anti_pin_latest_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_anti_execute_servers_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_anti_execute_servers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_anti_execute_servers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_anti_no_uncertainty_record_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_anti_no_uncertainty_record_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_anti_no_uncertainty_record_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_anti_scope_confusion_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_anti_scope_confusion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_anti_scope_confusion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_dependency_review_patterns_anti_missing_ci_decision():
    import capri_runtime.mcp_dependency_review_patterns as m
    r1 = m.mcp_dependency_review_patterns_anti_missing_ci_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_dependency_review_patterns_anti_missing_ci_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
