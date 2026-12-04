import dataclasses

import pytest

from capri_runtime.docker_patterns import (
    AREA_COMPOSE, AREA_DOCKERFILE, AREA_NETWORKING,
    AREA_VOLUMES, AREA_SECURITY, AREA_DEBUGGING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    DockerReview, review_docker_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 6
        assert set(PATTERN_AREAS) == {
            AREA_COMPOSE, AREA_DOCKERFILE, AREA_NETWORKING,
            AREA_VOLUMES, AREA_SECURITY, AREA_DEBUGGING,
        }

    def test_compose(self):
        assert classify_pattern_area("compose docker-compose services override file target healthcheck") == AREA_COMPOSE

    def test_dockerfile(self):
        assert classify_pattern_area("dockerfile multi-stage from user minimal image base image") == AREA_DOCKERFILE

    def test_networking(self):
        assert classify_pattern_area("networking service discovery custom network ports exposing") == AREA_NETWORKING

    def test_volumes(self):
        assert classify_pattern_area("volume volumes named volume bind mount anonymous volume persistent") == AREA_VOLUMES

    def test_security(self):
        assert classify_pattern_area("security hardening non-root capabilities secret read-only") == AREA_SECURITY

    def test_debugging(self):
        assert classify_pattern_area("debugging logs exec inspect network diagnostics prune") == AREA_DEBUGGING

    def test_default_compose(self):
        assert classify_pattern_area("some unrelated topic") == AREA_COMPOSE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_compose_idiom(self):
        assert "multi-stage" in select_idiom(AREA_COMPOSE)

    def test_security_idiom(self):
        assert "capabilities" in select_idiom(AREA_SECURITY).lower()

    def test_dockerfile_idiom(self):
        assert "non-root" in select_idiom(AREA_DOCKERFILE).lower()

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_COMPOSE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "compose_in_production", "data_without_volumes",
            "running_as_root", "latest_tag", "giant_container",
            "secrets_in_compose",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "FROM node:22-alpine AS production\n"
            "RUN addgroup -g 1001 -S app && adduser -S app -u 1001\n"
            "USER app\n"
            "COPY --from=build /app/dist ./dist\n"
        )
        assert detect_anti_pattern(code) == []

    def test_compose_in_production(self):
        code = "# production workload\ndocker compose up -d\n"
        assert "compose_in_production" in detect_anti_pattern(code)

    def test_compose_dev_not_flagged(self):
        code = "# dev workload\ndocker compose up\n"
        assert "compose_in_production" not in detect_anti_pattern(code)

    def test_data_without_volumes(self):
        code = "POSTGRES_DATA=/var/lib/postgresql/data\n"
        assert "data_without_volumes" in detect_anti_pattern(code)

    def test_data_with_volume_not_flagged(self):
        code = "volumes:\n  pgdata:/var/lib/postgresql/data\n"
        assert "data_without_volumes" not in detect_anti_pattern(code)

    def test_running_as_root(self):
        code = "FROM node:22-alpine\nUSER root\n"
        assert "running_as_root" in detect_anti_pattern(code)

    def test_non_root_user_not_flagged(self):
        code = "FROM node:22-alpine\nRUN adduser -S app -u 1001\nUSER app\n"
        assert "running_as_root" not in detect_anti_pattern(code)

    def test_latest_tag(self):
        code = "FROM node:latest\n"
        assert "latest_tag" in detect_anti_pattern(code)

    def test_pinned_tag_not_flagged(self):
        code = "FROM node:22-alpine\n"
        assert "latest_tag" not in detect_anti_pattern(code)

    def test_giant_container(self):
        code = "# one giant container with all services\n"
        assert "giant_container" in detect_anti_pattern(code)

    def test_secrets_in_compose(self):
        code = "# docker-compose.yml\nAPI_KEY=sk-proj-xxxxx\n"
        assert "secrets_in_compose" in detect_anti_pattern(code)

    def test_quoted_secret_in_compose(self):
        code = "# docker-compose.yml\nAPI_KEY=\"sk-proj-xxxxx\"\n"
        assert "secrets_in_compose" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "FROM node:latest\n"
            "USER root\n"
            "# one giant container with all services\n"
        )
        review = review_docker_code(code)
        assert review.area == AREA_DOCKERFILE
        assert "latest_tag" in review.anti_patterns
        assert "running_as_root" in review.anti_patterns
        assert "giant_container" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "FROM node:22-alpine AS production\n"
            "RUN addgroup -g 1001 -S app && adduser -S app -u 1001\n"
            "USER app\n"
            "COPY --from=build /app/dist ./dist\n"
        )
        review = review_docker_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_docker_code("FROM node:22-alpine\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_docker_code("networking service discovery custom network ports")
        assert review.area == AREA_NETWORKING
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = DockerReview(
            area=AREA_VOLUMES,
            anti_patterns=("data_without_volumes",),
            idiom="Use named volumes for data persistence",
        )
        text = format_review(review)
        assert "Docker Pattern Review" in text
        assert "volumes" in text
        assert "data_without_volumes" in text
        assert "Use named volumes" in text

    def test_format_review_no_anti_patterns(self):
        review = DockerReview(area=AREA_COMPOSE, anti_patterns=(), idiom="multi-stage targets")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_docker_patterns_compose_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_compose_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_compose_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_dockerfile_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_dockerfile_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_dockerfile_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_networking_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_networking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_networking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_volumes_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_volumes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_volumes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_security_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_debugging_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_debugging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_debugging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_anti_compose_in_production_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_anti_compose_in_production_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_anti_compose_in_production_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_anti_data_without_volumes_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_anti_data_without_volumes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_anti_data_without_volumes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_anti_running_as_root_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_anti_running_as_root_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_anti_running_as_root_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_anti_latest_tag_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_anti_latest_tag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_anti_latest_tag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_anti_giant_container_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_anti_giant_container_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_anti_giant_container_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docker_patterns_anti_secrets_in_compose_decision():
    import capri_runtime.docker_patterns as m
    r1 = m.docker_patterns_anti_secrets_in_compose_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docker_patterns_anti_secrets_in_compose_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
