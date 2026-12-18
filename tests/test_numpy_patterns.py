"""Tests for the numpy patterns core (S818)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.numpy_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.numpy_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.numpy_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.numpy_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.numpy_patterns import detect_anti_pattern
    cases = {
        "float_precision_loss": ("the pipeline suffers float precision lost silently on large sums", "the pipeline keeps precision preserved across the sums"),
        "uninitialized_array": ("the code reads an array used before it is initialized", "the code ensures the array initialized before use"),
        "implicit_cast_dtype": ("the operation causes dtype changes implicitly during the math", "the operation uses a dtype cast explicit and controlled"),
        "copy_vs_view": ("the code passes a view used where a copy was intended", "the code makes a copy used where needed before mutation"),
        "nan_handling": ("the metric lets nans propagate and corrupt comparisons", "the metric keeps nans handled explicitly before comparing"),
        "in_place_mutation": ("the routine causes an array mutated in place unexpectedly on input", "the routine avoids any mutation so the input array left unmodified"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_numpy_creation_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_creation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_creation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_dtypes_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_dtypes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_dtypes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_indexing_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_indexing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_indexing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_ufuncs_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_ufuncs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_ufuncs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_linalg_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_linalg_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_linalg_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_random_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_random_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_random_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_testing_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_anti_float_precision_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_anti_float_precision_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_anti_float_precision_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_anti_uninitialized_array_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_anti_uninitialized_array_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_anti_uninitialized_array_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_anti_implicit_cast_dtype_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_anti_implicit_cast_dtype_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_anti_implicit_cast_dtype_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_anti_copy_vs_view_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_anti_copy_vs_view_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_anti_copy_vs_view_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_anti_nan_handling_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_anti_nan_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_anti_nan_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_numpy_anti_in_place_mutation_decision():
    import capri_runtime.numpy_patterns as m
    r1 = m.numpy_anti_in_place_mutation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.numpy_anti_in_place_mutation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.numpy_patterns import plan_computing, format_plan, PATTERN_AREAS
    plan = plan_computing("a compute concern", creation="zeros", dtype="float64", indexing="slice", ufunc="broadcast", linalg="solve", random_kind="seeded", testing="allclose")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "numpy Computing Plan" in format_plan(plan)
