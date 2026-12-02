"""Tests for capri_runtime.git_workflow (S377)."""

import dataclasses

import pytest

from capri_runtime.git_workflow import (
    ANTI_PATTERNS,
    BRANCHING_STRATEGIES,
    COMMIT_TYPES,
    bump_version,
    classify_branch,
    decide_merge_or_rebase,
    detect_git_anti_pattern,
    format_report,
    parse_commit,
    plan_git_operation,
    select_branching_strategy,
    validate_commit,
)


class TestSelectBranchingStrategy:
    def test_github_flow_small(self):
        assert select_branching_strategy(3, "continuous") == "github_flow"

    def test_gitflow_large(self):
        assert select_branching_strategy(12, "continuous") == "gitflow"

    def test_gitflow_scheduled(self):
        assert select_branching_strategy(10, "scheduled") == "gitflow"

    def test_trunk_based(self):
        assert select_branching_strategy(6, "multiple_per_day") == "trunk_based"


class TestParseCommit:
    def test_valid_with_scope(self):
        c = parse_commit("feat(auth): add OAuth2 login")
        assert c.type == "feat"
        assert c.scope == "auth"
        assert c.subject == "add OAuth2 login"
        assert c.valid is True

    def test_valid_no_scope(self):
        assert validate_commit("fix(api): handle null response")

    def test_invalid(self):
        assert validate_commit("fixed stuff") is False
        assert validate_commit("WIP") is False
        assert parse_commit("fixed stuff").valid is False

    def test_unknown_type(self):
        assert parse_commit("bogus(x): something").valid is False


class TestClassifyBranch:
    def test_prefixes(self):
        assert classify_branch("feature/user-auth") == "feature"
        assert classify_branch("fix/login-bug") == "fix"
        assert classify_branch("hotfix/critical") == "hotfix"
        assert classify_branch("release/1.2.0") == "release"

    def test_experiment_and_poc(self):
        assert classify_branch("experiment/cache") == "experiment"
        assert classify_branch("poc/graphql") == "experiment"

    def test_other(self):
        assert classify_branch("random-branch") == "other"


class TestMergeOrRebase:
    def test_local_only_rebase(self):
        assert decide_merge_or_rebase(pushed=False, shared=False, protected=False, local_only=True) == "rebase"

    def test_pushed_merge(self):
        assert decide_merge_or_rebase(pushed=True, shared=False, protected=False) == "merge"

    def test_shared_merge(self):
        assert decide_merge_or_rebase(pushed=False, shared=True, protected=False) == "merge"

    def test_protected_merge(self):
        assert decide_merge_or_rebase(pushed=False, shared=False, protected=True) == "merge"


class TestBumpVersion:
    def test_patch(self):
        assert bump_version("1.0.0", "patch") == "1.0.1"

    def test_minor(self):
        assert bump_version("1.0.1", "minor") == "1.1.0"

    def test_major(self):
        assert bump_version("1.1.0", "major") == "2.0.0"

    def test_v_prefix(self):
        assert bump_version("v2.0.0", "patch") == "2.0.1"

    def test_invalid_version(self):
        with pytest.raises(ValueError):
            bump_version("1.0", "patch")

    def test_invalid_change(self):
        with pytest.raises(ValueError):
            bump_version("1.0.0", "nope")


class TestDetectAntiPattern:
    def test_direct_to_main(self):
        assert detect_git_anti_pattern("commit to main directly") == ["commit_direct_to_main"]

    def test_secrets(self):
        assert detect_git_anti_pattern("add .env to repo") == ["commit_secrets"]

    def test_clean(self):
        assert detect_git_anti_pattern("clean commit") == []


class TestPlan:
    def test_plan(self):
        plan = plan_git_operation(
            team_size=5, release_cadence="continuous",
            commit_message="feat(auth): add SSO", branch_name="feature/sso",
            version="1.0.0", change="minor",
        )
        assert plan.strategy == "github_flow"
        assert plan.commit_valid is True
        assert plan.branch_kind == "feature"
        assert plan.merge_or_rebase == "merge"
        assert plan.new_version == "1.1.0"
        text = format_report(plan)
        assert "Git Workflow Plan" in text
        assert "strategy: github_flow" in text
        assert "new version: 1.1.0" in text


class TestConstants:
    def test_tables_populated(self):
        assert len(BRANCHING_STRATEGIES) == 3
        assert "feat" in COMMIT_TYPES and "revert" in COMMIT_TYPES
        assert len(ANTI_PATTERNS) >= 6


class TestFrozen:
    def test_plan_frozen(self):
        plan = plan_git_operation(
            team_size=5, release_cadence="continuous",
            commit_message="feat: x", branch_name="feature/x",
            version="1.0.0", change="patch",
        )
        with pytest.raises(dataclasses.FrozenInstanceError):
            plan.strategy = "x"
