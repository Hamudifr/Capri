import dataclasses

import pytest

from capri_runtime.compose_multiplatform_patterns import (
    AREA_STATE, AREA_NAVIGATION, AREA_COMPOSABLE_DESIGN,
    AREA_PLATFORM, AREA_PERFORMANCE, AREA_THEMING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    ComposeReview, review_compose_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 6
        assert set(PATTERN_AREAS) == {
            AREA_STATE, AREA_NAVIGATION, AREA_COMPOSABLE_DESIGN,
            AREA_PLATFORM, AREA_PERFORMANCE, AREA_THEMING,
        }

    def test_state(self):
        assert classify_pattern_area("state management stateflow state viewmodel event sink mutablestateflow collectasstatewithlifecycle") == AREA_STATE

    def test_navigation(self):
        assert classify_pattern_area("navigation navhost route composable route navcontroller dialog route bottom sheet") == AREA_NAVIGATION

    def test_composable_design(self):
        assert classify_pattern_area("composable design slot-based slot api modifier ordering modifier reusable composable") == AREA_COMPOSABLE_DESIGN

    def test_platform(self):
        assert classify_pattern_area("platform-specific ui platform ui expect/actual expect actual platform composable platformstatusbar") == AREA_PLATFORM

    def test_performance(self):
        assert classify_pattern_area("performance recomposition stable types stable type key() lazy list derivedstateof skippable recomposition") == AREA_PERFORMANCE

    def test_theming(self):
        assert classify_pattern_area("theming dynamic theming dynamic color color scheme material 3 materialtheme") == AREA_THEMING

    def test_default_state(self):
        assert classify_pattern_area("some unrelated topic") == AREA_STATE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_state_idiom(self):
        assert "StateFlow" in select_idiom(AREA_STATE)

    def test_navigation_idiom(self):
        assert "NavHost" in select_idiom(AREA_NAVIGATION)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_STATE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "mutable_state_in_viewmodel", "navcontroller_passed_into_composable",
            "heavy_computation_in_composable", "launchedeffect_unit_substitute",
            "unstable_objects_in_parameters",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            '@Composable\n'
            'fun ItemListScreen(viewModel: ItemListViewModel = koinViewModel()) {\n'
            '  val state by viewModel.state.collectAsStateWithLifecycle()\n'
            '  ItemListContent(state = state, onEvent = viewModel::onEvent)\n'
            '}\n'
            '@Composable\n'
            'private fun ItemListContent(state: ItemListState, onEvent: (ItemListEvent) -> Unit) {\n'
            '  LazyColumn {\n'
            '    items(items = state.items, key = { it.id }) { item -> ItemRow(item = item) }\n'
            '  }\n'
            '}\n'
            '@Immutable\n'
            'data class ItemUiModel(val id: String, val title: String)\n'
        )
        assert detect_anti_pattern(code) == []

    def test_mutable_state_in_viewmodel(self):
        code = 'class ItemListViewModel : ViewModel() {\n  val state = mutableStateOf(ItemListState())\n}'
        assert "mutable_state_in_viewmodel" in detect_anti_pattern(code)

    def test_stateflow_not_flagged(self):
        code = 'class ItemListViewModel : ViewModel() {\n  private val _state = MutableStateFlow(ItemListState())\n  val state: StateFlow<ItemListState> = _state.asStateFlow()\n}'
        assert "mutable_state_in_viewmodel" not in detect_anti_pattern(code)

    def test_navcontroller_passed_into_composable(self):
        code = '@Composable\nfun DetailScreen(navController: NavController) {\n  Button(onClick = { navController.navigate(HomeRoute) }) { Text("Home") }\n}'
        assert "navcontroller_passed_into_composable" in detect_anti_pattern(code)

    def test_callback_navigation_not_flagged(self):
        code = '@Composable\nfun HomeScreen(onNavigate: (String) -> Unit) {\n  Button(onClick = { onNavigate("detail") }) { Text("Detail") }\n}'
        assert "navcontroller_passed_into_composable" not in detect_anti_pattern(code)

    def test_heavy_computation_in_composable(self):
        code = '@Composable\nfun ItemList(items: List<Item>) {\n  items.filter { it.isActive }.forEach { ActiveItem(it) }\n}'
        assert "heavy_computation_in_composable" in detect_anti_pattern(code)

    def test_remember_not_flagged(self):
        code = '@Composable\nfun ItemList(items: List<Item>) {\n  val active = remember(items) { items.filter { it.isActive } }\n  active.forEach { item -> key(item.id) { ActiveItem(item) } }\n}'
        assert "heavy_computation_in_composable" not in detect_anti_pattern(code)

    def test_launchedeffect_unit_substitute(self):
        code = '@Composable\nfun MyScreen() {\n  LaunchedEffect(Unit) { loadData() }\n}'
        assert "launchedeffect_unit_substitute" in detect_anti_pattern(code)

    def test_viewmodel_init_not_flagged(self):
        code = 'class MyViewModel : ViewModel() {\n  init { loadData() }\n}\n@Composable\nfun MyScreen() {\n  LaunchedEffect(Unit) { viewModel.load() }\n}'
        assert "launchedeffect_unit_substitute" not in detect_anti_pattern(code)

    def test_unstable_objects_in_parameters(self):
        code = '@Composable\nfun ActiveItem(item: Item, tags: List<String> = listOf("default")) {\n  Row { Text("x") }\n}'
        assert "unstable_objects_in_parameters" in detect_anti_pattern(code)

    def test_stable_model_not_flagged(self):
        code = '@Immutable\ndata class ItemUiModel(val id: String, val title: String)\n@Composable\nfun ActiveItem(model: ItemUiModel, onClick: () -> Unit = {}) { Text(model.title) }'
        assert "unstable_objects_in_parameters" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            '@Composable\n'
            'fun DetailScreen(navController: NavController) {\n'
            '  val items = repository.all()\n'
            '  items.filter { it.isActive }.forEach { ActiveItem(it) }\n'
            '}\n'
        )
        review = review_compose_code(code)
        assert "navcontroller_passed_into_composable" in review.anti_patterns
        assert "heavy_computation_in_composable" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            '@Composable\n'
            'fun ItemListScreen(viewModel: ItemListViewModel = koinViewModel()) {\n'
            '  val state by viewModel.state.collectAsStateWithLifecycle()\n'
            '  ItemListContent(state = state, onEvent = viewModel::onEvent)\n'
            '}\n'
        )
        review = review_compose_code(code)
        assert review.area == AREA_STATE
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_compose_code("@Composable fun X() {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_compose_code("navigation navhost route composable route navcontroller dialog route bottom sheet")
        assert review.area == AREA_NAVIGATION
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = ComposeReview(
            area=AREA_PERFORMANCE,
            anti_patterns=("heavy_computation_in_composable",),
            idiom="Mark stable types, key lazy items, and defer reads with derivedStateOf",
        )
        text = format_review(review)
        assert "Compose Pattern Review" in text
        assert "performance" in text
        assert "heavy_computation_in_composable" in text
        assert "derivedStateOf" in text

    def test_format_review_no_anti_patterns(self):
        review = ComposeReview(area=AREA_THEMING, anti_patterns=(), idiom="Provide a MaterialTheme with dynamic or static color schemes")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_compose_multiplatform_patterns_state_management_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_state_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_state_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_navigation_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_navigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_navigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_composable_design_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_composable_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_composable_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_platform_specific_ui_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_platform_specific_ui_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_platform_specific_ui_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_performance_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_theming_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_theming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_theming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_anti_mutable_state_in_viewmodel_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_anti_mutable_state_in_viewmodel_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_anti_mutable_state_in_viewmodel_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_anti_navcontroller_passed_into_composable_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_anti_navcontroller_passed_into_composable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_anti_navcontroller_passed_into_composable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_anti_heavy_computation_in_composable_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_anti_heavy_computation_in_composable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_anti_heavy_computation_in_composable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_anti_launchedeffect_unit_substitute_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_anti_launchedeffect_unit_substitute_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_anti_launchedeffect_unit_substitute_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_anti_unstable_objects_in_parameters_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_anti_unstable_objects_in_parameters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_anti_unstable_objects_in_parameters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compose_multiplatform_patterns_area_classify_decision():
    import capri_runtime.compose_multiplatform_patterns as m
    r1 = m.compose_multiplatform_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compose_multiplatform_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
