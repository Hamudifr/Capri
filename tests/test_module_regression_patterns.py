"""Tests for module_regression_patterns."""

import pytest

from capri_runtime import module_regression_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_LEDGER, m.AREA_SCAN, m.AREA_ACCEPTANCE,
        m.AREA_SCOPE, m.AREA_EVIDENCE, m.AREA_EVOLUTION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_LEDGER", "AREA_SCAN", "AREA_ACCEPTANCE",
        "AREA_SCOPE", "AREA_EVIDENCE", "AREA_EVOLUTION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Regression ledger maintains a regression ledger for module dependencies.') == m.AREA_LEDGER
    assert m.classify_pattern_area('Dependency scanning scans dependencies automatically rather than guessing.') == m.AREA_SCAN
    assert m.classify_pattern_area('Acceptance commands use executable acceptance-command exit codes.') == m.AREA_ACCEPTANCE
    assert m.classify_pattern_area('Scope analysis analyzes blast radius and cross-module impact.') == m.AREA_SCOPE
    assert m.classify_pattern_area('Evidence tracking tracks regression evidence and verification records.') == m.AREA_EVIDENCE
    assert m.classify_pattern_area('Ledger evolution updates the ledger as dependencies change.') == m.AREA_EVOLUTION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_LEDGER) == m.IDIOMS[m.AREA_LEDGER]
    assert m.select_idiom(m.AREA_SCAN) == m.IDIOMS[m.AREA_SCAN]
    assert m.select_idiom(m.AREA_ACCEPTANCE) == m.IDIOMS[m.AREA_ACCEPTANCE]
    assert m.select_idiom(m.AREA_SCOPE) == m.IDIOMS[m.AREA_SCOPE]
    assert m.select_idiom(m.AREA_EVIDENCE) == m.IDIOMS[m.AREA_EVIDENCE]
    assert m.select_idiom(m.AREA_EVOLUTION) == m.IDIOMS[m.AREA_EVOLUTION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('regression ledger created for a small repository with no cross-module dependencies', ['ledger_for_small_repos'])),
        (('dependencies guessed manually instead of scanned', ['manual_deps'])),
        (('executable acceptance-command exit codes replaced with model review', ['model_review_only'])),
        (('a single dependency scan treated as permanent truth', ['static_ledger'])),
        (('changes deployed without blast-radius analysis', ['no_blast_radius'])),
        (('regressions tracked without evidence or verification records', ['no_evidence'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('A regression ledger tracks module dependencies, dependencies are scanned automatically, executable acceptance commands verify changes, blast radius is analyzed, evidence is tracked, and the ledger evolves with dependencies.') == []


def test_review_is_frozen_dataclass():
    review = m.review_module_regression_code('A regression ledger tracks module dependencies, dependencies are scanned automatically, executable acceptance commands verify changes, blast radius is analyzed, evidence is tracked, and the ledger evolves with dependencies.')
    assert review.area == m.classify_pattern_area('A regression ledger tracks module dependencies, dependencies are scanned automatically, executable acceptance commands verify changes, blast radius is analyzed, evidence is tracked, and the ledger evolves with dependencies.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_module_regression_code('A regression ledger tracks module dependencies, dependencies are scanned automatically, executable acceptance commands verify changes, blast radius is analyzed, evidence is tracked, and the ledger evolves with dependencies.')
    out = m.format_review(review)
    assert "# Module Regression Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['regression ledger created for a small repository with no cross-module dependencies', 'dependencies guessed manually instead of scanned', 'executable acceptance-command exit codes replaced with model review', 'a single dependency scan treated as permanent truth', 'changes deployed without blast-radius analysis', 'regressions tracked without evidence or verification records'])
    review = m.review_module_regression_code(code)
    assert set(review.anti_patterns) == {'static_ledger', 'ledger_for_small_repos', 'no_evidence', 'manual_deps', 'model_review_only', 'no_blast_radius'}


def test_module_regression_patterns_regression_ledger_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_regression_ledger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_regression_ledger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_dependency_scanning_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_dependency_scanning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_dependency_scanning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_acceptance_commands_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_acceptance_commands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_acceptance_commands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_scope_analysis_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_scope_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_scope_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_evidence_tracking_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_evidence_tracking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_evidence_tracking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_ledger_evolution_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_ledger_evolution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_ledger_evolution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_anti_ledger_for_small_repos_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_anti_ledger_for_small_repos_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_anti_ledger_for_small_repos_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_anti_manual_deps_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_anti_manual_deps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_anti_manual_deps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_anti_model_review_only_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_anti_model_review_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_anti_model_review_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_anti_static_ledger_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_anti_static_ledger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_anti_static_ledger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_anti_no_blast_radius_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_anti_no_blast_radius_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_anti_no_blast_radius_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_module_regression_patterns_anti_no_evidence_decision():
    import capri_runtime.module_regression_patterns as m
    r1 = m.module_regression_patterns_anti_no_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.module_regression_patterns_anti_no_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
