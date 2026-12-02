import dataclasses

import pytest

from capri_runtime.react_patterns import (
    AREA_RENDER, AREA_HOOKS, AREA_STATE, AREA_RSC, AREA_SUSPENSE,
    AREA_FORMS, AREA_DATA, AREA_COMPOSITION, AREA_PERFORMANCE,
    AREA_A11Y, AREA_ROUTING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    ReactReview, review_react_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 11
        assert set(PATTERN_AREAS) == {
            AREA_RENDER, AREA_HOOKS, AREA_STATE, AREA_RSC, AREA_SUSPENSE,
            AREA_FORMS, AREA_DATA, AREA_COMPOSITION, AREA_PERFORMANCE,
            AREA_A11Y, AREA_ROUTING,
        }

    def test_render_purity(self):
        assert classify_pattern_area("render pure function props and state derived state") == AREA_RENDER

    def test_hooks(self):
        assert classify_pattern_area("hook usestate useeffect usememo cleanup functional updater") == AREA_HOOKS

    def test_state(self):
        assert classify_pattern_area("state location lift state context external store zustand") == AREA_STATE

    def test_rsc(self):
        assert classify_pattern_area("server component client component rsc use client") == AREA_RSC

    def test_suspense(self):
        assert classify_pattern_area("suspense error boundary skeleton react-error-boundary") == AREA_SUSPENSE

    def test_forms(self):
        assert classify_pattern_area("form action useactionstate controlled input form element") == AREA_FORMS

    def test_data(self):
        assert classify_pattern_area("data fetching tanstack query swr usequery cache") == AREA_DATA

    def test_composition(self):
        assert classify_pattern_area("composition children render prop compound component slot") == AREA_COMPOSITION

    def test_performance(self):
        assert classify_pattern_area("performance react.memo render cascade list key virtualize") == AREA_PERFORMANCE

    def test_accessibility(self):
        assert classify_pattern_area("accessibility a11y semantic html keyboard aria") == AREA_A11Y

    def test_routing(self):
        assert classify_pattern_area("routing router react router nested layout loader") == AREA_ROUTING

    def test_default_render(self):
        assert classify_pattern_area("some unrelated topic") == AREA_RENDER

    def test_render_prop_not_render_purity(self):
        # "render prop" must classify under composition, not render_purity
        assert classify_pattern_area("composition render prop") == AREA_COMPOSITION

    def test_performance_not_forms(self):
        # "performance" contains "form" substring; must not match forms
        assert classify_pattern_area("performance") == AREA_PERFORMANCE

    def test_performance_not_forms_with_memo(self):
        assert classify_pattern_area("performance react.memo") == AREA_PERFORMANCE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_render_idiom(self):
        assert "render" in select_idiom(AREA_RENDER)

    def test_performance_idiom(self):
        assert "React.memo" in select_idiom(AREA_PERFORMANCE)

    def test_hooks_idiom(self):
        assert "top-level" in select_idiom(AREA_HOOKS)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_RENDER]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "derived_state_in_effect", "side_effect_in_render",
            "conditional_hook", "effect_fetch", "memo_misuse", "unstable_key",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "function Cart({ items }) {\n  const total = items.reduce((s, i) => s + i.price, 0);\n  return <span>{formatMoney(total)}</span>;\n}"
        assert detect_anti_pattern(code) == []

    def test_derived_state_in_effect(self):
        code = "function Cart({ items }) {\n  const [total, setTotal] = useState(0);\n  useEffect(() => { setTotal(items.reduce(...)); }, [items]);\n  return <span>{total}</span>;\n}"
        assert "derived_state_in_effect" in detect_anti_pattern(code)

    def test_conditional_hook(self):
        code = "function A(x) {\n  if (x) { const v = useState(0); }\n}"
        assert "conditional_hook" in detect_anti_pattern(code)

    def test_effect_fetch(self):
        code = "useEffect(() => { fetch('/api'); }, []);"
        assert "effect_fetch" in detect_anti_pattern(code)

    def test_memo_misuse(self):
        code = "const Memo = React.memo(Comp);"
        assert "memo_misuse" in detect_anti_pattern(code)

    def test_unstable_key(self):
        code = "{items.map((i, index) => <li key={index}>{i}</li>)}"
        assert "unstable_key" in detect_anti_pattern(code)

    def test_effect_with_set_but_no_fetch(self):
        code = "useEffect(() => { setLoading(true); }, []);"
        assert "effect_fetch" not in detect_anti_pattern(code)
        assert "derived_state_in_effect" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "function Cart({ items }) {\n  const [total, setTotal] = useState(0);\n  useEffect(() => { setTotal(items.reduce(...)); }, [items]);\n  return <span>{total}</span>;\n}"
        review = review_react_code(code)
        assert review.area == AREA_HOOKS
        assert "derived_state_in_effect" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "function Cart({ items }) {\n  const total = items.reduce((s, i) => s + i.price, 0);\n  return <span>{formatMoney(total)}</span>;\n}"
        review = review_react_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_react_code("function A() { return null; }")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_react_code("server component client component rsc")
        assert review.area == AREA_RSC
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = ReactReview(
            area=AREA_PERFORMANCE,
            anti_patterns=("memo_misuse",),
            idiom="Wrap in React.memo only when justified",
        )
        text = format_review(review)
        assert "React Pattern Review" in text
        assert "performance" in text
        assert "memo_misuse" in text
        assert "Wrap in React.memo" in text

    def test_format_review_no_anti_patterns(self):
        review = ReactReview(area=AREA_RENDER, anti_patterns=(), idiom="derive during render")
        text = format_review(review)
        assert "anti-patterns: none" in text
