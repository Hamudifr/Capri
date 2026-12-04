"""Tests for the Swift protocol-DI testing patterns runtime module (S438)."""

from capri_runtime.swift_protocol_di_testing_patterns import (
    AREA_DEFAULT_IMPL, AREA_ERROR_SIM, AREA_INJECTION, AREA_MOCKS,
    AREA_PROTOCOL, AREA_SENDABLE, ANTI_PATTERNS, PATTERN_AREAS,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_swift_protocol_di_code, select_idiom,
)

AREAS = {AREA_PROTOCOL, AREA_DEFAULT_IMPL, AREA_MOCKS, AREA_INJECTION, AREA_SENDABLE, AREA_ERROR_SIM}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_protocol(self):
        assert classify_pattern_area("focused protocol design") == AREA_PROTOCOL

    def test_classify_default_impl(self):
        assert classify_pattern_area("default production implementation") == AREA_DEFAULT_IMPL

    def test_classify_mocks(self):
        assert classify_pattern_area("mock implementation for tests") == AREA_MOCKS

    def test_classify_injection(self):
        assert classify_pattern_area("dependency injection default parameters") == AREA_INJECTION

    def test_classify_sendable(self):
        assert classify_pattern_area("sendable actor concurrency") == AREA_SENDABLE

    def test_classify_error_sim(self):
        assert classify_pattern_area("error simulation in mocks") == AREA_ERROR_SIM

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_PROTOCOL


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_PROTOCOL)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_god_protocol(self):
        code = "protocol Storage: Sendable {\n    func a()\n    func b()\n    func c()\n    func d()\n    func e()\n}\n"
        assert "god_protocol" in detect_anti_pattern(code)

    def test_small_protocol_clean(self):
        code = "protocol FileAccessor: Sendable {\n    func read()\n}\n"
        assert "god_protocol" not in detect_anti_pattern(code)

    def test_mock_internal_types(self):
        assert "mock_internal_types" in detect_anti_pattern("class MockManager: Sendable {\n    # no external network\n}\n")

    def test_debug_conditionals(self):
        assert "debug_conditionals" in detect_anti_pattern("#if DEBUG\n    protocol X {}\n#endif\n")

    def test_missing_sendable(self):
        assert "missing_sendable" in detect_anti_pattern("actor Sync {\n    protocol P {}\n}\n")

    def test_sendable_present_clean(self):
        assert "missing_sendable" not in detect_anti_pattern("protocol P: Sendable {}\nactor Sync {}\n")

    def test_over_engineering_protocols(self):
        code = "protocol Foo: Sendable {\n    func x()\n}\nstruct Bar: Foo {}\n"
        assert "over_engineering_protocols" in detect_anti_pattern(code)

    def test_clean_code_no_anti(self):
        code = "protocol FileAccessor: Sendable {\n    func read()\n}\n"
        assert detect_anti_pattern(code) == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_swift_protocol_di_code("protocol FileAccessor: Sendable {\n    func read()\n}\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_swift_protocol_di_code("protocol FileAccessor: Sendable {\n    func read()\n}\n")
        try:
            rv.area = AREA_PROTOCOL
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_swift_protocol_di_code("#if DEBUG\n    protocol X {}\n#endif\n")
        assert "debug_conditionals" in rv.anti_patterns

    def test_format_review(self):
        rv = review_swift_protocol_di_code("protocol FileAccessor: Sendable {\n    func read()\n}\n")
        text = format_review(rv)
        assert "Swift Protocol-DI Testing Review" in text
        assert rv.area in text


def test_swift_protocol_di_testing_patterns_protocol_design_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_protocol_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_protocol_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_default_implementations_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_default_implementations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_default_implementations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_mock_implementations_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_mock_implementations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_mock_implementations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_dependency_injection_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_sendable_concurrency_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_sendable_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_sendable_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_error_simulation_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_error_simulation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_error_simulation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_anti_god_protocol_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_anti_god_protocol_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_anti_god_protocol_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_anti_mock_internal_types_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_anti_mock_internal_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_anti_mock_internal_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_anti_debug_conditionals_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_anti_debug_conditionals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_anti_debug_conditionals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_anti_missing_sendable_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_anti_missing_sendable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_anti_missing_sendable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_anti_over_engineering_protocols_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_anti_over_engineering_protocols_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_anti_over_engineering_protocols_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_protocol_di_testing_patterns_area_classify_decision():
    import capri_runtime.swift_protocol_di_testing_patterns as m
    r1 = m.swift_protocol_di_testing_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_protocol_di_testing_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
