"""Tests for videodb_patterns."""

import pytest

from capri_runtime import videodb_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CONNECT, m.AREA_UPLOAD, m.AREA_SEARCH,
        m.AREA_COMPILE, m.AREA_TIMELINE, m.AREA_PLATFORM,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CONNECT", "AREA_UPLOAD", "AREA_SEARCH",
        "AREA_COMPILE", "AREA_TIMELINE", "AREA_PLATFORM",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('connect a videodb client from the api key') == m.AREA_CONNECT
    assert m.classify_pattern_area('upload and index clips in a collection') == m.AREA_UPLOAD
    assert m.classify_pattern_area('query the stored scenes with a search term') == m.AREA_SEARCH
    assert m.classify_pattern_area('compile a video from the detected segments') == m.AREA_COMPILE
    assert m.classify_pattern_area('manipulate the timeline with validated timestamps') == m.AREA_TIMELINE
    assert m.classify_pattern_area('use the sdk and api endpoints for the platform') == m.AREA_PLATFORM


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CONNECT) == m.IDIOMS[m.AREA_CONNECT]
    assert m.select_idiom(m.AREA_UPLOAD) == m.IDIOMS[m.AREA_UPLOAD]
    assert m.select_idiom(m.AREA_SEARCH) == m.IDIOMS[m.AREA_SEARCH]
    assert m.select_idiom(m.AREA_COMPILE) == m.IDIOMS[m.AREA_COMPILE]
    assert m.select_idiom(m.AREA_TIMELINE) == m.IDIOMS[m.AREA_TIMELINE]
    assert m.select_idiom(m.AREA_PLATFORM) == m.IDIOMS[m.AREA_PLATFORM]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the api key embedded in source code instead of the environment', ['embedded_api_key'])),
        (('scene indexing not checked after upload', ['index_ignored'])),
        (('force is used without a check on the operation', ['force_overuse'])),
        (('an invalid timestamp is inserted into the timeline', ['invalid_timestamp'])),
        (('the code assumes direct storage access to the assets', ['assume_direct_access'])),
        (('a reframe or compile timeout not handled', ['timeout_not_handled'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The client connects from the environment, scene indexing is verified after upload, and timeline timestamps are validated.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_videodb_code('The client connects from the environment, scene indexing is verified after upload, and timeline timestamps are validated.')
    assert review.area == m.classify_pattern_area('The client connects from the environment, scene indexing is verified after upload, and timeline timestamps are validated.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_videodb_code('The client connects from the environment, scene indexing is verified after upload, and timeline timestamps are validated.')
    out = m.format_review(review)
    assert "# VideoDB Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the api key embedded in source code instead of the environment', 'scene indexing not checked after upload', 'force is used without a check on the operation', 'an invalid timestamp is inserted into the timeline', 'the code assumes direct storage access to the assets', 'a reframe or compile timeout not handled'])
    review = m.review_videodb_code(code)
    assert set(review.anti_patterns) == {'index_ignored', 'force_overuse', 'embedded_api_key', 'invalid_timestamp', 'assume_direct_access', 'timeout_not_handled'}


def test_videodb_patterns_client_connect_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_client_connect_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_client_connect_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_upload_index_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_upload_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_upload_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_scene_search_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_scene_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_scene_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_compilation_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_compilation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_compilation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_timeline_manipulation_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_timeline_manipulation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_timeline_manipulation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_platform_pipeline_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_platform_pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_platform_pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_anti_embedded_api_key_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_anti_embedded_api_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_anti_embedded_api_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_anti_index_ignored_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_anti_index_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_anti_index_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_anti_force_overuse_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_anti_force_overuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_anti_force_overuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_anti_invalid_timestamp_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_anti_invalid_timestamp_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_anti_invalid_timestamp_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_anti_assume_direct_access_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_anti_assume_direct_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_anti_assume_direct_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_videodb_patterns_anti_timeout_not_handled_decision():
    import capri_runtime.videodb_patterns as m
    r1 = m.videodb_patterns_anti_timeout_not_handled_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.videodb_patterns_anti_timeout_not_handled_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
