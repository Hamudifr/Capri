"""Tests for ponytail_patterns."""

import pytest

from capri_runtime import ponytail_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SCOPE, m.AREA_LADDER, m.AREA_REUSE,
        m.AREA_MINIMALISM, m.AREA_CORRECTNESS, m.AREA_SAFEGUARDS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCOPE", "AREA_LADDER", "AREA_REUSE",
        "AREA_MINIMALISM", "AREA_CORRECTNESS", "AREA_SAFEGUARDS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Scope reads the task and lists every place the change must reach before writing any code.') == m.AREA_SCOPE
    assert m.classify_pattern_area('Decision ladder walks the rungs and takes the first option that fully works.') == m.AREA_LADDER
    assert m.classify_pattern_area('Reuse first draws on the codebase, standard library, platform, and installed dependencies before adding new code.') == m.AREA_REUSE
    assert m.classify_pattern_area('Minimal diff strips unrequested abstraction and boilerplate so deletion beats addition.') == m.AREA_MINIMALISM
    assert m.classify_pattern_area('Correctness discipline finishes every needed part, fixes the root cause once, and leaves a small test.') == m.AREA_CORRECTNESS
    assert m.classify_pattern_area('Never cut keeps trust-boundary validation, error handling, security, and accessibility off the chopping block.') == m.AREA_SAFEGUARDS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCOPE) == m.IDIOMS[m.AREA_SCOPE]
    assert m.select_idiom(m.AREA_LADDER) == m.IDIOMS[m.AREA_LADDER]
    assert m.select_idiom(m.AREA_REUSE) == m.IDIOMS[m.AREA_REUSE]
    assert m.select_idiom(m.AREA_MINIMALISM) == m.IDIOMS[m.AREA_MINIMALISM]
    assert m.select_idiom(m.AREA_CORRECTNESS) == m.IDIOMS[m.AREA_CORRECTNESS]
    assert m.select_idiom(m.AREA_SAFEGUARDS) == m.IDIOMS[m.AREA_SAFEGUARDS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('change written without listing every place it must reach', ['scope_skipped'])),
        (('new code written before checking the codebase or standard library', ['ladder_bypassed'])),
        (('new helper or component written when one already exists in the codebase', ['reuse_missed'])),
        (('unrequested abstraction wrapper or boilerplate added for later use', ['bloat_added'])),
        (('bug fixed at the call site instead of once in the shared code', ['root_cause_ignored'])),
        (('trust-boundary validation or security cut to keep the code small', ['safeguard_cut'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility') == []


def test_review_is_frozen_dataclass():
    review = m.review_ponytail_code('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility')
    assert review.area == m.classify_pattern_area('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_ponytail_code('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility')
    out = m.format_review(review)
    assert "# Ponytail Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['change written without listing every place it must reach', 'new code written before checking the codebase or standard library', 'new helper or component written when one already exists in the codebase', 'unrequested abstraction wrapper or boilerplate added for later use', 'bug fixed at the call site instead of once in the shared code', 'trust-boundary validation or security cut to keep the code small'])
    review = m.review_ponytail_code(code)
    assert set(review.anti_patterns) == {'scope_skipped', 'ladder_bypassed', 'root_cause_ignored', 'safeguard_cut', 'bloat_added', 'reuse_missed'}
