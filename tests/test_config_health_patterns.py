"""Tests for config_health_patterns."""

import pytest

from capri_runtime import config_health_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_HOOKS, m.AREA_RULES, m.AREA_STALENESS,
        m.AREA_PATHS, m.AREA_AUDIT, m.AREA_DRIFT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_HOOKS", "AREA_RULES", "AREA_STALENESS",
        "AREA_PATHS", "AREA_AUDIT", "AREA_DRIFT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('audit hook references against files on disk') == m.AREA_HOOKS
    assert m.classify_pattern_area('check that every referenced rule file exists') == m.AREA_RULES
    assert m.classify_pattern_area('detect stale guards from the health log') == m.AREA_STALENESS
    assert m.classify_pattern_area('resolve hook paths across the audited roots') == m.AREA_PATHS
    assert m.classify_pattern_area('surface unaudited paths in the check output') == m.AREA_AUDIT
    assert m.classify_pattern_area('warn on config drift without blocking') == m.AREA_DRIFT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_HOOKS) == m.IDIOMS[m.AREA_HOOKS]
    assert m.select_idiom(m.AREA_RULES) == m.IDIOMS[m.AREA_RULES]
    assert m.select_idiom(m.AREA_STALENESS) == m.IDIOMS[m.AREA_STALENESS]
    assert m.select_idiom(m.AREA_PATHS) == m.IDIOMS[m.AREA_PATHS]
    assert m.select_idiom(m.AREA_AUDIT) == m.IDIOMS[m.AREA_AUDIT]
    assert m.select_idiom(m.AREA_DRIFT) == m.IDIOMS[m.AREA_DRIFT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('unaudited hook paths hidden without reporting', ['blind_spot_hidden'])),
        (('per-tool monitoring wired as the default instead of opt-in', ['pretool_default'])),
        (('hook commands with unclosed quotes ignored', ['unclosed_quote_ignored'])),
        (('unresolvable placeholders silently skipped without count', ['placeholder_silent'])),
        (('a malformed settings file treated as healthy', ['settings_unreadable'])),
        (('the monitor blocking instead of warning on config drift', ['block_on_monitor'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.') == []


def test_review_is_frozen_dataclass():
    review = m.review_config_health_code('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.')
    assert review.area == m.classify_pattern_area('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_config_health_code('The monitor audits hook wiring against disk, reports unaudited paths, and warns on drift without blocking.')
    out = m.format_review(review)
    assert "# Config Health Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['unaudited hook paths hidden without reporting', 'per-tool monitoring wired as the default instead of opt-in', 'hook commands with unclosed quotes ignored', 'unresolvable placeholders silently skipped without count', 'a malformed settings file treated as healthy', 'the monitor blocking instead of warning on config drift'])
    review = m.review_config_health_code(code)
    assert set(review.anti_patterns) == {'pretool_default', 'unclosed_quote_ignored', 'blind_spot_hidden', 'settings_unreadable', 'placeholder_silent', 'block_on_monitor'}
