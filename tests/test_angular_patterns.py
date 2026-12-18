import dataclasses

import pytest

from capri_runtime.angular_patterns import (
    AREA_PROJECTS, AREA_COMPONENTS, AREA_SIGNALS, AREA_FORMS,
    AREA_DI, AREA_ROUTING, AREA_STYLING, AREA_A11Y,
    AREA_TESTING, AREA_TOOLING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    AngularReview, review_angular_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 10
        assert set(PATTERN_AREAS) == {
            AREA_PROJECTS, AREA_COMPONENTS, AREA_SIGNALS, AREA_FORMS,
            AREA_DI, AREA_ROUTING, AREA_STYLING, AREA_A11Y,
            AREA_TESTING, AREA_TOOLING,
        }

    def test_projects(self):
        assert classify_pattern_area("project ng new scaffold angular cli new create project") == AREA_PROJECTS

    def test_components(self):
        assert classify_pattern_area("component @input @output host element model input @if @for") == AREA_COMPONENTS

    def test_signals(self):
        assert classify_pattern_area("signal computed linkedsignal resource effect untracked reactivity") == AREA_SIGNALS

    def test_forms(self):
        assert classify_pattern_area("form signal form reactive form template-driven formfield form control") == AREA_FORMS

    def test_di(self):
        assert classify_pattern_area("dependency injection inject providedin injectiontoken injection context injector") == AREA_DI

    def test_routing(self):
        assert classify_pattern_area("routing route lazy load router-outlet guard resolver routerlink") == AREA_ROUTING

    def test_styling(self):
        assert classify_pattern_area("styling tailwind animation style css view transition") == AREA_STYLING

    def test_accessibility(self):
        assert classify_pattern_area("accessibility aria angular aria headless accordion listbox") == AREA_A11Y

    def test_testing(self):
        assert classify_pattern_area("testing testbed harness e2e cypress playwright") == AREA_TESTING

    def test_tooling(self):
        assert classify_pattern_area("tooling angular cli mcp server ng build cli tooling generation") == AREA_TOOLING

    def test_default_components(self):
        assert classify_pattern_area("some unrelated topic") == AREA_COMPONENTS

    def test_signal_form_not_signals(self):
        # "signal form" is a forms concept; must classify under forms
        assert classify_pattern_area("signal form") == AREA_FORMS

    def test_html_input_not_components(self):
        # a bare <input> HTML tag must not match the components "input" signal
        assert classify_pattern_area("<input [formField] />") == AREA_FORMS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_projects_idiom(self):
        assert "Angular" in select_idiom(AREA_PROJECTS)

    def test_signals_idiom(self):
        assert "signal" in select_idiom(AREA_SIGNALS).lower()

    def test_forms_idiom(self):
        assert "signal form" in select_idiom(AREA_FORMS).lower()

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_COMPONENTS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "null_signal_field", "field_state_no_call", "older_form_api",
            "html_attr_on_formfield", "inject_outside_context",
            "effect_for_derived", "parent_index_in_for",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "const v = signal('');\nconst total = computed(() => a() + b());\n"
        assert detect_anti_pattern(code) == []

    def test_null_signal_field(self):
        code = "const f = signal(null);\n"
        assert "null_signal_field" in detect_anti_pattern(code)

    def test_empty_string_signal_not_flagged(self):
        code = "const f = signal('');\n"
        assert "null_signal_field" not in detect_anti_pattern(code)

    def test_field_state_no_call(self):
        code = "const valid = form.email.valid;\n"
        assert "field_state_no_call" in detect_anti_pattern(code)

    def test_older_form_api(self):
        code = "const g = this.fb.group({});\n"
        assert "older_form_api" in detect_anti_pattern(code)

    def test_html_attr_on_formfield(self):
        code = '<input [formField] min="1" />\n'
        assert "html_attr_on_formfield" in detect_anti_pattern(code)

    def test_inject_outside_context(self):
        code = "const svc = inject(Service);\n"
        assert "inject_outside_context" in detect_anti_pattern(code)

    def test_effect_for_derived(self):
        code = "effect(() => { return a() + b(); });\n"
        assert "effect_for_derived" in detect_anti_pattern(code)

    def test_parent_index_in_for(self):
        code = "@for (item of items; let i = $index) { {$parent.$index} }\n"
        assert "parent_index_in_for" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "const f = signal(null);\n"
            "const valid = form.email.valid;\n"
            "const g = this.fb.group({});\n"
            "<input [formField] min=\"1\" />\n"
            "const svc = inject(Service);\n"
            "effect(() => { return a + b; });\n"
            "@for (item of items; let i = $index) { {$parent.$index} }\n"
        )
        review = review_angular_code(code)
        assert review.area == AREA_COMPONENTS
        assert "null_signal_field" in review.anti_patterns
        assert "parent_index_in_for" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "const v = signal('');\nconst total = computed(() => a() + b());\n"
        review = review_angular_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_angular_code("const x = signal(0);")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_angular_code("dependency injection inject providedin injectiontoken")
        assert review.area == AREA_DI
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = AngularReview(
            area=AREA_SIGNALS,
            anti_patterns=("effect_for_derived",),
            idiom="Use computed for derived state",
        )
        text = format_review(review)
        assert "Angular Pattern Review" in text
        assert "reactivity_signals" in text
        assert "effect_for_derived" in text
        assert "Use computed" in text

    def test_format_review_no_anti_patterns(self):
        review = AngularReview(area=AREA_COMPONENTS, anti_patterns=(), idiom="signal-based inputs")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_angular_projects_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_projects_decision(True)["latest_cli"] is True
    assert m.angular_projects_decision(False)["latest_cli"] is False


def test_angular_components_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_components_decision(True)["signal_io"] is True
    assert m.angular_components_decision(False)["signal_io"] is False


def test_angular_reactivity_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_reactivity_decision(True)["signal_computed"] is True
    assert m.angular_reactivity_decision(False)["signal_computed"] is False


def test_angular_forms_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_forms_decision(True)["signal_forms"] is True
    assert m.angular_forms_decision(False)["signal_forms"] is False


def test_angular_di_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_di_decision(True)["in_context"] is True
    assert m.angular_di_decision(False)["in_context"] is False


def test_angular_routing_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_routing_decision(True)["lazy_routes"] is True
    assert m.angular_routing_decision(False)["lazy_routes"] is False


def test_angular_styling_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_styling_decision(True)["encapsulated"] is True
    assert m.angular_styling_decision(False)["encapsulated"] is False


def test_angular_a11y_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_a11y_decision(True)["accessible"] is True
    assert m.angular_a11y_decision(False)["accessible"] is False


def test_angular_testing_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_testing_decision(True)["testbed"] is True
    assert m.angular_testing_decision(False)["testbed"] is False


def test_angular_tooling_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_tooling_decision(True)["cli_verified"] is True
    assert m.angular_tooling_decision(False)["cli_verified"] is False


def test_angular_anti_null_signal_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_anti_null_signal_decision(True)["clean"] is True
    assert m.angular_anti_null_signal_decision(False)["clean"] is False


def test_angular_anti_parent_index_for_decision():
    import capri_runtime.angular_patterns as m
    assert m.angular_anti_parent_index_for_decision(True)["clean"] is True
    assert m.angular_anti_parent_index_for_decision(False)["clean"] is False
