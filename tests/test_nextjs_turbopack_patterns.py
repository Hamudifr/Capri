import dataclasses

import pytest

from capri_runtime.nextjs_turbopack_patterns import (
    AREA_BUNDLER, AREA_CACHING, AREA_DEV_HMR, AREA_BUNDLE_ANALYSIS, AREA_FILE_NAMING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    NextjsTurbopackReview, review_nextjs_turbopack, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 5
        assert set(PATTERN_AREAS) == {
            AREA_BUNDLER, AREA_CACHING, AREA_DEV_HMR,
            AREA_BUNDLE_ANALYSIS, AREA_FILE_NAMING,
        }

    def test_bundler(self):
        assert classify_pattern_area("bundler turbopack webpack bundler selection --webpack") == AREA_BUNDLER

    def test_caching(self):
        assert classify_pattern_area("caching file-system cache filesystem cache file system cache cache under .next") == AREA_CACHING

    def test_dev_hmr(self):
        assert classify_pattern_area("dev startup hot module hmr hot reload dev speed cold start") == AREA_DEV_HMR

    def test_bundle_analysis(self):
        assert classify_pattern_area("bundle analyzer bundle analysis code-splitting code splitting bundle size") == AREA_BUNDLE_ANALYSIS

    def test_file_naming(self):
        assert classify_pattern_area("middleware file middleware.ts proxy.ts file naming filename change") == AREA_FILE_NAMING

    def test_default_bundler(self):
        assert classify_pattern_area("some unrelated topic") == AREA_BUNDLER


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_bundler_idiom(self):
        assert "Turbopack" in select_idiom(AREA_BUNDLER)

    def test_file_naming_idiom(self):
        assert "proxy.ts" in select_idiom(AREA_FILE_NAMING)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_BUNDLER]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "flag_proxy_as_misnamed", "disabling_turbopack_unnecessarily",
            "clearing_cache_unnecessarily", "flagging_middleware_ts_in_next16",
            "webpack_in_dev_without_reason", "wrong_version_turbopack_flag",
        }

    def test_clean_text_no_anti_patterns(self):
        text = (
            'next dev with Turbopack default\n'
            'Use proxy.ts as the middleware file in Next.js 16\n'
            'rely on file-system caching under .next\n'
        )
        assert detect_anti_pattern(text) == []

    def test_flag_proxy_as_misnamed(self):
        text = 'proxy.ts should be renamed to middleware.ts\n'
        assert "flag_proxy_as_misnamed" in detect_anti_pattern(text)

    def test_use_proxy_not_flagged(self):
        text = 'use proxy.ts as the middleware file\n'
        assert "flag_proxy_as_misnamed" not in detect_anti_pattern(text)

    def test_disabling_turbopack_unnecessarily(self):
        text = 'next dev --no-turbopack\n'
        assert "disabling_turbopack_unnecessarily" in detect_anti_pattern(text)

    def test_disable_with_bug_not_flagged(self):
        text = 'next dev --no-turbopack because of a Turbopack bug\n'
        assert "disabling_turbopack_unnecessarily" not in detect_anti_pattern(text)

    def test_clearing_cache_unnecessarily(self):
        text = 'rm -rf .next to speed things up\n'
        assert "clearing_cache_unnecessarily" in detect_anti_pattern(text)

    def test_clear_cache_corrupt_not_flagged(self):
        text = 'rm -rf .next because the cache is corrupt\n'
        assert "clearing_cache_unnecessarily" not in detect_anti_pattern(text)

    def test_flagging_middleware_ts_in_next16(self):
        text = 'in Next.js 16, use middleware.ts at the project root\n'
        assert "flagging_middleware_ts_in_next16" in detect_anti_pattern(text)

    def test_middleware_ts_pre_next16_not_flagged(self):
        text = 'in Next.js 15, use middleware.ts at the project root\n'
        assert "flagging_middleware_ts_in_next16" not in detect_anti_pattern(text)

    def test_webpack_in_dev_without_reason(self):
        text = 'use webpack for dev startup\n'
        assert "webpack_in_dev_without_reason" in detect_anti_pattern(text)

    def test_webpack_with_plugin_not_flagged(self):
        text = 'use webpack for dev because of a webpack-only plugin\n'
        assert "webpack_in_dev_without_reason" not in detect_anti_pattern(text)

    def test_wrong_version_turbopack_flag(self):
        text = 'next.js 16 next dev --no-turbopack\n'
        assert "wrong_version_turbopack_flag" in detect_anti_pattern(text)

    def test_old_version_turbopack_flag_not_flagged(self):
        text = 'next.js 15 next dev --no-turbopack\n'
        assert "wrong_version_turbopack_flag" not in detect_anti_pattern(text)


