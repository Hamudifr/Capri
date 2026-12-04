"""Tests for capri_runtime.generating_python_installer_patterns (S601)."""

import dataclasses

import pytest

from capri_runtime.generating_python_installer_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    GeneratingPythonInstallerReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_generating_python_installer_code,
    select_idiom,
    AREA_PARAMS,
    AREA_BUILD_CHECK,
    AREA_COMPILE,
    AREA_EXCLUSION,
    AREA_SLIM,
    AREA_PACKAGING
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("parameter confirmation prompt", AREA_PARAMS),
        ("build check before compile", AREA_BUILD_CHECK),
        ("compile optimization with nuitka", AREA_COMPILE),
        ("module exclusion list", AREA_EXCLUSION),
        ("dist slimming and packaging", AREA_SLIM),
        ("installer packaging with inno setup", AREA_PACKAGING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_PARAMS


@pytest.mark.parametrize("area", [AREA_PARAMS, AREA_BUILD_CHECK, AREA_COMPILE, AREA_EXCLUSION, AREA_SLIM, AREA_PACKAGING])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PARAMS)


@pytest.mark.parametrize("anti,code", [
    ("default_params_used", "default params used and the prompt skipped"),
        ("black_window_kept", "black window kept because console not hidden"),
        ("bloat_included", "bloat included and extra modules shipped"),
        ("upx_compression", "apply upx compression to the executable"),
        ("arch_mismatch", "ship with arch mismatch on a wrong arch"),
        ("dll_unchecked", "dll skipped from the runtime check"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "default_params_used": "confirm the parameters with a user prompt first",
                "black_window_kept": "hide the console window so no console remains",
                "bloat_included": "exclude unneeded modules to trim the bloat",
                "upx_compression": "skip upx and ship the uncompressed build",
                "arch_mismatch": "verify the target arch matches the build",
                "dll_unchecked": "verify each dll and confirm libs are present",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_generating_python_installer_code("parameter confirmation prompt")
    assert isinstance(review, GeneratingPythonInstallerReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PARAMS


def test_format_review_contains_area_and_anti_patterns():
    review = review_generating_python_installer_code("default params used and the prompt skipped")
    out = format_review(review)
    assert "Generating Python Installer Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_generating_python_installer_patterns_param_confirmation_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_param_confirmation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_param_confirmation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_build_check_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_build_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_build_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_compile_optimization_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_compile_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_compile_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_module_exclusion_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_module_exclusion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_module_exclusion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_dist_slimming_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_dist_slimming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_dist_slimming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_installer_packaging_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_installer_packaging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_installer_packaging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_anti_default_params_used_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_anti_default_params_used_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_anti_default_params_used_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_anti_black_window_kept_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_anti_black_window_kept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_anti_black_window_kept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_anti_bloat_included_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_anti_bloat_included_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_anti_bloat_included_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_anti_upx_compression_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_anti_upx_compression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_anti_upx_compression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_anti_arch_mismatch_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_anti_arch_mismatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_anti_arch_mismatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generating_python_installer_patterns_anti_dll_unchecked_decision():
    import capri_runtime.generating_python_installer_patterns as m
    r1 = m.generating_python_installer_patterns_anti_dll_unchecked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generating_python_installer_patterns_anti_dll_unchecked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
