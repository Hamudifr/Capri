"""Tests for the Godot 4 testing patterns runtime module (S432)."""

from capri_runtime.godot_testing_patterns import (
    AREA_CHECK_SCENE, AREA_CI, AREA_GDUNET4, AREA_GUT, AREA_LOGIC, AREA_SCENE,
    ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area, detect_anti_pattern,
    format_review, review_godot_testing_code, select_idiom,
)

AREAS = {AREA_LOGIC, AREA_SCENE, AREA_CHECK_SCENE, AREA_GDUNET4, AREA_GUT, AREA_CI}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_logic(self):
        assert classify_pattern_area("headless logic test in RefCounted") == AREA_LOGIC

    def test_classify_scene(self):
        assert classify_pattern_area("scene runner test") == AREA_SCENE

    def test_classify_check_scene(self):
        assert classify_pattern_area("zero-dependency check scene") == AREA_CHECK_SCENE

    def test_classify_gdunit4(self):
        assert classify_pattern_area("gdUnit4 fluent assertions") == AREA_GDUNET4

    def test_classify_gut(self):
        assert classify_pattern_area("GUT autofree suites") == AREA_GUT

    def test_classify_ci(self):
        assert classify_pattern_area("ci headless --import") == AREA_CI

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_LOGIC


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_LOGIC)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_missing_import_step(self):
        assert "missing_import_step" in detect_anti_pattern("godot --headless --path . res://tests/verify_logic.tscn\n")

    def test_imported_clean(self):
        assert "missing_import_step" not in detect_anti_pattern("godot --headless --import --quit-after\n")

    def test_mixing_frameworks(self):
        code = "class GdUnitTestSuite:\n    pass\nclass GutTest:\n    pass\n"
        assert "mixing_frameworks" in detect_anti_pattern(code)

    def test_non_headless_tests(self):
        code = "func test_it():\n    simulate_action('ui_accept')\n"
        assert "non_headless_tests" in detect_anti_pattern(code)

    def test_not_freeing_nodes(self):
        code = "func test_node():\n    var n = Node2D.new()\n"
        assert "not_freeing_nodes" in detect_anti_pattern(code)

    def test_freed_nodes_clean(self):
        code = "func test_node():\n    var n = Node2D.new()\n    n.free()\n"
        assert "not_freeing_nodes" not in detect_anti_pattern(code)

    def test_mocking_class_under_test(self):
        code = "class MyGame:\n    pass\nfunc test_it():\n    var m = mock(MyGame)\n"
        assert "mocking_class_under_test" in detect_anti_pattern(code)

    def test_brittle_assertions(self):
        code = "func test_it():\n    assert_eq(get_status(), 'alive')\n"
        assert "brittle_assertions" in detect_anti_pattern(code)

    def test_clean_code_no_anti(self):
        code = "func test_math():\n    var r = RefCounted.new()\n    assert_eq(r.value, 1)\n"
        assert detect_anti_pattern(code) == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_godot_testing_code("func test_math():\n    pass\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_godot_testing_code("func test_math():\n    pass\n")
        try:
            rv.area = AREA_LOGIC
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_godot_testing_code("func test_it():\n    var n = Node2D.new()\n")
        assert "not_freeing_nodes" in rv.anti_patterns

    def test_format_review(self):
        rv = review_godot_testing_code("func test_math():\n    pass\n")
        text = format_review(rv)
        assert "Godot Testing Pattern Review" in text
        assert rv.area in text
