"""Tests for the flask patterns core (S817)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.flask_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.flask_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.flask_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.flask_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.flask_patterns import detect_anti_pattern
    cases = {
        "route_without_method": ("the app defines a route missing a method for POST", "the app defines a route with a method set"),
        "blueprint_without_url_prefix": ("the app registers a blueprint without a url_prefix", "the app registers a blueprint with a url_prefix set"),
        "global_mutable_state": ("the app keeps mutable state in module globals across requests", "the app keeps state in app context per request"),
        "template_autoescape_off": ("the app ships template autoescape disabled in production", "the app keeps autoescape enabled in templates"),
        "missing_error_handler": ("the app is deployed app without an error handler", "the app has an error handler registered for failures"),
        "unvalidated_request_data": ("the view uses request data used without validation", "the view ensures request data validated before use"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_flask_routing_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_blueprints_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_blueprints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_blueprints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_request_response_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_request_response_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_request_response_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_templating_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_templating_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_templating_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_app_context_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_app_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_app_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_config_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_extensions_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_extensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_extensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_anti_route_without_method_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_anti_route_without_method_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_anti_route_without_method_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_anti_blueprint_without_url_prefix_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_anti_blueprint_without_url_prefix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_anti_blueprint_without_url_prefix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_anti_global_mutable_state_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_anti_global_mutable_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_anti_global_mutable_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_anti_template_autoescape_off_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_anti_template_autoescape_off_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_anti_template_autoescape_off_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_anti_missing_error_handler_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_anti_missing_error_handler_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_anti_missing_error_handler_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_flask_anti_unvalidated_request_data_decision():
    import capri_runtime.flask_patterns as m
    r1 = m.flask_anti_unvalidated_request_data_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.flask_anti_unvalidated_request_data_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.flask_patterns import plan_app, format_plan, PATTERN_AREAS
    plan = plan_app("a web app", method="post", blueprint="api", request="json", template="base", config="env", extension="db")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Flask App Plan" in format_plan(plan)
