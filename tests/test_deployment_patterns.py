"""Tests for the deployment patterns runtime module (S435)."""

from capri_runtime.deployment_patterns import (
    AREA_BLUE_GREEN, AREA_CANARY, AREA_CICD, AREA_DOCKER, AREA_HEALTH,
    AREA_ROLLBACK, AREA_ROLLING, ANTI_PATTERNS, PATTERN_AREAS,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_deployment_code, select_idiom,
)

AREAS = {
    AREA_ROLLING, AREA_BLUE_GREEN, AREA_CANARY, AREA_DOCKER,
    AREA_CICD, AREA_HEALTH, AREA_ROLLBACK,
}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_rolling(self):
        assert classify_pattern_area("rolling deployment strategy") == AREA_ROLLING

    def test_classify_blue_green(self):
        assert classify_pattern_area("blue-green deployment") == AREA_BLUE_GREEN

    def test_classify_canary(self):
        assert classify_pattern_area("canary deployment") == AREA_CANARY

    def test_classify_docker(self):
        assert classify_pattern_area("multi-stage Dockerfiles") == AREA_DOCKER

    def test_classify_cicd(self):
        assert classify_pattern_area("CI/CD pipeline") == AREA_CICD

    def test_classify_health(self):
        assert classify_pattern_area("health endpoints and probes") == AREA_HEALTH

    def test_classify_rollback(self):
        assert classify_pattern_area("rollback strategy") == AREA_ROLLBACK

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_ROLLING


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_ROLLING)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_running_as_root(self):
        code = "FROM node:20\nUSER root\nCOPY . .\n"
        assert "running_as_root" in detect_anti_pattern(code)

    def test_latest_tags(self):
        code = "FROM node:latest\nCOPY . .\n"
        assert "latest_tags" in detect_anti_pattern(code)

    def test_specific_tag_clean(self):
        code = "FROM node:20\nCOPY . .\n"
        assert "latest_tags" not in detect_anti_pattern(code)

    def test_single_copy_layer(self):
        code = "FROM python:3.12\nCOPY . .\nCMD ['python']\n"
        assert "single_copy_layer" in detect_anti_pattern(code)

    def test_dev_deps_in_prod(self):
        code = "FROM node:20\nRUN npm install --save-dev\nRUN npm run build\n"
        assert "dev_deps_in_prod" in detect_anti_pattern(code)

    def test_secrets_in_image(self):
        code = "FROM node:20\nENV API_KEY=supersecretvalue123\n"
        assert "secrets_in_image" in detect_anti_pattern(code)

    def test_missing_healthcheck(self):
        code = "FROM node:20\nUSER app\nCOPY . .\nCMD ['node']\n"
        assert "missing_healthcheck" in detect_anti_pattern(code)

    def test_healthcheck_present_clean(self):
        code = "FROM node:20\nUSER app\nCOPY . .\nHEALTHCHECK CMD node health.js\n"
        assert "missing_healthcheck" not in detect_anti_pattern(code)

    def test_no_rollback_strategy(self):
        code = "pipeline:\n  stages:\n    - deploy_prod\n"
        assert "no_rollback_strategy" in detect_anti_pattern(code)

    def test_backward_incompatible_rolling(self):
        code = "rolling deploy with a breaking schema change\n"
        assert "backward_incompatible_rolling" in detect_anti_pattern(code)

    def test_clean_code_no_anti(self):
        code = ("FROM node:20\nUSER app\nCOPY package*.json ./\n"
                "RUN npm ci --omit=dev\nCOPY . .\nHEALTHCHECK CMD node health.js\n")
        assert detect_anti_pattern(code) == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_deployment_code("FROM node:20\nUSER app\nCOPY . .\nHEALTHCHECK CMD node health.js\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_deployment_code("FROM node:20\nUSER app\nCOPY . .\nHEALTHCHECK CMD node health.js\n")
        try:
            rv.area = AREA_DOCKER
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_deployment_code("FROM node:latest\nCOPY . .\n")
        assert "latest_tags" in rv.anti_patterns

    def test_format_review(self):
        rv = review_deployment_code("FROM node:20\nUSER app\nCOPY . .\nHEALTHCHECK CMD node health.js\n")
        text = format_review(rv)
        assert "Deployment Pattern Review" in text
        assert rv.area in text


def test_deployment_patterns_rolling_deployment_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_rolling_deployment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_rolling_deployment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_blue_green_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_blue_green_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_blue_green_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_canary_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_canary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_canary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_docker_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_docker_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_docker_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_ci_cd_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_ci_cd_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_ci_cd_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_health_checks_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_health_checks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_health_checks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_rollback_strategy_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_rollback_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_rollback_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_running_as_root_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_running_as_root_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_running_as_root_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_latest_tags_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_latest_tags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_latest_tags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_single_copy_layer_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_single_copy_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_single_copy_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_dev_deps_in_prod_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_dev_deps_in_prod_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_dev_deps_in_prod_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_secrets_in_image_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_secrets_in_image_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_secrets_in_image_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_missing_healthcheck_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_missing_healthcheck_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_missing_healthcheck_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_no_rollback_strategy_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_no_rollback_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_no_rollback_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_anti_backward_incompatible_rolling_decision():
    import capri_runtime.deployment_patterns as m
    r1 = m.deployment_patterns_anti_backward_incompatible_rolling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_anti_backward_incompatible_rolling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
