import dataclasses

import pytest

from capri_runtime.react_performance_patterns import (
    AREA_WATERFALLS, AREA_BUNDLE, AREA_SERVER, AREA_CLIENT,
    AREA_RERENDER, AREA_RENDERING, AREA_JS, AREA_ADVANCED,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    ReactPerfReview, review_react_performance_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_WATERFALLS, AREA_BUNDLE, AREA_SERVER, AREA_CLIENT,
            AREA_RERENDER, AREA_RENDERING, AREA_JS, AREA_ADVANCED,
        }

    def test_waterfalls(self):
        assert classify_pattern_area("waterfall sequential await promise.all suspense streaming async-") == AREA_WATERFALLS

    def test_bundle(self):
        assert classify_pattern_area("bundle size bundle barrel dynamic import tree-shaking bundle- first-load js") == AREA_BUNDLE

    def test_server(self):
        assert classify_pattern_area("server-side server side rsc server component server action react.cache server-") == AREA_SERVER

    def test_client(self):
        assert classify_pattern_area("client-side client side swr tanstack useeffect fetch client- localstorage listener") == AREA_CLIENT

    def test_rerender(self):
        assert classify_pattern_area("re-render rerender memo usecallback usetransition usedeferredvalue rerender-") == AREA_RERENDER

    def test_rendering(self):
        assert classify_pattern_area("rendering performance rendering content-visibility hydration long list rendering-") == AREA_RENDERING

    def test_js(self):
        assert classify_pattern_area("javascript performance js micro js- hot loop micro-perf flatmap") == AREA_JS

    def test_advanced(self):
        assert classify_pattern_area("advanced pattern useeffectevent stable ref event handler ref advanced-") == AREA_ADVANCED

    def test_default_waterfalls(self):
        assert classify_pattern_area("some unrelated topic") == AREA_WATERFALLS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_waterfalls_idiom(self):
        assert "Promise.all" in select_idiom(AREA_WATERFALLS)

    def test_rerender_idiom(self):
        assert "memo" in select_idiom(AREA_RERENDER)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_WATERFALLS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "sequential_await_waterfall", "barrel_import", "mutable_module_state",
            "component_defined_in_component", "nonprimitive_effect_deps",
            "conditional_and_zero_render",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'const [user, posts, followers] = await Promise.all([\n'
            '  getUser(id),\n'
            '  getPosts(id),\n'
            '  getFollowers(id),\n'
            ']);\n'
            'const Heavy = memo(function Heavy({ items }: { items: Item[] }) {\n'
            '  return <Chart data={transform(items)} />;\n'
            '});\n'
        )
        assert detect_anti_pattern(code) == []

    def test_sequential_await_waterfall(self):
        code = 'const user = await getUser(id);\nconst posts = await getPosts(id);'
        assert "sequential_await_waterfall" in detect_anti_pattern(code)

    def test_promise_all_not_flagged(self):
        code = 'const [user, posts] = await Promise.all([getUser(id), getPosts(id)]);'
        assert "sequential_await_waterfall" not in detect_anti_pattern(code)

    def test_barrel_import(self):
        code = 'import { Button, Card, Modal } from "@/components";'
        assert "barrel_import" in detect_anti_pattern(code)

    def test_single_direct_import_not_flagged(self):
        code = 'import { Button } from "@/components/Button";'
        assert "barrel_import" not in detect_anti_pattern(code)

    def test_mutable_module_state(self):
        code = '// server module\nlet cache = [];'
        assert "mutable_module_state" in detect_anti_pattern(code)

    def test_const_not_flagged(self):
        code = 'const STATIC_HEADER = <h1>Title</h1>;'
        assert "mutable_module_state" not in detect_anti_pattern(code)

    def test_component_defined_in_component(self):
        code = 'function Outer() {\n  const Inner = () => <span />;\n  return <Inner />;\n}'
        assert "component_defined_in_component" in detect_anti_pattern(code)

    def test_memo_component_not_flagged(self):
        code = 'const Heavy = memo(function Heavy({ items }) {\n  return <Chart data={items} />;\n});'
        assert "component_defined_in_component" not in detect_anti_pattern(code)

    def test_nonprimitive_effect_deps(self):
        code = 'useEffect(() => { load(); }, [{ id, name }]);'
        assert "nonprimitive_effect_deps" in detect_anti_pattern(code)

    def test_primitive_effect_deps_not_flagged(self):
        code = 'useEffect(() => { load(); }, [id, name]);'
        assert "nonprimitive_effect_deps" not in detect_anti_pattern(code)

    def test_conditional_and_zero_render(self):
        code = '{count && <Badge>{count}</Badge>}'
        assert "conditional_and_zero_render" in detect_anti_pattern(code)

    def test_ternary_not_flagged(self):
        code = '{count > 0 ? <Badge>{count}</Badge> : null}'
        assert "conditional_and_zero_render" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            'const user = await getUser(id);\n'
            'const posts = await getPosts(id);\n'
            '{count && <Badge>{count}</Badge>}\n'
        )
        review = review_react_performance_code(code)
        assert "sequential_await_waterfall" in review.anti_patterns
        assert "conditional_and_zero_render" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            'const [user, posts, followers] = await Promise.all([\n'
            '  getUser(id),\n'
            '  getPosts(id),\n'
            '  getFollowers(id),\n'
            ']);\n'
        )
        review = review_react_performance_code(code)
        assert review.area == AREA_WATERFALLS
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_react_performance_code("const x = 1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_react_performance_code("re-render rerender memo usecallback usetransition usedeferredvalue rerender-")
        assert review.area == AREA_RERENDER
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = ReactPerfReview(
            area=AREA_RERENDER,
            anti_patterns=("nonprimitive_effect_deps",),
            idiom="Reduce re-renders with memo, primitive effect deps, derived selectors, and useTransition/useDeferredValue",
        )
        text = format_review(review)
        assert "React Performance Review" in text
        assert "rerender" in text
        assert "nonprimitive_effect_deps" in text
        assert "useTransition" in text

    def test_format_review_no_anti_patterns(self):
        review = ReactPerfReview(area=AREA_BUNDLE, anti_patterns=(), idiom="Reduce bundle size with direct imports and dynamic imports")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_react_performance_patterns_waterfalls_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_waterfalls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_waterfalls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_bundle_size_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_bundle_size_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_bundle_size_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_server_side_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_server_side_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_server_side_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_client_fetching_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_client_fetching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_client_fetching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_rerender_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_rerender_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_rerender_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_rendering_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_rendering_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_rendering_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_js_microperf_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_js_microperf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_js_microperf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_advanced_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_advanced_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_advanced_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_anti_sequential_await_waterfall_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_anti_sequential_await_waterfall_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_anti_sequential_await_waterfall_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_anti_barrel_import_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_anti_barrel_import_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_anti_barrel_import_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_anti_mutable_module_state_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_anti_mutable_module_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_anti_mutable_module_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_anti_component_defined_in_component_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_anti_component_defined_in_component_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_anti_component_defined_in_component_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_anti_nonprimitive_effect_deps_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_anti_nonprimitive_effect_deps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_anti_nonprimitive_effect_deps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_react_performance_patterns_anti_conditional_and_zero_render_decision():
    import capri_runtime.react_performance_patterns as m
    r1 = m.react_performance_patterns_anti_conditional_and_zero_render_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.react_performance_patterns_anti_conditional_and_zero_render_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
