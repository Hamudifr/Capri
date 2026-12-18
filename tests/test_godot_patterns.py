"""Tests for the Godot 4 patterns runtime module (S431)."""

from capri_runtime.godot_patterns import (
    AREA_AUTOLOADS, AREA_INPUT, AREA_LIFECYCLE, AREA_RESOURCES, AREA_SCENE_NODES,
    AREA_SIGNALS, AREA_TYPING, ANTI_PATTERNS, PATTERN_AREAS,
    classify_pattern_area, detect_anti_pattern, format_review, review_godot_code,
    select_idiom,
)

AREAS = {
    AREA_TYPING, AREA_SCENE_NODES, AREA_SIGNALS, AREA_RESOURCES,
    AREA_AUTOLOADS, AREA_INPUT, AREA_LIFECYCLE,
}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_every_area_has_idiom_and_anti_patterns(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_classify_scene_tree(self):
        assert classify_pattern_area("how should I structure the scene tree") == AREA_SCENE_NODES

    def test_classify_signals(self):
        assert classify_pattern_area("connecting signals one-shot") == AREA_SIGNALS

    def test_classify_resources(self):
        assert classify_pattern_area("storing data in Resources") == AREA_RESOURCES

    def test_classify_autoloads(self):
        assert classify_pattern_area("autoloads as global state") == AREA_AUTOLOADS

    def test_classify_input(self):
        assert classify_pattern_area("InputMap input actions") == AREA_INPUT

    def test_classify_lifecycle(self):
        assert classify_pattern_area("queue_free lifecycle safety") == AREA_LIFECYCLE

    def test_classify_static_typing(self):
        assert classify_pattern_area("static typing in GDScript") == AREA_TYPING

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("something unrelated") == AREA_TYPING


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert isinstance(select_idiom(area), str) and select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_TYPING)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_untyped_vars(self):
        assert "untyped_vars" in detect_anti_pattern("var x = 5\nvar y = x + 1\n")

    def test_typed_vars_clean(self):
        code = "var x: int = 5\n"
        assert "untyped_vars" not in detect_anti_pattern(code)

    def test_child_reaching_up(self):
        code = "func _ready():\n    var p = get_parent()\n    p.call('hurt')\n"
        assert "child_reaching_up" in detect_anti_pattern(code)

    def test_hard_get_node_paths(self):
        code = "func _ready():\n    var t = get_node('./CanvasLayer/HUD/Label')\n"
        assert "hard_get_node_paths" in detect_anti_pattern(code)

    def test_mutating_shared_resource(self):
        code = "var data = load('res://data.tres')\nfunc _ready():\n    data.value = 7\n"
        assert "mutating_shared_resource" in detect_anti_pattern(code)

    def test_duplicate_resource_clean(self):
        code = "var data = load('res://data.tres').duplicate()\n"
        assert "mutating_shared_resource" not in detect_anti_pattern(code)

    def test_free_instead_of_queue_free(self):
        code = "func _ready():\n    var n = Node.new()\n    n.free()\n"
        assert "free_instead_of_queue_free" in detect_anti_pattern(code)

    def test_queue_free_clean(self):
        code = "func _ready():\n    var n = Node.new()\n    n.queue_free()\n"
        assert "free_instead_of_queue_free" not in detect_anti_pattern(code)

    def test_missing_instance_valid(self):
        code = "func _ready():\n    await get_tree().create_timer(1.0).timeout\n    take_damage(5)\n"
        assert "missing_instance_valid" in detect_anti_pattern(code)

    def test_instance_valid_clean(self):
        code = "func _ready():\n    await get_tree().create_timer(1.0).timeout\n    if is_instance_valid(self):\n        take_damage(5)\n"
        assert "missing_instance_valid" not in detect_anti_pattern(code)

    def test_clean_code_no_anti(self):
        code = "extends RefCounted\n\nfunc apply(value: int) -> int:\n    return value + 1\n"
        assert detect_anti_pattern(code) == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_godot_code("var x = 1\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_godot_code("var x = 1\n")
        try:
            rv.area = AREA_TYPING
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_godot_code("var x = 1\nvar n = Node.new()\n    n.free()\n")
        assert "untyped_vars" in rv.anti_patterns

    def test_format_review(self):
        rv = review_godot_code("var x = 1\n")
        text = format_review(rv)
        assert "Godot Pattern Review" in text
        assert rv.area in text


def test_godot_static_typing_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_static_typing_decision(True)["typed"] is True
    assert m.godot_static_typing_decision(False)["typed"] is False


def test_godot_scene_node_design_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_scene_node_design_decision(True)["clean"] is True
    assert m.godot_scene_node_design_decision(False)["clean"] is False


def test_godot_signals_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_signals_decision(True)["clean"] is True
    assert m.godot_signals_decision(False)["clean"] is False


def test_godot_resources_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_resources_decision(True)["duplicated"] is True
    assert m.godot_resources_decision(False)["duplicated"] is False


def test_godot_autoloads_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_autoloads_decision(True)["few_documented"] is True
    assert m.godot_autoloads_decision(False)["few_documented"] is False


def test_godot_input_lifecycle_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_input_lifecycle_decision(True)["mapped_physics"] is True
    assert m.godot_input_lifecycle_decision(False)["mapped_physics"] is False


def test_godot_lifecycle_safety_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_lifecycle_safety_decision(True)["safe"] is True
    assert m.godot_lifecycle_safety_decision(False)["safe"] is False


def test_godot_anti_untyped_vars_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_anti_untyped_vars_decision(True)["clean"] is True
    assert m.godot_anti_untyped_vars_decision(False)["clean"] is False


def test_godot_anti_child_reaching_up_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_anti_child_reaching_up_decision(True)["clean"] is True
    assert m.godot_anti_child_reaching_up_decision(False)["clean"] is False


def test_godot_anti_logic_in_nodes_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_anti_logic_in_nodes_decision(True)["clean"] is True
    assert m.godot_anti_logic_in_nodes_decision(False)["clean"] is False


def test_godot_anti_hard_get_node_paths_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_anti_hard_get_node_paths_decision(True)["clean"] is True
    assert m.godot_anti_hard_get_node_paths_decision(False)["clean"] is False


def test_godot_anti_free_instead_of_queue_free_decision():
    import capri_runtime.godot_patterns as m
    assert m.godot_anti_free_instead_of_queue_free_decision(True)["clean"] is True
    assert m.godot_anti_free_instead_of_queue_free_decision(False)["clean"] is False
