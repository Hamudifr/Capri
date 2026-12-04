import dataclasses

import pytest

from capri_runtime.kotlin_coroutines_flows_patterns import (
    AREA_CONCURRENCY, AREA_FLOW, AREA_DISPATCHERS, AREA_CANCELLATION, AREA_TESTING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    CoroutineReview, review_coroutine_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 5
        assert set(PATTERN_AREAS) == {
            AREA_CONCURRENCY, AREA_FLOW, AREA_DISPATCHERS,
            AREA_CANCELLATION, AREA_TESTING,
        }

    def test_concurrency(self):
        assert classify_pattern_area("structured concurrency scope hierarchy coroutinescope async supervisorscope scoped launch") == AREA_CONCURRENCY

    def test_flow(self):
        assert classify_pattern_area("flow stateflow sharedflow flow operator combine statein reactive stream") == AREA_FLOW

    def test_dispatchers(self):
        assert classify_pattern_area("dispatcher dispatchers.default dispatchers.io dispatchers.main withcontext") == AREA_DISPATCHERS

    def test_cancellation(self):
        assert classify_pattern_area("cancellation ensureactive cooperative cancellation try/finally cleanup") == AREA_CANCELLATION

    def test_testing(self):
        assert classify_pattern_area("testing runtest turbine testdispatcher faking flow test coroutine") == AREA_TESTING

    def test_default_flow(self):
        assert classify_pattern_area("some unrelated topic") == AREA_FLOW


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_concurrency_idiom(self):
        assert "structured concurrency" in select_idiom(AREA_CONCURRENCY)

    def test_testing_idiom(self):
        assert "Turbine" in select_idiom(AREA_TESTING)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_FLOW]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "globalscope_usage", "collect_in_init_without_scope",
            "mutable_stateflow_mutable_collections", "catching_cancellation_exception",
            "flowon_main_collect", "flow_in_composable_without_remember",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'viewModelScope.launch {\n'
            '  try {\n'
            '    _state.update { it.copy(isLoading = true) }\n'
            '    val data = repository.fetch()\n'
            '    _state.update { it.copy(data = data) }\n'
            '  } finally {\n'
            '    _state.update { it.copy(isLoading = false) }\n'
            '  }\n'
            '}\n'
        )
        assert detect_anti_pattern(code) == []

    def test_globalscope_usage(self):
        code = 'GlobalScope.launch { fetchData() }'
        assert "globalscope_usage" in detect_anti_pattern(code)

    def test_scoped_launch_not_flagged(self):
        code = 'viewModelScope.launch { fetchData() }'
        assert "globalscope_usage" not in detect_anti_pattern(code)

    def test_collect_in_init_without_scope(self):
        code = 'init {\n  itemFlow.collect { emit(it) }\n}'
        assert "collect_in_init_without_scope" in detect_anti_pattern(code)

    def test_collect_in_scope_not_flagged(self):
        code = 'init {\n  viewModelScope.launch { itemFlow.collect { emit(it) } }\n}'
        assert "collect_in_init_without_scope" not in detect_anti_pattern(code)

    def test_mutable_stateflow_mutable_collections(self):
        code = 'val _state = MutableStateFlow(mutableListOf())\n_state.value.add(item)'
        assert "mutable_stateflow_mutable_collections" in detect_anti_pattern(code)

    def test_immutable_update_not_flagged(self):
        code = 'val _state = MutableStateFlow(ListState())\n_state.update { it.copy(items = it.items + newItem) }'
        assert "mutable_stateflow_mutable_collections" not in detect_anti_pattern(code)

    def test_catching_cancellation_exception(self):
        code = 'try { work() } catch (e: CancellationException) { }'
        assert "catching_cancellation_exception" in detect_anti_pattern(code)

    def test_other_exception_not_flagged(self):
        code = 'try { work() } catch (e: IOException) { handle(e) }'
        assert "catching_cancellation_exception" not in detect_anti_pattern(code)

    def test_flowon_main_collect(self):
        code = 'data.flowOn(Dispatchers.Main)'
        assert "flowon_main_collect" in detect_anti_pattern(code)

    def test_flowon_io_not_flagged(self):
        code = 'data.flowOn(Dispatchers.IO)'
        assert "flowon_main_collect" not in detect_anti_pattern(code)

    def test_flow_in_composable_without_remember(self):
        code = '@Composable\nfun MyScreen() {\n  val data = flow { emit(1) }\n}'
        assert "flow_in_composable_without_remember" in detect_anti_pattern(code)

    def test_flow_with_remember_not_flagged(self):
        code = '@Composable\nfun MyScreen() {\n  val data = remember { flow { emit(1) } }\n}'
        assert "flow_in_composable_without_remember" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            'GlobalScope.launch { fetchData() }\n'
            'init {\n'
            '  itemFlow.collect { emit(it) }\n'
            '}\n'
            'try { work() } catch (e: CancellationException) { }\n'
        )
        review = review_coroutine_code(code)
        assert "globalscope_usage" in review.anti_patterns
        assert "collect_in_init_without_scope" in review.anti_patterns
        assert "catching_cancellation_exception" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            'viewModelScope.launch {\n'
            '  try {\n'
            '    _state.update { it.copy(isLoading = true) }\n'
            '  } finally {\n'
            '    _state.update { it.copy(isLoading = false) }\n'
            '  }\n'
            '}\n'
        )
        review = review_coroutine_code(code)
        assert review.area == AREA_CONCURRENCY
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_coroutine_code("viewModelScope.launch { }")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_coroutine_code("dispatchers.default dispatchers.io dispatchers.main withcontext")
        assert review.area == AREA_DISPATCHERS
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = CoroutineReview(
            area=AREA_CANCELLATION,
            anti_patterns=("catching_cancellation_exception",),
            idiom="Check ensureActive() in loops and clean up in try/finally",
        )
        text = format_review(review)
        assert "Coroutines & Flow Review" in text
        assert "cancellation" in text
        assert "catching_cancellation_exception" in text
        assert "ensureActive" in text

    def test_format_review_no_anti_patterns(self):
        review = CoroutineReview(area=AREA_TESTING, anti_patterns=(), idiom="Test coroutines and Flows with runTest, Turbine, and TestDispatcher")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_kotlin_coroutines_flows_patterns_structured_concurrency_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_structured_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_structured_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_flow_patterns_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_flow_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_flow_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_dispatchers_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_dispatchers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_dispatchers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_cancellation_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_cancellation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_cancellation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_testing_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_anti_globalscope_usage_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_anti_globalscope_usage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_anti_globalscope_usage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_anti_collect_in_init_without_scope_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_anti_collect_in_init_without_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_anti_collect_in_init_without_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_anti_mutable_stateflow_mutable_collections_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_anti_mutable_stateflow_mutable_collections_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_anti_mutable_stateflow_mutable_collections_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_anti_catching_cancellation_exception_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_anti_catching_cancellation_exception_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_anti_catching_cancellation_exception_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_anti_flowon_main_collect_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_anti_flowon_main_collect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_anti_flowon_main_collect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_anti_flow_in_composable_without_remember_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_anti_flow_in_composable_without_remember_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_anti_flow_in_composable_without_remember_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_coroutines_flows_patterns_area_classify_decision():
    import capri_runtime.kotlin_coroutines_flows_patterns as m
    r1 = m.kotlin_coroutines_flows_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_coroutines_flows_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
