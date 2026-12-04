"""Tests for taste_application_patterns."""

import pytest

from capri_runtime import taste_application_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CONTRACT, m.AREA_LABOUR, m.AREA_TAKES,
        m.AREA_CUTTING, m.AREA_GRADING, m.AREA_VERIFY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CONTRACT", "AREA_LABOUR", "AREA_TAKES",
        "AREA_CUTTING", "AREA_GRADING", "AREA_VERIFY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('follow the execution contract with a dry-run default') == m.AREA_CONTRACT
    assert m.classify_pattern_area('split labour between model content and pack colour') == m.AREA_LABOUR
    assert m.classify_pattern_area('generate takes not shots for efficiency') == m.AREA_TAKES
    assert m.classify_pattern_area('apply the re-encode rules to the detected boundaries') == m.AREA_CUTTING
    assert m.classify_pattern_area('grade with the pack rules and measure directly') == m.AREA_GRADING
    assert m.classify_pattern_area('verify distribution shape before believing the result') == m.AREA_VERIFY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CONTRACT) == m.IDIOMS[m.AREA_CONTRACT]
    assert m.select_idiom(m.AREA_LABOUR) == m.IDIOMS[m.AREA_LABOUR]
    assert m.select_idiom(m.AREA_TAKES) == m.IDIOMS[m.AREA_TAKES]
    assert m.select_idiom(m.AREA_CUTTING) == m.IDIOMS[m.AREA_CUTTING]
    assert m.select_idiom(m.AREA_GRADING) == m.IDIOMS[m.AREA_GRADING]
    assert m.select_idiom(m.AREA_VERIFY) == m.IDIOMS[m.AREA_VERIFY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('one generation made per shot instead of rolling longer takes', ['one_gen_per_shot'])),
        (('colour language placed in the generation prompt', ['colour_in_prompt'])),
        (('cuts stream-copied instead of re-encoded', ['stream_copy_cuts'])),
        (('base video sliced into contiguous pieces then reassembled', ['contiguous_base_cuts'])),
        (('the code trusts the compose endpoint to overlay the second track', ['compose_overlay_trust'])),
        (('results shipped on mae alone without the background check', ['mae_alone'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Longer takes are generated, cut at real boundaries, and graded by measuring the result directly.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_taste_application_code('Longer takes are generated, cut at real boundaries, and graded by measuring the result directly.')
    assert review.area == m.classify_pattern_area('Longer takes are generated, cut at real boundaries, and graded by measuring the result directly.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_taste_application_code('Longer takes are generated, cut at real boundaries, and graded by measuring the result directly.')
    out = m.format_review(review)
    assert "# Taste Application Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['one generation made per shot instead of rolling longer takes', 'colour language placed in the generation prompt', 'cuts stream-copied instead of re-encoded', 'base video sliced into contiguous pieces then reassembled', 'the code trusts the compose endpoint to overlay the second track', 'results shipped on mae alone without the background check'])
    review = m.review_taste_application_code(code)
    assert set(review.anti_patterns) == {'contiguous_base_cuts', 'mae_alone', 'stream_copy_cuts', 'compose_overlay_trust', 'one_gen_per_shot', 'colour_in_prompt'}


def test_taste_application_patterns_execution_contract_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_execution_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_execution_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_division_of_labour_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_division_of_labour_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_division_of_labour_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_takes_not_shots_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_takes_not_shots_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_takes_not_shots_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_cutting_rules_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_cutting_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_cutting_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_grading_rules_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_grading_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_grading_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_verify_believe_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_verify_believe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_verify_believe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_anti_one_gen_per_shot_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_anti_one_gen_per_shot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_anti_one_gen_per_shot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_anti_colour_in_prompt_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_anti_colour_in_prompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_anti_colour_in_prompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_anti_stream_copy_cuts_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_anti_stream_copy_cuts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_anti_stream_copy_cuts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_anti_contiguous_base_cuts_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_anti_contiguous_base_cuts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_anti_contiguous_base_cuts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_anti_compose_overlay_trust_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_anti_compose_overlay_trust_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_anti_compose_overlay_trust_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_application_patterns_anti_mae_alone_decision():
    import capri_runtime.taste_application_patterns as m
    r1 = m.taste_application_patterns_anti_mae_alone_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_application_patterns_anti_mae_alone_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
