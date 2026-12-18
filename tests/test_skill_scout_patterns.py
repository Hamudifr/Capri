"""Tests for capri_runtime.skill_scout_patterns (S534)."""

import dataclasses

import pytest

from capri_runtime.skill_scout_patterns import (
    AREA_SEARCH, AREA_SOURCES, AREA_RANK, AREA_MATCH, AREA_OVERLAP, AREA_DECIDE,
    ANTI_PATTERNS, PATTERN_AREAS, SkillScoutReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_skill_scout_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("search first before creating", AREA_SEARCH),
    ("sources skills directory memory.md", AREA_SOURCES),
    ("ranking candidate table", AREA_RANK),
    ("matching capability requested", AREA_MATCH),
    ("overlap existing coverage", AREA_OVERLAP),
    ("decision reuse extend create", AREA_DECIDE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_search():
    assert classify_pattern_area("unrelated") == AREA_SEARCH


@pytest.mark.parametrize("area", [AREA_SEARCH, AREA_SOURCES, AREA_RANK, AREA_MATCH, AREA_OVERLAP, AREA_DECIDE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_SEARCH)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("search before creating, sources checked, ranked table, overlap, reuse or extend") == []


def test_detect_create_first():
    assert "create_first" in detect_anti_pattern("create the skill first and skip the search before create")


def test_detect_skip_local_sources():
    assert "skip_local_sources" in detect_anti_pattern("skill search that skips the local sources and no skills dir")


def test_detect_no_ranking():
    assert "no_ranking" in detect_anti_pattern("candidate list with no ranking and an unranked list")


def test_detect_vague_match():
    assert "vague_match" in detect_anti_pattern("search with a vague match and match by a vague term")


def test_detect_ignore_overlap():
    assert "ignore_overlap" in detect_anti_pattern("overlap ignored and no overlap check, overlap omitted")


def test_detect_no_coverage_check():
    assert "no_coverage_check" in detect_anti_pattern("coverage with no coverage check and skip the coverage")


def test_detect_over_create():
    assert "over_create" in detect_anti_pattern("create a new skill regardless and over create")


def test_detect_no_justification():
    assert "no_justification" in detect_anti_pattern("decision to reuse with no justification and justification omitted")


def test_review_is_frozen_dataclass():
    review = review_skill_scout_code("search before creating")
    assert isinstance(review, SkillScoutReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_SEARCH
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_skill_scout_code("create the skill first and skip the local sources")
    assert "create_first" in review.anti_patterns
    assert "skip_local_sources" in review.anti_patterns


def test_format_review_renders():
    review = review_skill_scout_code("search before creating")
    text = format_review(review)
    assert "Skill Scout" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_skill_scout_code("search with a vague match")
    text = format_review(review)
    assert "vague_match" in text


def test_skill_scout_patterns_search_first_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_search_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_search_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_sources_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_sources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_sources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_ranking_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_ranking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_ranking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_matching_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_matching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_matching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_overlap_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_overlap_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_overlap_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_decision_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_decision_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_decision_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_create_first_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_create_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_create_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_skip_local_sources_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_skip_local_sources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_skip_local_sources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_no_ranking_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_no_ranking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_no_ranking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_vague_match_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_vague_match_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_vague_match_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_ignore_overlap_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_ignore_overlap_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_ignore_overlap_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_no_coverage_check_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_no_coverage_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_no_coverage_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_over_create_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_over_create_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_over_create_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_scout_patterns_anti_no_justification_decision():
    import capri_runtime.skill_scout_patterns as m
    r1 = m.skill_scout_patterns_anti_no_justification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_scout_patterns_anti_no_justification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
