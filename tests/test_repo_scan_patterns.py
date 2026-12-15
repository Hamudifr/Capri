"""Tests for repo_scan_patterns."""

import pytest

from capri_runtime import repo_scan_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCAN, m.AREA_CLASSIFY, m.AREA_LIBS,
        m.AREA_SCORE, m.AREA_REPORT, m.AREA_DEPTH,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCAN", "AREA_CLASSIFY", "AREA_LIBS",
        "AREA_SCORE", "AREA_REPORT", "AREA_DEPTH",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Cross-stack scan runs a one pass scan across ecosystems.') == m.AREA_SCAN
    assert m.classify_pattern_area('File classification tags project code with file tagging.') == m.AREA_CLASSIFY
    assert m.classify_pattern_area('Library detection finds embedded libraries and vendored libraries.') == m.AREA_LIBS
    assert m.classify_pattern_area('Module scoring assigns module verdicts with four level verdicts.') == m.AREA_SCORE
    assert m.classify_pattern_area('Report generation builds HTML reports with drill down reports.') == m.AREA_REPORT
    assert m.classify_pattern_area('Depth selection picks scan depth from fast, standard, and deep levels.') == m.AREA_DEPTH


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCAN) == m.IDIOMS[m.AREA_SCAN]
    assert m.select_idiom(m.AREA_CLASSIFY) == m.IDIOMS[m.AREA_CLASSIFY]
    assert m.select_idiom(m.AREA_LIBS) == m.IDIOMS[m.AREA_LIBS]
    assert m.select_idiom(m.AREA_SCORE) == m.IDIOMS[m.AREA_SCORE]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]
    assert m.select_idiom(m.AREA_DEPTH) == m.IDIOMS[m.AREA_DEPTH]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('repo scanned within a single ecosystem instead of cross stack', ['single_ecosystem'])),
        (('files left without project third-party or artifact classification', ['unclassified_files'])),
        (('embedded third-party libraries missed during detection', ['missed_libraries'])),
        (('modules scored without a four level verdict', ['no_verdicts'])),
        (('audit delivered as summary only without the html report', ['summary_only'])),
        (('full depth scan used as the default for every audit', ['full_depth_default'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Scan all ecosystems in one pass before judging the repo; Tag every file as project code third-party or build artifact; Detect embedded libraries from headers licenses and version markers; Score each module with a four-level verdict from ownership and duplication; Produce a concise summary plus the interactive HTML report; Start with standard depth and escalate to deep on flagged modules') == []


def test_review_is_frozen_dataclass():
    review = m.review_repo_scan_code('Scan all ecosystems in one pass before judging the repo; Tag every file as project code third-party or build artifact; Detect embedded libraries from headers licenses and version markers; Score each module with a four-level verdict from ownership and duplication; Produce a concise summary plus the interactive HTML report; Start with standard depth and escalate to deep on flagged modules')
    assert review.area == m.classify_pattern_area('Scan all ecosystems in one pass before judging the repo; Tag every file as project code third-party or build artifact; Detect embedded libraries from headers licenses and version markers; Score each module with a four-level verdict from ownership and duplication; Produce a concise summary plus the interactive HTML report; Start with standard depth and escalate to deep on flagged modules')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_repo_scan_code('Scan all ecosystems in one pass before judging the repo; Tag every file as project code third-party or build artifact; Detect embedded libraries from headers licenses and version markers; Score each module with a four-level verdict from ownership and duplication; Produce a concise summary plus the interactive HTML report; Start with standard depth and escalate to deep on flagged modules')
    out = m.format_review(review)
    assert "# Repo Scan Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['repo scanned within a single ecosystem instead of cross stack', 'files left without project third-party or artifact classification', 'embedded third-party libraries missed during detection', 'modules scored without a four level verdict', 'audit delivered as summary only without the html report', 'full depth scan used as the default for every audit'])
    review = m.review_repo_scan_code(code)
    assert set(review.anti_patterns) == {'full_depth_default', 'single_ecosystem', 'unclassified_files', 'missed_libraries', 'summary_only', 'no_verdicts'}


def test_repo_scan_patterns_cross_stack_scan_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_cross_stack_scan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_cross_stack_scan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_file_classification_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_file_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_file_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_library_detection_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_library_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_library_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_module_scoring_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_module_scoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_module_scoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_report_generation_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_report_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_report_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_depth_selection_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_depth_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_depth_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_anti_single_ecosystem_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_anti_single_ecosystem_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_anti_single_ecosystem_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_anti_unclassified_files_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_anti_unclassified_files_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_anti_unclassified_files_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_anti_missed_libraries_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_anti_missed_libraries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_anti_missed_libraries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_anti_no_verdicts_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_anti_no_verdicts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_anti_no_verdicts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_anti_summary_only_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_anti_summary_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_anti_summary_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repo_scan_patterns_anti_full_depth_default_decision():
    import capri_runtime.repo_scan_patterns as m
    r1 = m.repo_scan_patterns_anti_full_depth_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repo_scan_patterns_anti_full_depth_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
