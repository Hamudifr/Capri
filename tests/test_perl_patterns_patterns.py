"""Tests for perl_patterns_patterns."""

import pytest

from capri_runtime import perl_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_OPEN, m.AREA_OO, m.AREA_ERRORS,
        m.AREA_COLLECTIONS, m.AREA_MODULES, m.AREA_SYNTAX,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_OPEN", "AREA_OO", "AREA_ERRORS",
        "AREA_COLLECTIONS", "AREA_MODULES", "AREA_SYNTAX",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('File handling uses three-arg open with lexical filehandles.') == m.AREA_OPEN
    assert m.classify_pattern_area('Object orientation uses blessed references with method call syntax.') == m.AREA_OO
    assert m.classify_pattern_area('Error handling checks errors with die, warn, and eval.') == m.AREA_ERRORS
    assert m.classify_pattern_area('Collections use map, grep, and sort for collections.') == m.AREA_COLLECTIONS
    assert m.classify_pattern_area('Modules design modules with proper package and export structure.') == m.AREA_MODULES
    assert m.classify_pattern_area('Modern syntax uses modern syntax like say, signatures, and isa.') == m.AREA_SYNTAX


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_OPEN) == m.IDIOMS[m.AREA_OPEN]
    assert m.select_idiom(m.AREA_OO) == m.IDIOMS[m.AREA_OO]
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]
    assert m.select_idiom(m.AREA_COLLECTIONS) == m.IDIOMS[m.AREA_COLLECTIONS]
    assert m.select_idiom(m.AREA_MODULES) == m.IDIOMS[m.AREA_MODULES]
    assert m.select_idiom(m.AREA_SYNTAX) == m.IDIOMS[m.AREA_SYNTAX]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('two-arg open used with insecure file operations', ['two_arg_open'])),
        (('indirect object syntax used with ambiguous parsing', ['indirect_syntax'])),
        (('excessive reliance on underscore default variable', ['excessive_underscore'])),
        (('errors not checked with die warn or eval', ['no_error_check'])),
        (('modules designed with poor package or export structure', ['bad_module_design'])),
        (('legacy syntax used instead of modern perl 5.36 features', ['legacy_syntax'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Perl uses three-arg open with lexical filehandles, method call syntax for objects, die/warn/eval for errors, map/grep/sort for collections, proper module packages, and modern syntax with say and signatures.') == []


def test_review_is_frozen_dataclass():
    review = m.review_perl_patterns_code('Perl uses three-arg open with lexical filehandles, method call syntax for objects, die/warn/eval for errors, map/grep/sort for collections, proper module packages, and modern syntax with say and signatures.')
    assert review.area == m.classify_pattern_area('Perl uses three-arg open with lexical filehandles, method call syntax for objects, die/warn/eval for errors, map/grep/sort for collections, proper module packages, and modern syntax with say and signatures.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_perl_patterns_code('Perl uses three-arg open with lexical filehandles, method call syntax for objects, die/warn/eval for errors, map/grep/sort for collections, proper module packages, and modern syntax with say and signatures.')
    out = m.format_review(review)
    assert "# Perl Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['two-arg open used with insecure file operations', 'indirect object syntax used with ambiguous parsing', 'excessive reliance on underscore default variable', 'errors not checked with die warn or eval', 'modules designed with poor package or export structure', 'legacy syntax used instead of modern perl 5.36 features'])
    review = m.review_perl_patterns_code(code)
    assert set(review.anti_patterns) == {'bad_module_design', 'excessive_underscore', 'no_error_check', 'legacy_syntax', 'two_arg_open', 'indirect_syntax'}


def test_perl_patterns_patterns_file_handling_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_file_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_file_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_object_orientation_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_object_orientation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_object_orientation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_error_handling_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_collections_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_collections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_collections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_modules_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_modules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_modules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_modern_syntax_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_modern_syntax_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_modern_syntax_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_anti_two_arg_open_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_anti_two_arg_open_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_anti_two_arg_open_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_anti_indirect_syntax_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_anti_indirect_syntax_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_anti_indirect_syntax_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_anti_excessive_underscore_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_anti_excessive_underscore_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_anti_excessive_underscore_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_anti_no_error_check_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_anti_no_error_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_anti_no_error_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_anti_bad_module_design_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_anti_bad_module_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_anti_bad_module_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perl_patterns_patterns_anti_legacy_syntax_decision():
    import capri_runtime.perl_patterns_patterns as m
    r1 = m.perl_patterns_patterns_anti_legacy_syntax_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perl_patterns_patterns_anti_legacy_syntax_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
