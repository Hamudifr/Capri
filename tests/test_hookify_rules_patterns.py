"""Tests for hookify_rules_patterns."""

import pytest

from capri_runtime import hookify_rules_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CREATION, m.AREA_FRONTMATTER, m.AREA_MATCHING,
        m.AREA_WARN_BLOCK, m.AREA_GUARDRAILS, m.AREA_CONFIG,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CREATION", "AREA_FRONTMATTER", "AREA_MATCHING",
        "AREA_WARN_BLOCK", "AREA_GUARDRAILS", "AREA_CONFIG",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Rule creation writes hookify rules as markdown files.') == m.AREA_CREATION
    assert m.classify_pattern_area('YAML frontmatter defines the event type and match patterns in frontmatter.') == m.AREA_FRONTMATTER
    assert m.classify_pattern_area('Event matching uses regex patterns to match bash, file, prompt, and stop events.') == m.AREA_MATCHING
    assert m.classify_pattern_area('Warn vs block uses warn for advisory and block for enforcement.') == m.AREA_WARN_BLOCK
    assert m.classify_pattern_area('Pattern guardrails add guardrails for dangerous commands and sensitive edits.') == m.AREA_GUARDRAILS
    assert m.classify_pattern_area('Config management installs hookify and manages rule configuration.') == m.AREA_CONFIG


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CREATION) == m.IDIOMS[m.AREA_CREATION]
    assert m.select_idiom(m.AREA_FRONTMATTER) == m.IDIOMS[m.AREA_FRONTMATTER]
    assert m.select_idiom(m.AREA_MATCHING) == m.IDIOMS[m.AREA_MATCHING]
    assert m.select_idiom(m.AREA_WARN_BLOCK) == m.IDIOMS[m.AREA_WARN_BLOCK]
    assert m.select_idiom(m.AREA_GUARDRAILS) == m.IDIOMS[m.AREA_GUARDRAILS]
    assert m.select_idiom(m.AREA_CONFIG) == m.IDIOMS[m.AREA_CONFIG]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('hookify rules written without yaml frontmatter', ['no_frontmatter'])),
        (('regex patterns matching too broadly and catching unintended events', ['match_too_broad'])),
        (('block actions without a clear explanatory message', ['block_without_message'])),
        (('warn used when blocking is the appropriate action', ['warn_when_block'])),
        (('sensitive paths exempted from hookify rules', ['exempt_sensitive'])),
        (('hookify rules without an explicit event type', ['no_event_type'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Hookify rules are written as markdown with YAML frontmatter, regex patterns match specific events, and block actions include clear messages.') == []


def test_review_is_frozen_dataclass():
    review = m.review_hookify_rules_code('Hookify rules are written as markdown with YAML frontmatter, regex patterns match specific events, and block actions include clear messages.')
    assert review.area == m.classify_pattern_area('Hookify rules are written as markdown with YAML frontmatter, regex patterns match specific events, and block actions include clear messages.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_hookify_rules_code('Hookify rules are written as markdown with YAML frontmatter, regex patterns match specific events, and block actions include clear messages.')
    out = m.format_review(review)
    assert "# Hookify Rules Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['hookify rules written without yaml frontmatter', 'regex patterns matching too broadly and catching unintended events', 'block actions without a clear explanatory message', 'warn used when blocking is the appropriate action', 'sensitive paths exempted from hookify rules', 'hookify rules without an explicit event type'])
    review = m.review_hookify_rules_code(code)
    assert set(review.anti_patterns) == {'exempt_sensitive', 'warn_when_block', 'block_without_message', 'no_event_type', 'no_frontmatter', 'match_too_broad'}


def test_hookify_rules_patterns_rule_creation_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_rule_creation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_rule_creation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_yaml_frontmatter_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_yaml_frontmatter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_yaml_frontmatter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_event_matching_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_event_matching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_event_matching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_warn_vs_block_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_warn_vs_block_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_warn_vs_block_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_pattern_guardrails_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_pattern_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_pattern_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_config_management_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_config_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_config_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_anti_no_frontmatter_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_anti_no_frontmatter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_anti_no_frontmatter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_anti_match_too_broad_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_anti_match_too_broad_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_anti_match_too_broad_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_anti_block_without_message_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_anti_block_without_message_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_anti_block_without_message_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_anti_warn_when_block_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_anti_warn_when_block_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_anti_warn_when_block_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_anti_exempt_sensitive_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_anti_exempt_sensitive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_anti_exempt_sensitive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hookify_rules_patterns_anti_no_event_type_decision():
    import capri_runtime.hookify_rules_patterns as m
    r1 = m.hookify_rules_patterns_anti_no_event_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hookify_rules_patterns_anti_no_event_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
