"""Tests for the MCP server patterns runtime module (S433)."""

from capri_runtime.mcp_server_patterns import (
    AREA_ERRORS, AREA_PROMPTS, AREA_RESOURCES, AREA_TOOLS, AREA_TRANSPORT,
    AREA_VALIDATION, ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area,
    detect_anti_pattern, format_review, review_mcp_server_code, select_idiom,
)

AREAS = {AREA_TOOLS, AREA_RESOURCES, AREA_PROMPTS, AREA_TRANSPORT, AREA_VALIDATION, AREA_ERRORS}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_tools(self):
        assert classify_pattern_area("registering tools the model invokes") == AREA_TOOLS

    def test_classify_resources(self):
        assert classify_pattern_area("read-only resources fetched by the model") == AREA_RESOURCES

    def test_classify_prompts(self):
        assert classify_pattern_area("reusable parameterised prompt templates") == AREA_PROMPTS

    def test_classify_transport(self):
        assert classify_pattern_area("stdio vs Streamable HTTP transport") == AREA_TRANSPORT

    def test_classify_validation(self):
        assert classify_pattern_area("Zod input schemas validation") == AREA_VALIDATION

    def test_classify_errors(self):
        assert classify_pattern_area("structured error responses") == AREA_ERRORS

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_TOOLS


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_TOOLS)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_missing_input_schema(self):
        code = "server.tool('greet', (args, ctx) => { return { text: 'hi' }; })\n"
        assert "missing_input_schema" in detect_anti_pattern(code)

    def test_schema_present_clean(self):
        code = "server.registerTool('greet', { inputSchema: { name: z.string() }, handler: h })\n"
        assert "missing_input_schema" not in detect_anti_pattern(code)

    def test_raw_stack_traces(self):
        code = "server.tool('greet', (args, ctx) => { console.error(err.stack); })\n"
        assert "raw_stack_traces" in detect_anti_pattern(code)

    def test_non_idempotent_tools(self):
        code = "server.tool('create_order', (args, ctx) => { return charge(args.id); })\n"
        assert "non_idempotent_tools" in detect_anti_pattern(code)

    def test_unpinned_sdk_version(self):
        code = "const sdk = require('@modelcontextprotocol/sdk@^1.0.0')\n"
        assert "unpinned_sdk_version" in detect_anti_pattern(code)

    def test_pinned_sdk_clean(self):
        code = "const sdk = require('@modelcontextprotocol/sdk@1.2.3')\n"
        assert "unpinned_sdk_version" not in detect_anti_pattern(code)

    def test_transport_coupled_logic(self):
        code = "server.tool('x', (a, ctx) => { if (stdio) { return run() } })\n"
        assert "transport_coupled_logic" in detect_anti_pattern(code)

    def test_missing_rate_cost_docs(self):
        code = "server.tool('fetch', (a, ctx) => { return fetch(url); })\n"
        assert "missing_rate_cost_docs" in detect_anti_pattern(code)

    def test_clean_code_no_anti(self):
        code = "server.registerTool('greet', { description: 'x', inputSchema: { name: z.string() }, handler: h })\n"
        assert detect_anti_pattern(code) == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_mcp_server_code("server.tool('x', (a, ctx) => { return 1; })\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_mcp_server_code("server.tool('x', (a, ctx) => { return 1; })\n")
        try:
            rv.area = AREA_TOOLS
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_mcp_server_code("server.tool('x', (a, ctx) => { return fetch(url); })\n")
        assert "missing_input_schema" in rv.anti_patterns

    def test_format_review(self):
        rv = review_mcp_server_code("server.tool('x', (a, ctx) => { return 1; })\n")
        text = format_review(rv)
        assert "MCP Server Pattern Review" in text
        assert rv.area in text


def test_mcp_server_patterns_tools_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_tools_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_tools_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_resources_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_resources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_resources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_prompts_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_prompts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_prompts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_transport_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_transport_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_transport_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_validation_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_errors_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_anti_missing_input_schema_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_anti_missing_input_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_anti_missing_input_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_anti_raw_stack_traces_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_anti_raw_stack_traces_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_anti_raw_stack_traces_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_anti_non_idempotent_tools_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_anti_non_idempotent_tools_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_anti_non_idempotent_tools_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_anti_unpinned_sdk_version_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_anti_unpinned_sdk_version_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_anti_unpinned_sdk_version_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_anti_transport_coupled_logic_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_anti_transport_coupled_logic_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_anti_transport_coupled_logic_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mcp_server_patterns_anti_missing_rate_cost_docs_decision():
    import capri_runtime.mcp_server_patterns as m
    r1 = m.mcp_server_patterns_anti_missing_rate_cost_docs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mcp_server_patterns_anti_missing_rate_cost_docs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
