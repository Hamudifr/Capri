"""Tests for jira_integration_patterns."""

import pytest

from capri_runtime import jira_integration_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_RETRIEVE, m.AREA_STATUS, m.AREA_COMMENTS,
        m.AREA_TRANSITIONS, m.AREA_LINKING, m.AREA_SCOPE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_RETRIEVE", "AREA_STATUS", "AREA_COMMENTS",
        "AREA_TRANSITIONS", "AREA_LINKING", "AREA_SCOPE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Ticket retrieval fetches and analyzes Jira tickets for requirements and scope.') == m.AREA_RETRIEVE
    assert m.classify_pattern_area('Status updates updates ticket status as you go during the work.') == m.AREA_STATUS
    assert m.classify_pattern_area('Commenting adds concise but informative comments on tickets.') == m.AREA_COMMENTS
    assert m.classify_pattern_area('Issue transitions transitions issues through workflow states.') == m.AREA_TRANSITIONS
    assert m.classify_pattern_area('Linking links to PRs and test reports instead of copying content.') == m.AREA_LINKING
    assert m.classify_pattern_area('Scope clarification checks linked issues and clarifies vague acceptance criteria.') == m.AREA_SCOPE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_RETRIEVE) == m.IDIOMS[m.AREA_RETRIEVE]
    assert m.select_idiom(m.AREA_STATUS) == m.IDIOMS[m.AREA_STATUS]
    assert m.select_idiom(m.AREA_COMMENTS) == m.IDIOMS[m.AREA_COMMENTS]
    assert m.select_idiom(m.AREA_TRANSITIONS) == m.IDIOMS[m.AREA_TRANSITIONS]
    assert m.select_idiom(m.AREA_LINKING) == m.IDIOMS[m.AREA_LINKING]
    assert m.select_idiom(m.AREA_SCOPE) == m.IDIOMS[m.AREA_SCOPE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('jira updates batched all at once at the end instead of as you go', ['batch_update'])),
        (('overly verbose comments on jira tickets', ['verbose_comments'])),
        (('content copied into jira instead of linked to external resources', ['copy_instead_link'])),
        (('input needed from others without using @mentions', ['no_mention'])),
        (('linked issues not checked before starting work', ['skip_linked'])),
        (('code written with vague acceptance criteria without clarification', ['vague_ac_code'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Jira tickets are retrieved and analyzed, status updates happen as work progresses, comments are concise, and content is linked instead of copied.') == []


def test_review_is_frozen_dataclass():
    review = m.review_jira_integration_code('Jira tickets are retrieved and analyzed, status updates happen as work progresses, comments are concise, and content is linked instead of copied.')
    assert review.area == m.classify_pattern_area('Jira tickets are retrieved and analyzed, status updates happen as work progresses, comments are concise, and content is linked instead of copied.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_jira_integration_code('Jira tickets are retrieved and analyzed, status updates happen as work progresses, comments are concise, and content is linked instead of copied.')
    out = m.format_review(review)
    assert "# Jira Integration Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['jira updates batched all at once at the end instead of as you go', 'overly verbose comments on jira tickets', 'content copied into jira instead of linked to external resources', 'input needed from others without using @mentions', 'linked issues not checked before starting work', 'code written with vague acceptance criteria without clarification'])
    review = m.review_jira_integration_code(code)
    assert set(review.anti_patterns) == {'verbose_comments', 'vague_ac_code', 'batch_update', 'skip_linked', 'no_mention', 'copy_instead_link'}


def test_jira_integration_patterns_ticket_retrieval_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_ticket_retrieval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_ticket_retrieval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_status_updates_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_status_updates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_status_updates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_commenting_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_commenting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_commenting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_issue_transitions_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_issue_transitions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_issue_transitions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_linking_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_linking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_linking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_scope_clarification_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_scope_clarification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_scope_clarification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_anti_batch_update_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_anti_batch_update_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_anti_batch_update_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_anti_verbose_comments_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_anti_verbose_comments_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_anti_verbose_comments_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_anti_copy_instead_link_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_anti_copy_instead_link_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_anti_copy_instead_link_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_anti_no_mention_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_anti_no_mention_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_anti_no_mention_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_anti_skip_linked_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_anti_skip_linked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_anti_skip_linked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jira_integration_patterns_anti_vague_ac_code_decision():
    import capri_runtime.jira_integration_patterns as m
    r1 = m.jira_integration_patterns_anti_vague_ac_code_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jira_integration_patterns_anti_vague_ac_code_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
