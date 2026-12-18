"""Tests for mcp_server_patterns_patterns."""

import pytest

from capri_runtime import mcp_server_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_TOOLS, m.AREA_RESOURCES, m.AREA_PROMPTS,
        m.AREA_VALIDATION, m.AREA_TRANSPORT, m.AREA_ERRORS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TOOLS", "AREA_RESOURCES", "AREA_PROMPTS",
        "AREA_VALIDATION", "AREA_TRANSPORT", "AREA_ERRORS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Tools define tools with schema-first input schemas and return shapes.') == m.AREA_TOOLS
    assert m.classify_pattern_area('Resources serve data resources with URIs and schemas.') == m.AREA_RESOURCES
    assert m.classify_pattern_area('Prompts define prompt templates for model interaction.') == m.AREA_PROMPTS
    assert m.classify_pattern_area('Validation validates inputs and outputs with Zod schemas.') == m.AREA_VALIDATION
    assert m.classify_pattern_area('Transport chooses between stdio and Streamable HTTP transport.') == m.AREA_TRANSPORT
    assert m.classify_pattern_area('Error handling returns structured errors and prefers idempotent tools.') == m.AREA_ERRORS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_TOOLS) == m.IDIOMS[m.AREA_TOOLS]
    assert m.select_idiom(m.AREA_RESOURCES) == m.IDIOMS[m.AREA_RESOURCES]
    assert m.select_idiom(m.AREA_PROMPTS) == m.IDIOMS[m.AREA_PROMPTS]
    assert m.select_idiom(m.AREA_VALIDATION) == m.IDIOMS[m.AREA_VALIDATION]
    assert m.select_idiom(m.AREA_TRANSPORT) == m.IDIOMS[m.AREA_TRANSPORT]
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('tools defined without input schemas or parameter documentation', ['no_schema'])),
        (('raw stack traces returned in tool error responses', ['raw_errors'])),
        (('tool inputs validated without zod schemas', ['no_validation'])),
        (('non-idempotent tools that cause problems on retry', ['non_idempotent'])),
        (('transport selected without considering stdio or streamable http', ['wrong_transport'])),
        (('rate limits and costs not documented in tool descriptions', ['no_rate_docs'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('MCP servers define tools with schema-first input and return shapes, serve resources with URIs, define prompt templates, validate with Zod, choose stdio or Streamable HTTP transport, and return structured errors.') == []


def test_review_is_frozen_dataclass():
    review = m.review_mcp_server_patterns_code('MCP servers define tools with schema-first input and return shapes, serve resources with URIs, define prompt templates, validate with Zod, choose stdio or Streamable HTTP transport, and return structured errors.')
    assert review.area == m.classify_pattern_area('MCP servers define tools with schema-first input and return shapes, serve resources with URIs, define prompt templates, validate with Zod, choose stdio or Streamable HTTP transport, and return structured errors.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_mcp_server_patterns_code('MCP servers define tools with schema-first input and return shapes, serve resources with URIs, define prompt templates, validate with Zod, choose stdio or Streamable HTTP transport, and return structured errors.')
    out = m.format_review(review)
    assert "# MCP Server Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['tools defined without input schemas or parameter documentation', 'raw stack traces returned in tool error responses', 'tool inputs validated without zod schemas', 'non-idempotent tools that cause problems on retry', 'transport selected without considering stdio or streamable http', 'rate limits and costs not documented in tool descriptions'])
    review = m.review_mcp_server_patterns_code(code)
    assert set(review.anti_patterns) == {'wrong_transport', 'no_rate_docs', 'no_validation', 'non_idempotent', 'no_schema', 'raw_errors'}


def test_mcp_server_patterns_patterns_tools_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_tools_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_tools_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_resources_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_resources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_resources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_prompts_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_prompts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_prompts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_zod_validation_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_zod_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_zod_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_transport_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_transport_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_transport_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_error_handling_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_anti_no_schema_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_anti_no_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_anti_no_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_anti_raw_errors_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_anti_raw_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_anti_raw_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_anti_no_validation_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_anti_no_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_anti_no_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_anti_non_idempotent_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_anti_non_idempotent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_anti_non_idempotent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_anti_wrong_transport_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_anti_wrong_transport_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_anti_wrong_transport_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_patterns_anti_no_rate_docs_decision():
    import capri_runtime.mcp_server_patterns_patterns as m
    r1 = m.mcp_server_patterns_patterns_anti_no_rate_docs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_patterns_anti_no_rate_docs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
