"""Tests for godot_patterns_patterns."""

import pytest

from capri_runtime import godot_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_TYPING, m.AREA_SCENES, m.AREA_SIGNALS,
        m.AREA_RESOURCES, m.AREA_AUTOLOADS, m.AREA_INPUT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TYPING", "AREA_SCENES", "AREA_SIGNALS",
        "AREA_RESOURCES", "AREA_AUTOLOADS", "AREA_INPUT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Static typing annotates all variables and functions for autocomplete.') == m.AREA_TYPING
    assert m.classify_pattern_area('Scene design splits scenes into components and RefCounted logic classes.') == m.AREA_SCENES
    assert m.classify_pattern_area('Signals emit signals for communication between nodes instead of parent calls.') == m.AREA_SIGNALS
    assert m.classify_pattern_area('Resources use @export parameters and duplicate shared resources before mutation.') == m.AREA_RESOURCES
    assert m.classify_pattern_area('Autoloads use autoloads for cross-scene services only, not gameplay state.') == m.AREA_AUTOLOADS
    assert m.classify_pattern_area('Input mapping uses InputMap actions for input handling instead of key checks.') == m.AREA_INPUT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_TYPING) == m.IDIOMS[m.AREA_TYPING]
    assert m.select_idiom(m.AREA_SCENES) == m.IDIOMS[m.AREA_SCENES]
    assert m.select_idiom(m.AREA_SIGNALS) == m.IDIOMS[m.AREA_SIGNALS]
    assert m.select_idiom(m.AREA_RESOURCES) == m.IDIOMS[m.AREA_RESOURCES]
    assert m.select_idiom(m.AREA_AUTOLOADS) == m.IDIOMS[m.AREA_AUTOLOADS]
    assert m.select_idiom(m.AREA_INPUT) == m.IDIOMS[m.AREA_INPUT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('untyped variables and functions used throughout scripts', ['untyped_everything'])),
        (('one massive script used instead of splitting into components', ['monolithic_script'])),
        (('child nodes calling get_parent methods directly', ['parent_coupling'])),
        (('deep get_node paths used to reach nodes', ['deep_node_paths'])),
        (('magic numbers used in scripts instead of exported parameters', ['magic_numbers'])),
        (('shared resource mutated without duplicating first', ['mutate_shared_resource'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Scripts are fully typed, scenes split into components, signals communicate between nodes, resources are duplicated before mutation, and input uses InputMap.') == []


def test_review_is_frozen_dataclass():
    review = m.review_godot_patterns_code('Scripts are fully typed, scenes split into components, signals communicate between nodes, resources are duplicated before mutation, and input uses InputMap.')
    assert review.area == m.classify_pattern_area('Scripts are fully typed, scenes split into components, signals communicate between nodes, resources are duplicated before mutation, and input uses InputMap.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_godot_patterns_code('Scripts are fully typed, scenes split into components, signals communicate between nodes, resources are duplicated before mutation, and input uses InputMap.')
    out = m.format_review(review)
    assert "# Godot Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['untyped variables and functions used throughout scripts', 'one massive script used instead of splitting into components', 'child nodes calling get_parent methods directly', 'deep get_node paths used to reach nodes', 'magic numbers used in scripts instead of exported parameters', 'shared resource mutated without duplicating first'])
    review = m.review_godot_patterns_code(code)
    assert set(review.anti_patterns) == {'untyped_everything', 'deep_node_paths', 'monolithic_script', 'mutate_shared_resource', 'magic_numbers', 'parent_coupling'}


def test_godot_patterns_patterns_static_typing_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_static_typing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_static_typing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_scene_design_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_scene_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_scene_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_signals_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_signals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_signals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_resources_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_resources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_resources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_autoloads_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_autoloads_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_autoloads_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_input_mapping_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_input_mapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_input_mapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_anti_untyped_everything_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_anti_untyped_everything_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_anti_untyped_everything_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_anti_monolithic_script_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_anti_monolithic_script_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_anti_monolithic_script_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_anti_parent_coupling_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_anti_parent_coupling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_anti_parent_coupling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_anti_deep_node_paths_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_anti_deep_node_paths_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_anti_deep_node_paths_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_anti_magic_numbers_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_anti_magic_numbers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_anti_magic_numbers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_godot_patterns_patterns_anti_mutate_shared_resource_decision():
    import capri_runtime.godot_patterns_patterns as m
    r1 = m.godot_patterns_patterns_anti_mutate_shared_resource_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.godot_patterns_patterns_anti_mutate_shared_resource_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
