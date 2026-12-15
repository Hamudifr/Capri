import dataclasses

import pytest

from capri_runtime.frontend_patterns import (
    AREA_COMPONENTS, AREA_HOOKS, AREA_STATE, AREA_PERFORMANCE,
    AREA_FORMS, AREA_ERROR, AREA_ANIMATION, AREA_A11Y,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    FrontendReview, review_frontend_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_COMPONENTS, AREA_HOOKS, AREA_STATE, AREA_PERFORMANCE,
            AREA_FORMS, AREA_ERROR, AREA_ANIMATION, AREA_A11Y,
        }

    def test_components(self):
        assert classify_pattern_area("composition compound component render prop children component pattern") == AREA_COMPONENTS

    def test_hooks(self):
        assert classify_pattern_area("custom hook usetoggle usequery usedebounce hook pattern refetch") == AREA_HOOKS

    def test_state(self):
        assert classify_pattern_area("state management usestate usereducer context zustand reducer provider") == AREA_STATE

    def test_performance(self):
        assert classify_pattern_area("performance memoization usememo usecallback code splitting virtualization") == AREA_PERFORMANCE

    def test_forms(self):
        assert classify_pattern_area("form controlled input validation zod form handling") == AREA_FORMS

    def test_error_boundary(self):
        assert classify_pattern_area("error boundary errorboundary getderivedstatefromerror componentdidcatch fallback") == AREA_ERROR

    def test_animation(self):
        assert classify_pattern_area("animation framer motion animatepresence transition") == AREA_ANIMATION

    def test_accessibility(self):
        assert classify_pattern_area("accessibility a11y keyboard navigation focus management aria combobox") == AREA_A11Y

    def test_default_components(self):
        assert classify_pattern_area("some unrelated topic") == AREA_COMPONENTS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_components_idiom(self):
        assert "ompos" in select_idiom(AREA_COMPONENTS)

    def test_performance_idiom(self):
        assert "emoize" in select_idiom(AREA_PERFORMANCE)

    def test_hooks_idiom(self):
        assert "ref" in select_idiom(AREA_HOOKS)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_COMPONENTS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "derived_state_in_effect", "inline_refetch", "unjustified_memo",
            "index_key", "in_place_sort", "uncontrolled_input",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "function Card({ children }) { return <div>{children}</div>; }\n"
        assert detect_anti_pattern(code) == []

    def test_derived_state_in_effect(self):
        code = "function Comp() {\n  const [total, setTotal] = useState(0);\n  useEffect(() => { setTotal(x); }, [x]);\n  return null;\n}"
        assert "derived_state_in_effect" in detect_anti_pattern(code)

    def test_inline_refetch_usequery(self):
        code = "function Comp() { const { data } = useQuery('k', () => fetch('/x')); return null; }"
        assert "inline_refetch" in detect_anti_pattern(code)

    def test_unjustified_memo(self):
        code = "const val = useMemo(() => compute(x), [x]);"
        assert "unjustified_memo" in detect_anti_pattern(code)

    def test_index_key(self):
        code = "{items.map((m, index) => <div key={index}>{m.name}</div>)}"
        assert "index_key" in detect_anti_pattern(code)

    def test_in_place_sort(self):
        code = "const sorted = markets.sort((a, b) => b.volume - a.volume);"
        assert "in_place_sort" in detect_anti_pattern(code)

    def test_copy_before_sort_not_flagged(self):
        code = "const sorted = useMemo(() => [...markets].sort((a, b) => b.volume - a.volume), [markets]);"
        assert "in_place_sort" not in detect_anti_pattern(code)

    def test_uncontrolled_input(self):
        code = "<input placeholder=\"name\" />"
        assert "uncontrolled_input" in detect_anti_pattern(code)

    def test_controlled_input_not_flagged(self):
        code = "<input value={name} onChange={(e) => setName(e.target.value)} />"
        assert "uncontrolled_input" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "function Comp() {\n"
            "  const [total, setTotal] = useState(0);\n"
            "  useEffect(() => { setTotal(items.reduce(...)); }, [items]);\n"
            "  const sorted = markets.sort((a, b) => b.volume - a.volume);\n"
            "  return markets.map((m, index) => <div key={index}>{m.name}</div>);\n"
            "}\n"
        )
        review = review_frontend_code(code)
        assert review.area == AREA_STATE
        assert "derived_state_in_effect" in review.anti_patterns
        assert "index_key" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "function Card({ children }) { return <div>{children}</div>; }\n"
        review = review_frontend_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_frontend_code("function A() { return null; }")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_frontend_code("performance memoization code splitting virtualization")
        assert review.area == AREA_PERFORMANCE
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = FrontendReview(
            area=AREA_PERFORMANCE,
            anti_patterns=("unjustified_memo",),
            idiom="Memoize only when profiled",
        )
        text = format_review(review)
        assert "Frontend Pattern Review" in text
        assert "performance" in text
        assert "unjustified_memo" in text
        assert "Memoize only when profiled" in text

    def test_format_review_no_anti_patterns(self):
        review = FrontendReview(area=AREA_COMPONENTS, anti_patterns=(), idiom="compose with children")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_frontend_patterns_component_patterns_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_component_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_component_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_custom_hooks_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_custom_hooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_custom_hooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_state_management_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_state_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_state_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_performance_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_forms_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_forms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_forms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_error_boundary_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_error_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_error_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_animation_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_animation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_animation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_accessibility_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_accessibility_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_accessibility_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_anti_derived_state_in_effect_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_anti_derived_state_in_effect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_anti_derived_state_in_effect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_anti_inline_refetch_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_anti_inline_refetch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_anti_inline_refetch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_anti_unjustified_memo_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_anti_unjustified_memo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_anti_unjustified_memo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_anti_index_key_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_anti_index_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_anti_index_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_anti_in_place_sort_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_anti_in_place_sort_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_anti_in_place_sort_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontend_patterns_anti_uncontrolled_input_decision():
    import capri_runtime.frontend_patterns as m
    r1 = m.frontend_patterns_anti_uncontrolled_input_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontend_patterns_anti_uncontrolled_input_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
