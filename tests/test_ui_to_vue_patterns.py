import dataclasses

import pytest

from capri_runtime.ui_to_vue_patterns import (
    AREA_PAGE_GROUPING, AREA_UI_LIBRARY, AREA_ASSET_PRIORITY,
    AREA_COMPONENT_EXTRACTION, AREA_OUTPUT_REVIEW, AREA_SECURITY,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    UiToVueReview, review_ui_to_vue, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 6
        assert set(PATTERN_AREAS) == {
            AREA_PAGE_GROUPING, AREA_UI_LIBRARY, AREA_ASSET_PRIORITY,
            AREA_COMPONENT_EXTRACTION, AREA_OUTPUT_REVIEW, AREA_SECURITY,
        }

    def test_page_grouping(self):
        assert classify_pattern_area("page grouping combine screenshots into one page component loading empty state") == AREA_PAGE_GROUPING

    def test_ui_library(self):
        assert classify_pattern_area("ui library mapping vant element plus ant design vue component library") == AREA_UI_LIBRARY

    def test_asset_priority(self):
        assert classify_pattern_area("asset priority cut-image shared asset sprites") == AREA_ASSET_PRIORITY

    def test_component_extraction(self):
        assert classify_pattern_area("component extraction shared component extract repeated ui reuse") == AREA_COMPONENT_EXTRACTION

    def test_output_review(self):
        assert classify_pattern_area("output review review checklist generated code lint formatter") == AREA_OUTPUT_REVIEW

    def test_security(self):
        assert classify_pattern_area("security privacy api key credential customer design config file") == AREA_SECURITY

    def test_default_page_grouping(self):
        assert classify_pattern_area("some unrelated topic") == AREA_PAGE_GROUPING


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_page_grouping_idiom(self):
        assert "page component" in select_idiom(AREA_PAGE_GROUPING)

    def test_security_idiom(self):
        assert "environment" in select_idiom(AREA_SECURITY)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_PAGE_GROUPING]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "committing_api_keys", "committing_config_file",
            "missing_ui_library", "extract_shared_without_reuse",
            "committing_customer_screenshots", "unpinned_converter_version",
            "mismatched_units",
        }

    def test_clean_text_no_anti_patterns(self):
        text = (
            'npx ui-to-vue-converter@1.0.2 --input ./screenshots --ui vant --output ./src\n'
            'export DASHSCOPE_API_KEY=your_key\n'
            'extract into components/ because it appears more than once\n'
        )
        assert detect_anti_pattern(text) == []

    def test_committing_api_keys(self):
        text = '{ "apiKey": "sk-abcdef0123456789abcd" }\n'
        assert "committing_api_keys" in detect_anti_pattern(text)

    def test_env_var_not_flagged(self):
        text = 'export DASHSCOPE_API_KEY=your_key\n'
        assert "committing_api_keys" not in detect_anti_pattern(text)

    def test_committing_config_file(self):
        text = 'do not commit .ui-to-vue.config.json\n'
        assert "committing_config_file" in detect_anti_pattern(text)

    def test_keep_out_of_vcs_not_flagged(self):
        text = 'keep .ui-to-vue.config.json out of version control\n'
        assert "committing_config_file" not in detect_anti_pattern(text)

    def test_missing_ui_library(self):
        text = 'from "vant"\nButton'
        assert "missing_ui_library" in detect_anti_pattern(text)

    def test_ui_selected_not_flagged(self):
        text = 'npx ui-to-vue-converter@1.0.2 --ui vant\nfrom "vant"'
        assert "missing_ui_library" not in detect_anti_pattern(text)

    def test_extract_shared_without_reuse(self):
        text = 'extract into components/ shared region\n'
        assert "extract_shared_without_reuse" in detect_anti_pattern(text)

    def test_extract_with_reuse_not_flagged(self):
        text = 'extract into components/ since it appears more than once\n'
        assert "extract_shared_without_reuse" not in detect_anti_pattern(text)

    def test_committing_customer_screenshots(self):
        text = 'commit the customer screenshot to the repo\n'
        assert "committing_customer_screenshots" in detect_anti_pattern(text)

    def test_public_screenshot_not_flagged(self):
        text = 'review the public demo screenshot\n'
        assert "committing_customer_screenshots" not in detect_anti_pattern(text)

    def test_unpinned_converter_version(self):
        text = 'npx ui-to-vue-converter@latest --input ./screenshots\n'
        assert "unpinned_converter_version" in detect_anti_pattern(text)

    def test_pinned_version_not_flagged(self):
        text = 'npx ui-to-vue-converter@1.0.2 --input ./screenshots\n'
        assert "unpinned_converter_version" not in detect_anti_pattern(text)

    def test_mismatched_units(self):
        text = 'size uses px but baseline is rem unit\n'
        assert "mismatched_units" in detect_anti_pattern(text)

    def test_matching_units_not_flagged(self):
        text = 'size uses px matching the design baseline\n'
        assert "mismatched_units" not in detect_anti_pattern(text)


