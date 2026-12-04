"""Tests for the test collaboration governance runtime module (S440)."""

from capri_runtime.test_collaboration_patterns import (
    AREA_BUG_REGRESSION, AREA_CONTRACT, AREA_DESIGN, AREA_EVIDENCE,
    AREA_INVENTORY, AREA_TESTID, ANTI_PATTERNS, PATTERN_AREAS,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_test_collaboration_code, select_idiom,
)

AREAS = {AREA_INVENTORY, AREA_TESTID, AREA_BUG_REGRESSION, AREA_CONTRACT, AREA_EVIDENCE, AREA_DESIGN}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_inventory(self):
        assert classify_pattern_area("test inventory gap analysis") == AREA_INVENTORY

    def test_classify_testid(self):
        assert classify_pattern_area("test-id registry requirement") == AREA_TESTID

    def test_classify_bug_regression(self):
        assert classify_pattern_area("bug fix regression protection") == AREA_BUG_REGRESSION

    def test_classify_contract(self):
        assert classify_pattern_area("contract testing cross-boundary") == AREA_CONTRACT

    def test_classify_evidence(self):
        assert classify_pattern_area("verification evidence review") == AREA_EVIDENCE

    def test_classify_design(self):
        assert classify_pattern_area("test design invariant assertions") == AREA_DESIGN

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_INVENTORY


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_INVENTORY)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_mirror_every_test(self):
        assert "mirror_every_test" in detect_anti_pattern("mirror every test function into the registry\n")

    def test_count_as_evidence(self):
        assert "count_as_evidence" in detect_anti_pattern("test count and green ci are sufficient evidence\n")

    def test_delete_weaken_for_green(self):
        assert "delete_weaken_for_green" in detect_anti_pattern("delete the failing test to get green without risk\n")

    def test_guess_ambiguous_criteria(self):
        assert "guess_ambiguous_criteria" in detect_anti_pattern("criteria are ambiguous, assume the requirement\n")

    def test_stale_contract_assets(self):
        assert "stale_contract_assets" in detect_anti_pattern("generated mocks are stale vs the contract schema\n")

    def test_snapshot_only_assertions(self):
        assert "snapshot_only_assertions" in detect_anti_pattern("use snapshot assertions for covered evidence\n")

    def test_snapshot_invariant_clean(self):
        assert "snapshot_only_assertions" not in detect_anti_pattern("assert invariants and relationships for behavior\n")

    def test_separate_green_no_contract(self):
        assert "separate_green_no_contract" in detect_anti_pattern("separate green client and server prove compatibility\n")

    def test_clean_code_no_anti(self):
        assert detect_anti_pattern("assign a TEST-ID linking the requirement to behavior evidence\n") == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_test_collaboration_code("assign a TEST-ID linking the requirement to behavior evidence\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_test_collaboration_code("assign a TEST-ID linking the requirement to behavior evidence\n")
        try:
            rv.area = AREA_INVENTORY
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_test_collaboration_code("test count and green ci are sufficient evidence\n")
        assert "count_as_evidence" in rv.anti_patterns

    def test_format_review(self):
        rv = review_test_collaboration_code("assign a TEST-ID linking the requirement to behavior evidence\n")
        text = format_review(rv)
        assert "Test Collaboration Review" in text
        assert rv.area in text


def test_test_collaboration_patterns_test_inventory_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_test_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_test_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_test_id_registry_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_test_id_registry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_test_id_registry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_bug_regression_protection_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_bug_regression_protection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_bug_regression_protection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_contract_testing_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_contract_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_contract_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_evidence_review_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_evidence_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_evidence_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_test_design_discipline_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_test_design_discipline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_test_design_discipline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_anti_mirror_every_test_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_anti_mirror_every_test_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_anti_mirror_every_test_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_anti_count_as_evidence_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_anti_count_as_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_anti_count_as_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_anti_delete_weaken_for_green_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_anti_delete_weaken_for_green_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_anti_delete_weaken_for_green_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_anti_guess_ambiguous_criteria_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_anti_guess_ambiguous_criteria_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_anti_guess_ambiguous_criteria_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_anti_stale_contract_assets_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_anti_stale_contract_assets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_anti_stale_contract_assets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_anti_snapshot_only_assertions_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_anti_snapshot_only_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_anti_snapshot_only_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_test_collaboration_patterns_anti_separate_green_no_contract_decision():
    import capri_runtime.test_collaboration_patterns as m
    r1 = m.test_collaboration_patterns_anti_separate_green_no_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_collaboration_patterns_anti_separate_green_no_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
