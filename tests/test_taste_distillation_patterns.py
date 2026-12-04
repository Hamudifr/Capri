"""Tests for taste_distillation_patterns."""

import pytest

from capri_runtime import taste_distillation_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_PACK, m.AREA_CHROMA, m.AREA_MOMENTS,
        m.AREA_CONTRAST, m.AREA_BACKGROUND, m.AREA_MASK,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_PACK", "AREA_CHROMA", "AREA_MOMENTS",
        "AREA_CONTRAST", "AREA_BACKGROUND", "AREA_MASK",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('build a deterministic style pack folder') == m.AREA_PACK
    assert m.classify_pattern_area('measure chroma by luminance zone') == m.AREA_CHROMA
    assert m.classify_pattern_area('use median and mad moments for the measurements') == m.AREA_MOMENTS
    assert m.classify_pattern_area('measure contrast as the spread of the light channel') == m.AREA_CONTRAST
    assert m.classify_pattern_area('record the background share below the threshold') == m.AREA_BACKGROUND
    assert m.classify_pattern_area('mask interface furniture before measuring') == m.AREA_MASK


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_PACK) == m.IDIOMS[m.AREA_PACK]
    assert m.select_idiom(m.AREA_CHROMA) == m.IDIOMS[m.AREA_CHROMA]
    assert m.select_idiom(m.AREA_MOMENTS) == m.IDIOMS[m.AREA_MOMENTS]
    assert m.select_idiom(m.AREA_CONTRAST) == m.IDIOMS[m.AREA_CONTRAST]
    assert m.select_idiom(m.AREA_BACKGROUND) == m.IDIOMS[m.AREA_BACKGROUND]
    assert m.select_idiom(m.AREA_MASK) == m.IDIOMS[m.AREA_MASK]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('synthetic test footage was used for tuning the grade', ['synthetic_tuning'])),
        (('results trusted on mae alone while the frame is visibly broken', ['mae_alone_distill'])),
        (('the chroma curve is built from the mean and std statistics', ['mean_std_chroma'])),
        (('the compare step uses only the endpoint zones for the luminance sweep', ['endpoint_zones_only'])),
        (('the spec describes the look and the pipeline stops there without a pack', ['describe_only'])),
        (('the static cadence threshold is picked without care', ['static_cadence_threshold'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Chroma is measured inside each luminance zone with median and mad, and the whole curve is printed.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_taste_distillation_code('Chroma is measured inside each luminance zone with median and mad, and the whole curve is printed.')
    assert review.area == m.classify_pattern_area('Chroma is measured inside each luminance zone with median and mad, and the whole curve is printed.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_taste_distillation_code('Chroma is measured inside each luminance zone with median and mad, and the whole curve is printed.')
    out = m.format_review(review)
    assert "# Taste Distillation Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['synthetic test footage was used for tuning the grade', 'results trusted on mae alone while the frame is visibly broken', 'the chroma curve is built from the mean and std statistics', 'the compare step uses only the endpoint zones for the luminance sweep', 'the spec describes the look and the pipeline stops there without a pack', 'the static cadence threshold is picked without care'])
    review = m.review_taste_distillation_code(code)
    assert set(review.anti_patterns) == {'mean_std_chroma', 'synthetic_tuning', 'static_cadence_threshold', 'endpoint_zones_only', 'mae_alone_distill', 'describe_only'}


def test_taste_distillation_patterns_pack_structure_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_pack_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_pack_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_chroma_by_zone_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_chroma_by_zone_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_chroma_by_zone_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_median_mad_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_median_mad_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_median_mad_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_contrast_measurement_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_contrast_measurement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_contrast_measurement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_background_share_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_background_share_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_background_share_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_interface_masking_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_interface_masking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_interface_masking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_anti_synthetic_tuning_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_anti_synthetic_tuning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_anti_synthetic_tuning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_anti_mae_alone_distill_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_anti_mae_alone_distill_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_anti_mae_alone_distill_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_anti_mean_std_chroma_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_anti_mean_std_chroma_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_anti_mean_std_chroma_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_anti_endpoint_zones_only_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_anti_endpoint_zones_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_anti_endpoint_zones_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_anti_describe_only_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_anti_describe_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_anti_describe_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_taste_distillation_patterns_anti_static_cadence_threshold_decision():
    import capri_runtime.taste_distillation_patterns as m
    r1 = m.taste_distillation_patterns_anti_static_cadence_threshold_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.taste_distillation_patterns_anti_static_cadence_threshold_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