class TestReview:
    def test_review_detects(self):
        text = (
            'npx ui-to-vue-converter@latest --input ./screenshots\n'
            '{ "apiKey": "sk-abcdef0123456789abcd" }\n'
            'commit the customer screenshot\n'
        )
        review = review_ui_to_vue(text)
        assert "unpinned_converter_version" in review.anti_patterns
        assert "committing_api_keys" in review.anti_patterns
        assert "committing_customer_screenshots" in review.anti_patterns

    def test_review_clean(self):
        text = (
            'npx ui-to-vue-converter@1.0.2 --input ./screenshots --ui vant --output ./src\n'
            'export DASHSCOPE_API_KEY=your_key\n'
        )
        review = review_ui_to_vue(text)
        assert review.anti_patterns == ()
        assert review.idiom

    def test_review_is_frozen(self):
        review = review_ui_to_vue("ui library mapping vant")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_classifies_ui_library(self):
        review = review_ui_to_vue("ui library mapping vant element plus ant design vue component library")
        assert review.area == AREA_UI_LIBRARY
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = UiToVueReview(
            area=AREA_ASSET_PRIORITY,
            anti_patterns=("unpinned_converter_version",),
            idiom="Prefer page-level assets, then module-level, then global shared assets",
        )
        text = format_review(review)
        assert "UI To Vue Review" in text
        assert "asset_priority" in text
        assert "unpinned_converter_version" in text
        assert "page-level" in text

    def test_format_review_no_anti_patterns(self):
        review = UiToVueReview(
            area=AREA_OUTPUT_REVIEW,
            anti_patterns=(),
            idiom="Verify generated components against the review checklist and formatter/lint/build",
        )
        text = format_review(review)
        assert "anti-patterns: none" in text
        assert "formatter" in text


def test_ui_to_vue_patterns_page_grouping_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_page_grouping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_page_grouping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_ui_library_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_ui_library_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_ui_library_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_asset_priority_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_asset_priority_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_asset_priority_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_component_extraction_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_component_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_component_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_output_review_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_output_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_output_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_security_privacy_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_security_privacy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_security_privacy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_anti_committing_api_keys_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_anti_committing_api_keys_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_anti_committing_api_keys_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_anti_committing_config_file_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_anti_committing_config_file_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_anti_committing_config_file_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_anti_missing_ui_library_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_anti_missing_ui_library_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_anti_missing_ui_library_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_anti_extract_shared_without_reuse_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_anti_extract_shared_without_reuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_anti_extract_shared_without_reuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_anti_committing_customer_screenshots_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_anti_committing_customer_screenshots_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_anti_committing_customer_screenshots_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_anti_unpinned_converter_version_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_anti_unpinned_converter_version_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_anti_unpinned_converter_version_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ui_to_vue_patterns_anti_mismatched_units_decision():
    import capri_runtime.ui_to_vue_patterns as m
    r1 = m.ui_to_vue_patterns_anti_mismatched_units_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ui_to_vue_patterns_anti_mismatched_units_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
