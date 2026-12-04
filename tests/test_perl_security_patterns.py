"""Tests for capri_runtime.perl_security_patterns (S628)."""

import dataclasses

import pytest

from capri_runtime.perl_security_patterns import (
    AREA_TAINT, AREA_VALIDATION, AREA_REGEX, AREA_FILES, AREA_PROCESS, AREA_SQL,
    ANTI_PATTERNS, PATTERN_AREAS, PerlSecurityReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_perl_security_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('taint mode and untaint', AREA_TAINT),
    ('input validation allowlist', AREA_VALIDATION),
    ('regex redos prevention', AREA_REGEX),
    ('file operations and path traversal', AREA_FILES),
    ('process execution system exec', AREA_PROCESS),
    ('sql dbi placeholders', AREA_SQL),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_taint():
    assert classify_pattern_area("unrelated") == AREA_TAINT


@pytest.mark.parametrize("area", [AREA_TAINT, AREA_VALIDATION, AREA_REGEX, AREA_FILES, AREA_PROCESS, AREA_SQL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_TAINT)


@pytest.mark.parametrize("anti,code", [
    ('permissive_untaint', 'taint mode bypassed without any untainting'),
    ('blocklist_validation', 'blocklist used for validation'),
    ('regex_backtracking', 'regex vulnerable to redos backtracking'),
    ('shell_interpolation', 'shell interpolation in system calls'),
    ('string_interpolated_sql', 'sql built with string interpolation'),
    ('unescaped_output', 'unescaped output into html'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'permissive_untaint': 'untaint with a specific pattern',
        'blocklist_validation': 'allowlist used for validation',
        'regex_backtracking': 'bounded pattern prevents redos',
        'shell_interpolation': 'system calls with list form',
        'string_interpolated_sql': 'sql with placeholder used',
        'unescaped_output': 'output encoded for the context',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_perl_security_code('taint mode and untaint')
    assert isinstance(review, PerlSecurityReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_TAINT


def test_review_clean_code_no_anti_patterns():
    review = review_perl_security_code('untaint with a specific pattern and sql with placeholder used')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_perl_security_code('taint mode bypassed without any untainting')
    text = format_review(review)
    assert 'Perl Security Review' in text
    assert review.area in text
    assert 'permissive_untaint' in text


def test_perl_security_patterns_taint_mode_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_taint_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_taint_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_input_validation_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_input_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_input_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_safe_regex_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_safe_regex_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_safe_regex_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_safe_file_ops_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_safe_file_ops_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_safe_file_ops_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_safe_process_exec_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_safe_process_exec_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_safe_process_exec_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_safe_sql_output_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_safe_sql_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_safe_sql_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_anti_permissive_untaint_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_anti_permissive_untaint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_anti_permissive_untaint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_anti_blocklist_validation_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_anti_blocklist_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_anti_blocklist_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_anti_regex_backtracking_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_anti_regex_backtracking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_anti_regex_backtracking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_anti_shell_interpolation_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_anti_shell_interpolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_anti_shell_interpolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_anti_string_interpolated_sql_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_anti_string_interpolated_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_anti_string_interpolated_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_security_patterns_anti_unescaped_output_decision():
    import capri_runtime.perl_security_patterns as m
    r1 = m.perl_security_patterns_anti_unescaped_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_security_patterns_anti_unescaped_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
