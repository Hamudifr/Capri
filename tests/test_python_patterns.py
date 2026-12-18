"""Tests for capri_runtime.python_patterns (S378)."""

import dataclasses

import pytest

from capri_runtime.python_patterns import (
    ANTI_PATTERNS,
    AREA_COMPREHENSIONS,
    AREA_CONCURRENCY,
    AREA_DATA,
    AREA_EXCEPTIONS,
    AREA_MEMORY,
    AREA_PACKAGE,
    AREA_READABILITY,
    AREA_RESOURCES,
    AREA_TYPING,
    IDIOMS,
    PATTERN_AREAS,
    PythonReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_python_code,
    select_idiom,
)


class TestClassifyArea:
    def test_exceptions(self):
        assert classify_pattern_area("how to handle exceptions with EAFP") == AREA_EXCEPTIONS

    def test_resources(self):
        assert classify_pattern_area("context manager with open") == AREA_RESOURCES

    def test_comprehensions(self):
        assert classify_pattern_area("list comprehension and generator") == AREA_COMPREHENSIONS

    def test_typing(self):
        assert classify_pattern_area("type hints and annotations") == AREA_TYPING

    def test_data(self):
        assert classify_pattern_area("dataclass and namedtuple") == AREA_DATA

    def test_concurrency(self):
        assert classify_pattern_area("threading and async concurrency") == AREA_CONCURRENCY

    def test_package(self):
        assert classify_pattern_area("package import layout") == AREA_PACKAGE

    def test_memory(self):
        assert classify_pattern_area("__slots__ memory optimization") == AREA_MEMORY

    def test_readability_default(self):
        assert classify_pattern_area("some unrelated thing") == AREA_READABILITY


class TestSelectIdiom:
    def test_exceptions(self):
        assert "EAFP" in select_idiom(AREA_EXCEPTIONS)

    def test_resources(self):
        assert "Context managers" in select_idiom(AREA_RESOURCES)

    def test_typing(self):
        assert "Type hints" in select_idiom(AREA_TYPING)

    def test_concurrency(self):
        assert "Threads" in select_idiom(AREA_CONCURRENCY)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_READABILITY]


class TestDetectAntiPattern:
    def test_all_detected(self):
        code = (
            "def f(item, items=[]):\n"
            "    if type(x) == list:\n"
            "        if v == None:\n"
            "            from os.path import *\n"
            "            try:\n"
            "                g()\n"
            "            except:\n"
            "                pass"
        )
        found = detect_anti_pattern(code)
        assert "mutable_default_arg" in found
        assert "type_check_with_type" in found
        assert "compare_none_with_eq" in found
        assert "star_import" in found
        assert "bare_except" in found

    def test_clean(self):
        assert detect_anti_pattern("def f(x):\n    return x") == []


class TestReview:
    def test_review_detects(self):
        code = "def f(item, items=[]):\n    try:\n        g()\n    except:\n        pass"
        review = review_python_code(code)
        assert review.area == AREA_EXCEPTIONS
        assert "mutable_default_arg" in review.anti_patterns
        assert "bare_except" in review.anti_patterns
        assert review.idiom

    def test_clean_review(self):
        review = review_python_code("def f(x: int) -> int:\n    return x")
        assert review.anti_patterns == ()


class TestFormatReview:
    def test_structure(self):
        review = review_python_code("def f(item, items=[]):\n    pass")
        text = format_review(review)
        assert "Python Pattern Review" in text
        assert "mutable_default_arg" in text

    def test_no_anti_patterns(self):
        review = review_python_code("x = 1")
        assert "anti-patterns: none" in format_review(review)


class TestTables:
    def test_tables_populated(self):
        assert len(PATTERN_AREAS) == 9
        assert len(IDIOMS) == 9
        assert len(ANTI_PATTERNS) == 5


class TestFrozen:
    def test_review_frozen(self):
        review = review_python_code("x = 1")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"


def test_python_patterns_exceptions_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_exceptions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_exceptions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_resource_management_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_resource_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_resource_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_comprehensions_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_comprehensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_comprehensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_typing_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_typing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_typing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_data_classes_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_data_classes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_data_classes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_concurrency_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_package_organization_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_package_organization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_package_organization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_memory_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_readability_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_readability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_readability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_anti_mutable_default_arg_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_anti_mutable_default_arg_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_anti_mutable_default_arg_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_anti_type_check_with_type_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_anti_type_check_with_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_anti_type_check_with_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_anti_compare_none_with_eq_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_anti_compare_none_with_eq_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_anti_compare_none_with_eq_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_anti_star_import_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_anti_star_import_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_anti_star_import_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_python_patterns_anti_bare_except_decision():
    import capri_runtime.python_patterns as m
    r1 = m.python_patterns_anti_bare_except_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.python_patterns_anti_bare_except_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
