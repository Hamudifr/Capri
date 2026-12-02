"""Tests for the React testing patterns runtime module (S436)."""

from capri_runtime.react_testing_patterns import (
    AREA_A11Y, AREA_COVERAGE, AREA_HOOKS, AREA_NETWORK, AREA_COMPONENT,
    AREA_PYRAMID, ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area,
    detect_anti_pattern, format_review, review_react_testing_code,
    select_idiom,
)

AREAS = {AREA_COMPONENT, AREA_HOOKS, AREA_NETWORK, AREA_A11Y, AREA_COVERAGE, AREA_PYRAMID}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_component(self):
        assert classify_pattern_area("component test with rtl queries") == AREA_COMPONENT

    def test_classify_hooks(self):
        assert classify_pattern_area("custom hook test") == AREA_HOOKS

    def test_classify_network(self):
        assert classify_pattern_area("msw network mocking") == AREA_NETWORK

    def test_classify_a11y(self):
        assert classify_pattern_area("axe accessibility assertions") == AREA_A11Y

    def test_classify_coverage(self):
        assert classify_pattern_area("coverage targets") == AREA_COVERAGE

    def test_classify_pyramid(self):
        assert classify_pattern_area("playwright component vs e2e pyramid") == AREA_PYRAMID

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_COMPONENT


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_COMPONENT)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_container_query_selector(self):
        assert "container_query_selector" in detect_anti_pattern("const el = container.querySelector('.x')\n")

    def test_assert_render_count(self):
        assert "assert_render_count" in detect_anti_pattern("expect(render.count).toBe(1)\n")

    def test_mock_react(self):
        assert "mock_react" in detect_anti_pattern("jest.mock('react')\n")

    def test_mock_child_components(self):
        assert "mock_child_components" in detect_anti_pattern("jest.mock('./ChildComponent')\n")

    def test_ignore_act_warnings(self):
        code = "console.error = jest.fn()\nact(() => {})\n"
        assert "ignore_act_warnings" in detect_anti_pattern(code)

    def test_act_with_restore_clean(self):
        code = "const spy = vi.spyOn(console, 'error').mockImplementation(() => {});\nact(() => {});\nspy.mockRestore();\n"
        assert "ignore_act_warnings" not in detect_anti_pattern(code)

    def test_shared_mutable_state(self):
        code = "let state = {}\nbeforeEach(() => {})\n"
        assert "shared_mutable_state" in detect_anti_pattern(code)

    def test_skipped_test_passes(self):
        assert "skipped_test_passes" in detect_anti_pattern("it.skip('x', () => { expect(1).toBe(1) })\n")

    def test_clean_code_no_anti(self):
        assert detect_anti_pattern("screen.getByRole('button')\n") == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_react_testing_code("screen.getByRole('button')\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_react_testing_code("screen.getByRole('button')\n")
        try:
            rv.area = AREA_COMPONENT
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_react_testing_code("jest.mock('react')\n")
        assert "mock_react" in rv.anti_patterns

    def test_format_review(self):
        rv = review_react_testing_code("screen.getByRole('button')\n")
        text = format_review(rv)
        assert "React Testing Pattern Review" in text
        assert rv.area in text
