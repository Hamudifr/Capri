"""Tests for capri_runtime.scientific_pkg_gget_patterns (S466)."""

import dataclasses

import pytest

from capri_runtime.scientific_pkg_gget_patterns import (
    AREA_CLI, AREA_INSTALL, AREA_LOG, AREA_MODULES, AREA_PYTHON, AREA_REVIEW,
    ANTI_PATTERNS, PATTERN_AREAS, GgetReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_gget_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("installation", AREA_INSTALL),
    ("cli patterns", AREA_CLI),
    ("python patterns", AREA_PYTHON),
    ("common modules", AREA_MODULES),
    ("reproducibility log", AREA_LOG),
    ("review checklist", AREA_REVIEW),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_install():
    assert classify_pattern_area("unrelated") == AREA_INSTALL


@pytest.mark.parametrize("area", [AREA_INSTALL, AREA_CLI, AREA_PYTHON, AREA_MODULES, AREA_LOG, AREA_REVIEW])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_gget_not_upgraded():
    code = "pip install gget\ngget search brca1\n"
    assert "gget_not_upgraded" in detect_anti_pattern(code)


def test_detect_no_species():
    code = "gget.search(['BRCA1'])\n"
    assert "no_species_assembly" in detect_anti_pattern(code)


def test_detect_clinical_interpretation():
    code = "diagnose patient from gget variant result\n"
    assert "clinical_interpretation" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "pip install --upgrade gget\n"
        "gget search -s human brca1 -o out.json\n"
        "log_repro(module, version, query, species, output)\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_gget_code("pip install gget\ngget search brca1")
    assert isinstance(review, GgetReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# gget Package Review" in out


def test_review_dataclass_is_frozen():
    review = review_gget_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_scientific_pkg_gget_patterns_installation_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_installation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_installation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_cli_patterns_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_cli_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_cli_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_python_patterns_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_python_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_python_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_common_modules_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_common_modules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_common_modules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_reproducibility_log_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_reproducibility_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_reproducibility_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_review_checklist_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_review_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_review_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_anti_gget_not_upgraded_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_anti_gget_not_upgraded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_anti_gget_not_upgraded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_anti_docs_not_checked_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_anti_docs_not_checked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_anti_docs_not_checked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_anti_no_species_assembly_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_anti_no_species_assembly_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_anti_no_species_assembly_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_anti_lost_identifier_prefixes_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_anti_lost_identifier_prefixes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_anti_lost_identifier_prefixes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_anti_clinical_interpretation_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_anti_clinical_interpretation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_anti_clinical_interpretation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scientific_pkg_gget_patterns_anti_no_reproducibility_log_decision():
    import capri_runtime.scientific_pkg_gget_patterns as m
    r1 = m.scientific_pkg_gget_patterns_anti_no_reproducibility_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scientific_pkg_gget_patterns_anti_no_reproducibility_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
