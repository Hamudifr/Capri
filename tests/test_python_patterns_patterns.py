"""Tests for python_patterns_patterns."""

import pytest

from capri_runtime import python_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_READABILITY, m.AREA_TYPING, m.AREA_ERRORS,
        m.AREA_CONTEXT, m.AREA_COMPREHENSIONS, m.AREA_MEMORY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_READABILITY", "AREA_TYPING", "AREA_ERRORS",
        "AREA_CONTEXT", "AREA_COMPREHENSIONS", "AREA_MEMORY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Readability favors explicit code with EAFP over clever LBYL patterns.') == m.AREA_READABILITY
    assert m.classify_pattern_area('Type hints annotate signatures with annotations and type aliases.') == m.AREA_TYPING
    assert m.classify_pattern_area('Error handling catches specific exceptions with exception chaining.') == m.AREA_ERRORS
    assert m.classify_pattern_area('Context managers manage resources with with statements and custom managers.') == m.AREA_CONTEXT
    assert m.classify_pattern_area('Comprehensions transform data with generator expressions and lazy evaluation.') == m.AREA_COMPREHENSIONS
    assert m.classify_pattern_area('Memory and performance use slots and join instead of string concatenation.') == m.AREA_MEMORY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_READABILITY) == m.IDIOMS[m.AREA_READABILITY]
    assert m.select_idiom(m.AREA_TYPING) == m.IDIOMS[m.AREA_TYPING]
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]
    assert m.select_idiom(m.AREA_CONTEXT) == m.IDIOMS[m.AREA_CONTEXT]
    assert m.select_idiom(m.AREA_COMPREHENSIONS) == m.IDIOMS[m.AREA_COMPREHENSIONS]
    assert m.select_idiom(m.AREA_MEMORY) == m.IDIOMS[m.AREA_MEMORY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('mutable default arguments used in function signatures', ['mutable_default'])),
        (('type comparison with type equality instead of isinstance', ['type_equality'])),
        (('value compared to none with equality operator', ['none_equality'])),
        (('star imports from modules instead of explicit imports', ['star_imports'])),
        (('bare except clauses swallowing errors silently', ['bare_except'])),
        (('string concatenation built in loops instead of join', ['string_concat_loop'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Prefer readable explicit code and EAFP over LBYL cleverness; Annotate signatures with modern type hints and use protocols for duck typing; Catch specific exceptions chain them with raise from and build a custom hierarchy; Manage resources with with statements and context managers; Use comprehensions for simple transforms and generators for lazy large data; Use slots for memory and join instead of loop concatenation') == []


def test_review_is_frozen_dataclass():
    review = m.review_python_patterns_code('Prefer readable explicit code and EAFP over LBYL cleverness; Annotate signatures with modern type hints and use protocols for duck typing; Catch specific exceptions chain them with raise from and build a custom hierarchy; Manage resources with with statements and context managers; Use comprehensions for simple transforms and generators for lazy large data; Use slots for memory and join instead of loop concatenation')
    assert review.area == m.classify_pattern_area('Prefer readable explicit code and EAFP over LBYL cleverness; Annotate signatures with modern type hints and use protocols for duck typing; Catch specific exceptions chain them with raise from and build a custom hierarchy; Manage resources with with statements and context managers; Use comprehensions for simple transforms and generators for lazy large data; Use slots for memory and join instead of loop concatenation')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_python_patterns_code('Prefer readable explicit code and EAFP over LBYL cleverness; Annotate signatures with modern type hints and use protocols for duck typing; Catch specific exceptions chain them with raise from and build a custom hierarchy; Manage resources with with statements and context managers; Use comprehensions for simple transforms and generators for lazy large data; Use slots for memory and join instead of loop concatenation')
    out = m.format_review(review)
    assert "# Python Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['mutable default arguments used in function signatures', 'type comparison with type equality instead of isinstance', 'value compared to none with equality operator', 'star imports from modules instead of explicit imports', 'bare except clauses swallowing errors silently', 'string concatenation built in loops instead of join'])
    review = m.review_python_patterns_code(code)
    assert set(review.anti_patterns) == {'mutable_default', 'none_equality', 'type_equality', 'star_imports', 'bare_except', 'string_concat_loop'}


def test_python_patterns_patterns_readability_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_readability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_readability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_type_hints_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_type_hints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_type_hints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_error_handling_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_context_managers_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_context_managers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_context_managers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_comprehensions_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_comprehensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_comprehensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_memory_performance_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_memory_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_memory_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_anti_mutable_default_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_anti_mutable_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_anti_mutable_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_anti_type_equality_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_anti_type_equality_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_anti_type_equality_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_anti_none_equality_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_anti_none_equality_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_anti_none_equality_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_anti_star_imports_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_anti_star_imports_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_anti_star_imports_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_anti_bare_except_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_anti_bare_except_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_anti_bare_except_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_patterns_anti_string_concat_loop_decision():
    import capri_runtime.python_patterns_patterns as m
    r1 = m.python_patterns_patterns_anti_string_concat_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_patterns_anti_string_concat_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
