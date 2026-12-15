"""Tests for compose_multiplatform_patterns_patterns."""

import pytest

from capri_runtime import compose_multiplatform_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STATE, m.AREA_NAV, m.AREA_API,
        m.AREA_RECOMPOSITION, m.AREA_THEMING, m.AREA_LIFECYCLE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STATE", "AREA_NAV", "AREA_API",
        "AREA_RECOMPOSITION", "AREA_THEMING", "AREA_LIFECYCLE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('hold ui state in a viewmodel and expose stateflow') == m.AREA_STATE
    assert m.classify_pattern_area('route navigation with type-safe serializable routes') == m.AREA_NAV
    assert m.classify_pattern_area('design composables with slot-based parameters') == m.AREA_API
    assert m.classify_pattern_area('optimize recomposition with stable types and keys') == m.AREA_RECOMPOSITION
    assert m.classify_pattern_area('apply material 3 dynamic theming in the theme') == m.AREA_THEMING
    assert m.classify_pattern_area('collect state in composables with lifecycle awareness') == m.AREA_LIFECYCLE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STATE) == m.IDIOMS[m.AREA_STATE]
    assert m.select_idiom(m.AREA_NAV) == m.IDIOMS[m.AREA_NAV]
    assert m.select_idiom(m.AREA_API) == m.IDIOMS[m.AREA_API]
    assert m.select_idiom(m.AREA_RECOMPOSITION) == m.IDIOMS[m.AREA_RECOMPOSITION]
    assert m.select_idiom(m.AREA_THEMING) == m.IDIOMS[m.AREA_THEMING]
    assert m.select_idiom(m.AREA_LIFECYCLE) == m.IDIOMS[m.AREA_LIFECYCLE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('mutablestateof used in viewmodels instead of stateflow', ['mutable_state_in_vm'])),
        (('navcontroller passed deep into composables', ['navcontroller_deep_pass'])),
        (('heavy computation placed inside a composable function', ['computation_in_composable'])),
        (('launchedeffect used as a substitute for viewmodel init', ['launchedeffect_init'])),
        (('new object instances created in composable parameters', ['new_instances_in_params'])),
        (('unstable types causing unnecessary recomposition', ['unstable_recomposition'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The viewmodel exposes stateflow, composables collect with lifecycle awareness, and navigation uses type-safe serializable routes.') == []


def test_review_is_frozen_dataclass():
    review = m.review_compose_multiplatform_code('The viewmodel exposes stateflow, composables collect with lifecycle awareness, and navigation uses type-safe serializable routes.')
    assert review.area == m.classify_pattern_area('The viewmodel exposes stateflow, composables collect with lifecycle awareness, and navigation uses type-safe serializable routes.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_compose_multiplatform_code('The viewmodel exposes stateflow, composables collect with lifecycle awareness, and navigation uses type-safe serializable routes.')
    out = m.format_review(review)
    assert "# Compose Multiplatform Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['mutablestateof used in viewmodels instead of stateflow', 'navcontroller passed deep into composables', 'heavy computation placed inside a composable function', 'launchedeffect used as a substitute for viewmodel init', 'new object instances created in composable parameters', 'unstable types causing unnecessary recomposition'])
    review = m.review_compose_multiplatform_code(code)
    assert set(review.anti_patterns) == {'new_instances_in_params', 'computation_in_composable', 'mutable_state_in_vm', 'unstable_recomposition', 'navcontroller_deep_pass', 'launchedeffect_init'}


def test_compose_multiplatform_patterns_patterns_ui_state_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_ui_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_ui_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_navigation_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_navigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_navigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_composable_api_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_composable_api_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_composable_api_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_recomposition_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_recomposition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_recomposition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_material_theming_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_material_theming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_material_theming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_lifecycle_effects_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_lifecycle_effects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_lifecycle_effects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_anti_mutable_state_in_vm_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_anti_mutable_state_in_vm_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_anti_mutable_state_in_vm_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_anti_navcontroller_deep_pass_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_anti_navcontroller_deep_pass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_anti_navcontroller_deep_pass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_anti_computation_in_composable_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_anti_computation_in_composable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_anti_computation_in_composable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_anti_launchedeffect_init_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_anti_launchedeffect_init_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_anti_launchedeffect_init_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_anti_new_instances_in_params_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_anti_new_instances_in_params_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_anti_new_instances_in_params_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_patterns_anti_unstable_recomposition_decision():
    import capri_runtime.compose_multiplatform_patterns_patterns as m
    r1 = m.compose_multiplatform_patterns_patterns_anti_unstable_recomposition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_patterns_anti_unstable_recomposition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
