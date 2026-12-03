"""Tests for santa_method_patterns."""

import pytest

from capri_runtime import santa_method_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DUAL, m.AREA_VERDICT, m.AREA_FIX,
        m.AREA_RUBRIC, m.AREA_INDEPENDENCE, m.AREA_ESCALATION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DUAL", "AREA_VERDICT", "AREA_FIX",
        "AREA_RUBRIC", "AREA_INDEPENDENCE", "AREA_ESCALATION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Dual review spawns two independent reviewers with the same rubric.') == m.AREA_DUAL
    assert m.classify_pattern_area('Verdict gate requires both reviewers to pass before the output is nice.') == m.AREA_VERDICT
    assert m.classify_pattern_area('Fix cycle collects every flagged issue and re-runs both reviewers.') == m.AREA_FIX
    assert m.classify_pattern_area('Rubric design builds the evaluation rubric with domain-specific extensions.') == m.AREA_RUBRIC
    assert m.classify_pattern_area('Reviewer independence keeps the reviewers free of any shared context.') == m.AREA_INDEPENDENCE
    assert m.classify_pattern_area('Escalation limit bounds the fix loop with a maximum iteration count.') == m.AREA_ESCALATION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DUAL) == m.IDIOMS[m.AREA_DUAL]
    assert m.select_idiom(m.AREA_VERDICT) == m.IDIOMS[m.AREA_VERDICT]
    assert m.select_idiom(m.AREA_FIX) == m.IDIOMS[m.AREA_FIX]
    assert m.select_idiom(m.AREA_RUBRIC) == m.IDIOMS[m.AREA_RUBRIC]
    assert m.select_idiom(m.AREA_INDEPENDENCE) == m.IDIOMS[m.AREA_INDEPENDENCE]
    assert m.select_idiom(m.AREA_ESCALATION) == m.IDIOMS[m.AREA_ESCALATION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('output reviewed by a single reviewer instead of two independent reviewers', ['single_reviewer'])),
        (('verdict declared nice with only one reviewer passing', ['verdict_bypass'])),
        (('only some of the flagged issues fixed before re-review', ['partial_fix'])),
        (('rubric lacks domain-specific extensions for the task', ['rubric_gap'])),
        (('reviewers share context or prior conclusions with each other', ['shared_context'])),
        (('fix loop continues without a maximum iteration count', ['unbounded_loop'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Spawn two independent reviewers on the same task with no shared context between them; Require both reviewers to pass before the output is considered nice, with no exceptions; Collect every flagged issue, fix them all together, and re-run both reviewers; Design the evaluation rubric first and add domain-specific extensions where relevant; Keep the two reviewers fully independent with no shared context or prior conclusions; Stop the fix loop when the maximum iteration count is exceeded and escalate to the user') == []


def test_review_is_frozen_dataclass():
    review = m.review_santa_method_code('Spawn two independent reviewers on the same task with no shared context between them; Require both reviewers to pass before the output is considered nice, with no exceptions; Collect every flagged issue, fix them all together, and re-run both reviewers; Design the evaluation rubric first and add domain-specific extensions where relevant; Keep the two reviewers fully independent with no shared context or prior conclusions; Stop the fix loop when the maximum iteration count is exceeded and escalate to the user')
    assert review.area == m.classify_pattern_area('Spawn two independent reviewers on the same task with no shared context between them; Require both reviewers to pass before the output is considered nice, with no exceptions; Collect every flagged issue, fix them all together, and re-run both reviewers; Design the evaluation rubric first and add domain-specific extensions where relevant; Keep the two reviewers fully independent with no shared context or prior conclusions; Stop the fix loop when the maximum iteration count is exceeded and escalate to the user')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_santa_method_code('Spawn two independent reviewers on the same task with no shared context between them; Require both reviewers to pass before the output is considered nice, with no exceptions; Collect every flagged issue, fix them all together, and re-run both reviewers; Design the evaluation rubric first and add domain-specific extensions where relevant; Keep the two reviewers fully independent with no shared context or prior conclusions; Stop the fix loop when the maximum iteration count is exceeded and escalate to the user')
    out = m.format_review(review)
    assert "# Santa Method Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['output reviewed by a single reviewer instead of two independent reviewers', 'verdict declared nice with only one reviewer passing', 'only some of the flagged issues fixed before re-review', 'rubric lacks domain-specific extensions for the task', 'reviewers share context or prior conclusions with each other', 'fix loop continues without a maximum iteration count'])
    review = m.review_santa_method_code(code)
    assert set(review.anti_patterns) == {'shared_context', 'partial_fix', 'rubric_gap', 'single_reviewer', 'unbounded_loop', 'verdict_bypass'}