class TestReview:
    def test_review_detects(self):
        text = (
            'proxy.ts should be renamed to middleware.ts\n'
            'next dev --no-turbopack\n'
            'rm -rf .next\n'
        )
        review = review_nextjs_turbopack(text)
        assert "flag_proxy_as_misnamed" in review.anti_patterns
        assert "disabling_turbopack_unnecessarily" in review.anti_patterns
        assert "clearing_cache_unnecessarily" in review.anti_patterns

    def test_review_clean(self):
        text = (
            'next dev with Turbopack default\n'
            'Use proxy.ts as the middleware file in Next.js 16\n'
        )
        review = review_nextjs_turbopack(text)
        assert review.anti_patterns == ()
        assert review.idiom

    def test_review_is_frozen(self):
        review = review_nextjs_turbopack("bundler turbopack")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_classifies_caching(self):
        review = review_nextjs_turbopack("caching file-system cache filesystem cache")
        assert review.area == AREA_CACHING
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = NextjsTurbopackReview(
            area=AREA_FILE_NAMING,
            anti_patterns=("flag_proxy_as_misnamed",),
            idiom="Use proxy.ts on Next.js 16+ and middleware.ts pre-Next.js 16",
        )
        text = format_review(review)
        assert "Next.js & Turbopack Review" in text
        assert "middleware_file_naming" in text
        assert "flag_proxy_as_misnamed" in text
        assert "proxy.ts" in text

    def test_format_review_no_anti_patterns(self):
        review = NextjsTurbopackReview(
            area=AREA_DEV_HMR,
            anti_patterns=(),
            idiom="Stay on a recent Next.js 16.x for stable Turbopack startup and hot updates",
        )
        text = format_review(review)
        assert "anti-patterns: none" in text
        assert "Next.js 16.x" in text


def test_nextjs_turbopack_patterns_bundler_selection_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_bundler_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_bundler_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_file_system_caching_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_file_system_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_file_system_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_dev_startup_hmr_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_dev_startup_hmr_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_dev_startup_hmr_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_bundle_analysis_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_bundle_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_bundle_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_middleware_file_naming_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_middleware_file_naming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_middleware_file_naming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_anti_flag_proxy_as_misnamed_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_anti_flag_proxy_as_misnamed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_anti_flag_proxy_as_misnamed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_anti_disabling_turbopack_unnecessarily_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_anti_disabling_turbopack_unnecessarily_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_anti_disabling_turbopack_unnecessarily_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_anti_clearing_cache_unnecessarily_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_anti_clearing_cache_unnecessarily_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_anti_clearing_cache_unnecessarily_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_anti_flagging_middleware_ts_in_next16_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_anti_flagging_middleware_ts_in_next16_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_anti_flagging_middleware_ts_in_next16_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_anti_webpack_in_dev_without_reason_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_anti_webpack_in_dev_without_reason_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_anti_webpack_in_dev_without_reason_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_anti_wrong_version_turbopack_flag_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_anti_wrong_version_turbopack_flag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_anti_wrong_version_turbopack_flag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nextjs_turbopack_patterns_area_classify_decision():
    import capri_runtime.nextjs_turbopack_patterns as m
    r1 = m.nextjs_turbopack_patterns_area_classify_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nextjs_turbopack_patterns_area_classify_decision("")
    assert isinstance(r2, dict) and "reason" in r2
