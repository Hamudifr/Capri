import dataclasses

import pytest

from capri_runtime.tinystruct_patterns import (
    AREA_DISPATCHER, AREA_ACTIONS, AREA_ROUTING, AREA_JSON,
    AREA_DATABASE, AREA_HTTP, AREA_MCP, AREA_CONFIG,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    TinystructReview, review_tinystruct_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_DISPATCHER, AREA_ACTIONS, AREA_ROUTING, AREA_JSON,
            AREA_DATABASE, AREA_HTTP, AREA_MCP, AREA_CONFIG,
        }

    def test_dispatcher(self):
        assert classify_pattern_area("dispatcher bin/dispatcher entry point launcher --import --version") == AREA_DISPATCHER

    def test_actions(self):
        assert classify_pattern_area("application abstractapplication @action init() application module") == AREA_ACTIONS

    def test_routing(self):
        assert classify_pattern_area("routing actionregistry path mapping mode disambiguation path segment") == AREA_ROUTING

    def test_json(self):
        assert classify_pattern_area("json builder builders json serialization data component") == AREA_JSON

    def test_database(self):
        assert classify_pattern_area("database abstractdata pojo @table @column xml mapping persistence") == AREA_DATABASE

    def test_http(self):
        assert classify_pattern_area("sse server-sent events file upload urlrequest http handler static files multipart") == AREA_HTTP

    def test_mcp(self):
        assert classify_pattern_area("mcp mcp tool mcp server model context protocol") == AREA_MCP

    def test_config(self):
        assert classify_pattern_area("configuration application.properties settings logging getconfiguration server.port") == AREA_CONFIG

    def test_default_actions(self):
        assert classify_pattern_area("some unrelated topic") == AREA_ACTIONS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_dispatcher_idiom(self):
        assert "dispatcher" in select_idiom(AREA_DISPATCHER)

    def test_json_idiom(self):
        assert "Builder" in select_idiom(AREA_JSON)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_ACTIONS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "external_json_library", "private_action", "hardcoded_main",
            "manual_action_registry", "missing_explicit_mode",
            "comma_separated_imports",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'public class MyService extends AbstractApplication {\n'
            '  @Override\n'
            '  public void init() {\n'
            '    this.setTemplateRequired(false);\n'
            '  }\n'
            '  @Action("greet")\n'
            '  public String greet(String name) {\n'
            '    Builder b = new Builder();\n'
            '    b.put("message", "Hello, " + name);\n'
            '    return b.toString();\n'
            '  }\n'
            '}\n'
        )
        assert detect_anti_pattern(code) == []

    def test_external_json_library(self):
        code = 'import com.google.gson.Gson;\nGson gson = new Gson();'
        assert "external_json_library" in detect_anti_pattern(code)

    def test_native_builder_not_flagged(self):
        code = 'import org.tinystruct.data.component.Builder;\nBuilder b = new Builder();'
        assert "external_json_library" not in detect_anti_pattern(code)

    def test_private_action(self):
        code = '@Action("greet")\nprivate String greet() {\n  return "hi";\n}'
        assert "private_action" in detect_anti_pattern(code)

    def test_public_action_not_flagged(self):
        code = '@Action("greet")\npublic String greet() {\n  return "hi";\n}'
        assert "private_action" not in detect_anti_pattern(code)

    def test_hardcoded_main(self):
        code = 'public static void main(String[] args) {\n  run();\n}'
        assert "hardcoded_main" in detect_anti_pattern(code)

    def test_action_not_flagged(self):
        code = '@Action("greet")\npublic String greet() { return "hi"; }'
        assert "hardcoded_main" not in detect_anti_pattern(code)

    def test_manual_action_registry(self):
        code = 'ActionRegistry registry = new ActionRegistry();\nregistry.registerAction("greet", this::greet);'
        assert "manual_action_registry" in detect_anti_pattern(code)

    def test_annotation_not_flagged(self):
        code = '@Action("greet")\npublic String greet() { return "hi"; }'
        assert "manual_action_registry" not in detect_anti_pattern(code)

    def test_missing_explicit_mode(self):
        code = '@Action("login")\npublic String doLogin() { return "a"; }\n@Action("login")\npublic String doLoginPost() { return "b"; }'
        assert "missing_explicit_mode" in detect_anti_pattern(code)

    def test_explicit_mode_not_flagged(self):
        code = (
            '@Action(value = "login", mode = Mode.HTTP_GET)\n'
            'public String doLogin() { return "a"; }\n'
            '@Action(value = "login", mode = Mode.HTTP_POST)\n'
            'public String doLoginPost() { return "b"; }'
        )
        assert "missing_explicit_mode" not in detect_anti_pattern(code)

    def test_comma_separated_imports(self):
        code = 'bin/dispatcher start --import com.example.A,com.example.B'
        assert "comma_separated_imports" in detect_anti_pattern(code)

    def test_separate_imports_not_flagged(self):
        code = 'bin/dispatcher start --import com.example.A --import com.example.B'
        assert "comma_separated_imports" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            'import com.google.gson.Gson;\n'
            'public static void main(String[] args) {\n'
            '  run();\n'
            '}\n'
            '@Action("greet")\n'
            'private String greet() { return "hi"; }\n'
        )
        review = review_tinystruct_code(code)
        assert "external_json_library" in review.anti_patterns
        assert "hardcoded_main" in review.anti_patterns
        assert "private_action" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            'public class MyService extends AbstractApplication {\n'
            '  @Action("greet")\n'
            '  public String greet(String name) { return "hi"; }\n'
            '}\n'
        )
        review = review_tinystruct_code(code)
        assert review.area == AREA_ACTIONS
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_tinystruct_code('@Action("x") public String x() { return "x"; }')
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_tinystruct_code("json builder builders json serialization data component")
        assert review.area == AREA_JSON
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = TinystructReview(
            area=AREA_DATABASE,
            anti_patterns=("hardcoded_main",),
            idiom="Persist data via AbstractData POJOs mapped with @Table/@Column or XML",
        )
        text = format_review(review)
        assert "Tinystruct Pattern Review" in text
        assert "database" in text
        assert "hardcoded_main" in text
        assert "AbstractData" in text

    def test_format_review_no_anti_patterns(self):
        review = TinystructReview(area=AREA_MCP, anti_patterns=(), idiom="Integrate MCP by extending MCPTool/MCPServer and registering tools")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_tinystruct_patterns_dispatcher_tool_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_dispatcher_tool_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_dispatcher_tool_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_application_actions_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_application_actions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_application_actions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_routing_registry_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_routing_registry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_routing_registry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_json_data_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_json_data_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_json_data_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_database_persistence_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_database_persistence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_database_persistence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_http_features_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_http_features_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_http_features_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_mcp_integration_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_mcp_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_mcp_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_configuration_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_configuration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_configuration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_anti_external_json_library_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_anti_external_json_library_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_anti_external_json_library_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_anti_private_action_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_anti_private_action_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_anti_private_action_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_anti_hardcoded_main_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_anti_hardcoded_main_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_anti_hardcoded_main_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_anti_manual_action_registry_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_anti_manual_action_registry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_anti_manual_action_registry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_anti_missing_explicit_mode_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_anti_missing_explicit_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_anti_missing_explicit_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_anti_comma_separated_imports_decision():
    import capri_runtime.tinystruct_patterns as m
    r1 = m.tinystruct_patterns_anti_comma_separated_imports_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_anti_comma_separated_imports_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
