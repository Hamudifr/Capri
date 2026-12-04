"""Tests for deployment_patterns_patterns."""

import pytest

from capri_runtime import deployment_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STRATEGY, m.AREA_DOCKERFILE, m.AREA_HEALTH,
        m.AREA_ENV, m.AREA_ROLLBACK, m.AREA_READY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STRATEGY", "AREA_DOCKERFILE", "AREA_HEALTH",
        "AREA_ENV", "AREA_ROLLBACK", "AREA_READY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('choose a rolling, blue-green, or canary strategy') == m.AREA_STRATEGY
    assert m.classify_pattern_area('build a multi-stage dockerfile for the app') == m.AREA_DOCKERFILE
    assert m.classify_pattern_area('add health checks and readiness probes') == m.AREA_HEALTH
    assert m.classify_pattern_area('configure environment-specific settings') == m.AREA_ENV
    assert m.classify_pattern_area('prepare the rollback checklist before release') == m.AREA_ROLLBACK
    assert m.classify_pattern_area('run the production readiness checklist') == m.AREA_READY


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STRATEGY) == m.IDIOMS[m.AREA_STRATEGY]
    assert m.select_idiom(m.AREA_DOCKERFILE) == m.IDIOMS[m.AREA_DOCKERFILE]
    assert m.select_idiom(m.AREA_HEALTH) == m.IDIOMS[m.AREA_HEALTH]
    assert m.select_idiom(m.AREA_ENV) == m.IDIOMS[m.AREA_ENV]
    assert m.select_idiom(m.AREA_ROLLBACK) == m.IDIOMS[m.AREA_ROLLBACK]
    assert m.select_idiom(m.AREA_READY) == m.IDIOMS[m.AREA_READY]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('latest image tags used instead of pinned versions', ['latest_tags'])),
        (('containers running as root in the production image', ['root_container'])),
        (('the healthcheck instruction omitted from the dockerfile', ['no_healthcheck'])),
        (('secrets stored inside the container image', ['secrets_in_image'])),
        (('a release deployed without a rollback plan', ['no_rollback_plan'])),
        (('blue-green traffic switched without verification', ['blue_green_no_verify'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The deployment chooses a strategy, builds a multi-stage image with healthchecks, and runs the readiness checklist before release.') == []


def test_review_is_frozen_dataclass():
    review = m.review_deployment_patterns_code('The deployment chooses a strategy, builds a multi-stage image with healthchecks, and runs the readiness checklist before release.')
    assert review.area == m.classify_pattern_area('The deployment chooses a strategy, builds a multi-stage image with healthchecks, and runs the readiness checklist before release.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_deployment_patterns_code('The deployment chooses a strategy, builds a multi-stage image with healthchecks, and runs the readiness checklist before release.')
    out = m.format_review(review)
    assert "# Deployment Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['latest image tags used instead of pinned versions', 'containers running as root in the production image', 'the healthcheck instruction omitted from the dockerfile', 'secrets stored inside the container image', 'a release deployed without a rollback plan', 'blue-green traffic switched without verification'])
    review = m.review_deployment_patterns_code(code)
    assert set(review.anti_patterns) == {'latest_tags', 'no_rollback_plan', 'no_healthcheck', 'blue_green_no_verify', 'secrets_in_image', 'root_container'}


def test_deployment_patterns_patterns_deploy_strategy_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_deploy_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_deploy_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_dockerfile_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_dockerfile_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_dockerfile_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_health_checks_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_health_checks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_health_checks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_environment_config_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_environment_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_environment_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_rollback_checklist_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_rollback_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_rollback_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_readiness_checklist_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_readiness_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_readiness_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_anti_latest_tags_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_anti_latest_tags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_anti_latest_tags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_anti_root_container_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_anti_root_container_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_anti_root_container_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_anti_no_healthcheck_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_anti_no_healthcheck_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_anti_no_healthcheck_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_anti_secrets_in_image_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_anti_secrets_in_image_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_anti_secrets_in_image_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_anti_no_rollback_plan_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_anti_no_rollback_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_anti_no_rollback_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_patterns_patterns_anti_blue_green_no_verify_decision():
    import capri_runtime.deployment_patterns_patterns as m
    r1 = m.deployment_patterns_patterns_anti_blue_green_no_verify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_patterns_patterns_anti_blue_green_no_verify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
