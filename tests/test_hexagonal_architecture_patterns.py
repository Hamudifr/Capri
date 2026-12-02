"""Tests for the hexagonal architecture patterns runtime module (S434)."""

from capri_runtime.hexagonal_architecture_patterns import (
    AREA_ADAPTERS, AREA_COMPOSITION, AREA_DOMAIN, AREA_INBOUND, AREA_OUTBOUND,
    AREA_TESTING, AREA_USE_CASES, ANTI_PATTERNS, PATTERN_AREAS,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_hexagonal_code, select_idiom,
)

AREAS = {
    AREA_DOMAIN, AREA_USE_CASES, AREA_INBOUND, AREA_OUTBOUND,
    AREA_ADAPTERS, AREA_COMPOSITION, AREA_TESTING,
}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_domain(self):
        assert classify_pattern_area("domain model with business rules") == AREA_DOMAIN

    def test_classify_use_cases(self):
        assert classify_pattern_area("use case orchestration") == AREA_USE_CASES

    def test_classify_inbound_port(self):
        assert classify_pattern_area("inbound port contracts") == AREA_INBOUND

    def test_classify_outbound_port(self):
        assert classify_pattern_area("outbound ports for repositories") == AREA_OUTBOUND

    def test_classify_adapters(self):
        assert classify_pattern_area("inbound and outbound adapters") == AREA_ADAPTERS

    def test_classify_composition(self):
        assert classify_pattern_area("composition root wiring") == AREA_COMPOSITION

    def test_classify_testing(self):
        assert classify_pattern_area("unit testing per boundary") == AREA_TESTING

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_DOMAIN


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_DOMAIN)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_domain_framework_dependency(self):
        code = "import express from 'express'\n\nclass Order { /* domain */ }\n"
        assert "domain_framework_dependency" in detect_anti_pattern(code)

    def test_domain_clean(self):
        code = "class Order:\n    def total(self):\n        return 1\n"
        assert detect_anti_pattern(code) == []

    def test_transport_in_usecase(self):
        code = "class CreateOrderUseCase:\n    def execute(self, req, res):\n        res.json(req.body)\n"
        assert "transport_in_usecase" in detect_anti_pattern(code)

    def test_logic_split_across_layers(self):
        code = "# domain logic\n# adapter logic\ndef validate():\n    pass\n"
        assert "logic_split_across_layers" in detect_anti_pattern(code)

    def test_hidden_service_locator(self):
        code = "class UseCase:\n    def run(self):\n        svc = ServiceLocator.get('db')\n"
        assert "hidden_service_locator" in detect_anti_pattern(code)

    def test_missing_outbound_port(self):
        code = "class OrderUseCase:\n    def save(self):\n        repo = db.query('users')\n"
        assert "missing_outbound_port" in detect_anti_pattern(code)

    def test_port_present_clean(self):
        code = "class OrderUseCase:\n    def __init__(self, repo: IUserRepository):\n        pass\n"
        assert "missing_outbound_port" not in detect_anti_pattern(code)

    def test_e2e_only_testing(self):
        code = "# e2e test\nclass OrderTest:\n    pass\n"
        assert "e2e_only_testing" in detect_anti_pattern(code)


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_hexagonal_code("class Order:\n    def total(self):\n        return 1\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_hexagonal_code("class Order:\n    def total(self):\n        return 1\n")
        try:
            rv.area = AREA_DOMAIN
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_hexagonal_code("import express\n\n# domain entity\nclass Order:\n    pass\n")
        assert "domain_framework_dependency" in rv.anti_patterns

    def test_format_review(self):
        rv = review_hexagonal_code("class Order:\n    def total(self):\n        return 1\n")
        text = format_review(rv)
        assert "Hexagonal Architecture Review" in text
        assert rv.area in text
