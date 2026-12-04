"""Tests for docker_patterns_patterns."""

import pytest

from capri_runtime import docker_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_IMAGE, m.AREA_COMPOSE, m.AREA_VOLUMES,
        m.AREA_SECURITY, m.AREA_NETWORK, m.AREA_STAGING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_IMAGE", "AREA_COMPOSE", "AREA_VOLUMES",
        "AREA_SECURITY", "AREA_NETWORK", "AREA_STAGING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Image build constructs a multi-stage Dockerfile with a slim base image and layer optimization.') == m.AREA_IMAGE
    assert m.classify_pattern_area('Compose orchestration defines services with dependencies and healthchecks.') == m.AREA_COMPOSE
    assert m.classify_pattern_area('Volume management uses named volumes for persistent data across restarts.') == m.AREA_VOLUMES
    assert m.classify_pattern_area('Security hardening runs containers as a non-root user with distroless images.') == m.AREA_SECURITY
    assert m.classify_pattern_area('Networking uses custom compose networks for service isolation and discovery.') == m.AREA_NETWORK
    assert m.classify_pattern_area('Multi-stage builds separate build and runtime stages to minimize image size.') == m.AREA_STAGING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_IMAGE) == m.IDIOMS[m.AREA_IMAGE]
    assert m.select_idiom(m.AREA_COMPOSE) == m.IDIOMS[m.AREA_COMPOSE]
    assert m.select_idiom(m.AREA_VOLUMES) == m.IDIOMS[m.AREA_VOLUMES]
    assert m.select_idiom(m.AREA_SECURITY) == m.IDIOMS[m.AREA_SECURITY]
    assert m.select_idiom(m.AREA_NETWORK) == m.IDIOMS[m.AREA_NETWORK]
    assert m.select_idiom(m.AREA_STAGING) == m.IDIOMS[m.AREA_STAGING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('docker compose used in production without proper orchestration', ['compose_in_prod'])),
        (('data stored in containers without persistent volumes', ['ephemeral_data'])),
        (('containers running as root user', ['root_container'])),
        (('latest base image tags used instead of pinned versions', ['latest_tag'])),
        (('healthcheck instruction omitted from the dockerfile', ['missing_healthcheck'])),
        (('host networking mode used in container configuration', ['host_network'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The container builds a multi-stage image with a non-root user, compose services are wired with healthchecks and networks, and data persists through named volumes.') == []


def test_review_is_frozen_dataclass():
    review = m.review_docker_patterns_code('The container builds a multi-stage image with a non-root user, compose services are wired with healthchecks and networks, and data persists through named volumes.')
    assert review.area == m.classify_pattern_area('The container builds a multi-stage image with a non-root user, compose services are wired with healthchecks and networks, and data persists through named volumes.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_docker_patterns_code('The container builds a multi-stage image with a non-root user, compose services are wired with healthchecks and networks, and data persists through named volumes.')
    out = m.format_review(review)
    assert "# Docker Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['docker compose used in production without proper orchestration', 'data stored in containers without persistent volumes', 'containers running as root user', 'latest base image tags used instead of pinned versions', 'healthcheck instruction omitted from the dockerfile', 'host networking mode used in container configuration'])
    review = m.review_docker_patterns_code(code)
    assert set(review.anti_patterns) == {'ephemeral_data', 'compose_in_prod', 'latest_tag', 'root_container', 'missing_healthcheck', 'host_network'}


def test_docker_patterns_patterns_image_build_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_image_build_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_image_build_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_compose_orchestration_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_compose_orchestration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_compose_orchestration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_volume_management_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_volume_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_volume_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_security_hardening_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_security_hardening_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_security_hardening_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_networking_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_networking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_networking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_multi_stage_builds_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_multi_stage_builds_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_multi_stage_builds_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_anti_compose_in_prod_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_anti_compose_in_prod_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_anti_compose_in_prod_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_anti_ephemeral_data_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_anti_ephemeral_data_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_anti_ephemeral_data_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_anti_root_container_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_anti_root_container_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_anti_root_container_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_anti_latest_tag_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_anti_latest_tag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_anti_latest_tag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_anti_missing_healthcheck_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_anti_missing_healthcheck_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_anti_missing_healthcheck_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_patterns_anti_host_network_decision():
    import capri_runtime.docker_patterns_patterns as m
    r1 = m.docker_patterns_patterns_anti_host_network_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_patterns_anti_host_network_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
