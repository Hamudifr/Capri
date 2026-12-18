"""Tests for token_card_patterns."""

import pytest

from capri_runtime import token_card_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_RENDER, m.AREA_PIN, m.AREA_CONFIG,
        m.AREA_DRYRUN, m.AREA_REPORT, m.AREA_PRIVACY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_RENDER", "AREA_PIN", "AREA_CONFIG",
        "AREA_DRYRUN", "AREA_REPORT", "AREA_PRIVACY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('render the svg card with tokens and cost figures') == m.AREA_RENDER
    assert m.classify_pattern_area('pin the tool to an exact version') == m.AREA_PIN
    assert m.classify_pattern_area('run the init step to detect agents and config') == m.AREA_CONFIG
    assert m.classify_pattern_area('preview with a dry-run that touches nothing') == m.AREA_DRYRUN
    assert m.classify_pattern_area('summarise the usage and offer the readme snippet') == m.AREA_REPORT
    assert m.classify_pattern_area('keep reads local and transmit nothing') == m.AREA_PRIVACY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_RENDER) == m.IDIOMS[m.AREA_RENDER]
    assert m.select_idiom(m.AREA_PIN) == m.IDIOMS[m.AREA_PIN]
    assert m.select_idiom(m.AREA_CONFIG) == m.IDIOMS[m.AREA_CONFIG]
    assert m.select_idiom(m.AREA_DRYRUN) == m.IDIOMS[m.AREA_DRYRUN]
    assert m.select_idiom(m.AREA_REPORT) == m.IDIOMS[m.AREA_REPORT]
    assert m.select_idiom(m.AREA_PRIVACY) == m.IDIOMS[m.AREA_PRIVACY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('latest is resolved without pinning the version', ['unpinned_latest'])),
        (('the first npx download runs without user confirmation', ['download_without_confirm'])),
        (('a dry-run preview writes the config file', ['dry_run_writes_config'])),
        (('a placeholder copied into the command flags', ['placeholder_in_flags'])),
        (('the readme edited without being asked', ['readme_edited_unasked'])),
        (('publish happens without an explicit request from the user', ['publish_without_optin'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The pinned tool reads the local logs, renders the card, and the dry-run preview touches nothing on disk.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_token_card_code('The pinned tool reads the local logs, renders the card, and the dry-run preview touches nothing on disk.')
    assert review.area == m.classify_pattern_area('The pinned tool reads the local logs, renders the card, and the dry-run preview touches nothing on disk.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_token_card_code('The pinned tool reads the local logs, renders the card, and the dry-run preview touches nothing on disk.')
    out = m.format_review(review)
    assert "# Token Card Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['latest is resolved without pinning the version', 'the first npx download runs without user confirmation', 'a dry-run preview writes the config file', 'a placeholder copied into the command flags', 'the readme edited without being asked', 'publish happens without an explicit request from the user'])
    review = m.review_token_card_code(code)
    assert set(review.anti_patterns) == {'dry_run_writes_config', 'download_without_confirm', 'publish_without_optin', 'unpinned_latest', 'readme_edited_unasked', 'placeholder_in_flags'}


def test_token_card_patterns_card_render_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_card_render_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_card_render_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_pinned_version_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_pinned_version_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_pinned_version_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_configure_step_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_configure_step_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_configure_step_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_dry_run_preview_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_dry_run_preview_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_dry_run_preview_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_report_offer_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_report_offer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_report_offer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_privacy_boundary_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_privacy_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_privacy_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_anti_unpinned_latest_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_anti_unpinned_latest_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_anti_unpinned_latest_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_anti_download_without_confirm_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_anti_download_without_confirm_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_anti_download_without_confirm_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_anti_dry_run_writes_config_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_anti_dry_run_writes_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_anti_dry_run_writes_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_anti_placeholder_in_flags_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_anti_placeholder_in_flags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_anti_placeholder_in_flags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_anti_readme_edited_unasked_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_anti_readme_edited_unasked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_anti_readme_edited_unasked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_token_card_patterns_anti_publish_without_optin_decision():
    import capri_runtime.token_card_patterns as m
    r1 = m.token_card_patterns_anti_publish_without_optin_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_card_patterns_anti_publish_without_optin_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
