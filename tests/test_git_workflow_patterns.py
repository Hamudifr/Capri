"""Tests for git_workflow_patterns."""

import pytest

from capri_runtime import git_workflow_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_BRANCH, m.AREA_COMMITS, m.AREA_HISTORY,
        m.AREA_MERGE, m.AREA_CONFLICTS, m.AREA_COLLAB,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_BRANCH", "AREA_COMMITS", "AREA_HISTORY",
        "AREA_MERGE", "AREA_CONFLICTS", "AREA_COLLAB",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Branching strategy uses feature branches with pull requests for changes.') == m.AREA_BRANCH
    assert m.classify_pattern_area('Commit conventions write conventional commit messages with proper hygiene.') == m.AREA_COMMITS
    assert m.classify_pattern_area('History cleanup tidies local commits with rebase and squash before merging.') == m.AREA_HISTORY
    assert m.classify_pattern_area('Merge vs rebase chooses the right integration strategy per context.') == m.AREA_MERGE
    assert m.classify_pattern_area('Conflict resolution resolves conflicts locally and tests before merging.') == m.AREA_CONFLICTS
    assert m.classify_pattern_area('Collaborative flow uses pull requests with code review for team coordination.') == m.AREA_COLLAB


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_BRANCH) == m.IDIOMS[m.AREA_BRANCH]
    assert m.select_idiom(m.AREA_COMMITS) == m.IDIOMS[m.AREA_COMMITS]
    assert m.select_idiom(m.AREA_HISTORY) == m.IDIOMS[m.AREA_HISTORY]
    assert m.select_idiom(m.AREA_MERGE) == m.IDIOMS[m.AREA_MERGE]
    assert m.select_idiom(m.AREA_CONFLICTS) == m.IDIOMS[m.AREA_CONFLICTS]
    assert m.select_idiom(m.AREA_COLLAB) == m.IDIOMS[m.AREA_COLLAB]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('commits made directly to the main branch', ['direct_main'])),
        (('secrets committed to the repository without protection', ['secrets_in_repo'])),
        (('merge conflict markers committed to the repository', ['merge_conflict_commit'])),
        (('force push used on shared branches', ['force_push_shared'])),
        (('changes merged without pull request review', ['no_pr_review'])),
        (('already-pushed shared branches rebased with history rewrite', ['rebase_public'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Changes use feature branches with PRs, commits follow conventions, history is tidied before merge, conflicts are resolved locally, and reviews gate merges.') == []


def test_review_is_frozen_dataclass():
    review = m.review_git_workflow_code('Changes use feature branches with PRs, commits follow conventions, history is tidied before merge, conflicts are resolved locally, and reviews gate merges.')
    assert review.area == m.classify_pattern_area('Changes use feature branches with PRs, commits follow conventions, history is tidied before merge, conflicts are resolved locally, and reviews gate merges.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_git_workflow_code('Changes use feature branches with PRs, commits follow conventions, history is tidied before merge, conflicts are resolved locally, and reviews gate merges.')
    out = m.format_review(review)
    assert "# Git Workflow Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['commits made directly to the main branch', 'secrets committed to the repository without protection', 'merge conflict markers committed to the repository', 'force push used on shared branches', 'changes merged without pull request review', 'already-pushed shared branches rebased with history rewrite'])
    review = m.review_git_workflow_code(code)
    assert set(review.anti_patterns) == {'secrets_in_repo', 'force_push_shared', 'direct_main', 'rebase_public', 'merge_conflict_commit', 'no_pr_review'}


def test_git_workflow_patterns_branching_strategy_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_branching_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_branching_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_commit_conventions_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_commit_conventions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_commit_conventions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_history_cleanup_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_history_cleanup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_history_cleanup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_merge_vs_rebase_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_merge_vs_rebase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_merge_vs_rebase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_conflict_resolution_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_conflict_resolution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_conflict_resolution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_collaborative_flow_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_collaborative_flow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_collaborative_flow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_anti_direct_main_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_anti_direct_main_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_anti_direct_main_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_anti_secrets_in_repo_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_anti_secrets_in_repo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_anti_secrets_in_repo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_anti_merge_conflict_commit_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_anti_merge_conflict_commit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_anti_merge_conflict_commit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_anti_force_push_shared_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_anti_force_push_shared_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_anti_force_push_shared_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_anti_no_pr_review_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_anti_no_pr_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_anti_no_pr_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_git_workflow_patterns_anti_rebase_public_decision():
    import capri_runtime.git_workflow_patterns as m
    r1 = m.git_workflow_patterns_anti_rebase_public_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.git_workflow_patterns_anti_rebase_public_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
