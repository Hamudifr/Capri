"""Tests for uncloud_patterns."""

import pytest

from capri_runtime import uncloud_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_CLI, m.AREA_MACHINES, m.AREA_SERVICES,
        m.AREA_NETWORK, m.AREA_COMPOSE, m.AREA_DNS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CLI", "AREA_MACHINES", "AREA_SERVICES",
        "AREA_NETWORK", "AREA_COMPOSE", "AREA_DNS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('use the uc cli for every resource operation') == m.AREA_CLI
    assert m.classify_pattern_area('peer and connect machines before deploying services') == m.AREA_MACHINES
    assert m.classify_pattern_area('manage and restart services through the platform') == m.AREA_SERVICES
    assert m.classify_pattern_area('publish ports with the host port syntax') == m.AREA_NETWORK
    assert m.classify_pattern_area('declare the compose extensions for a deployable unit') == m.AREA_COMPOSE
    assert m.classify_pattern_area('provision dns from generated caddyfile templates') == m.AREA_DNS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_CLI) == m.IDIOMS[m.AREA_CLI]
    assert m.select_idiom(m.AREA_MACHINES) == m.IDIOMS[m.AREA_MACHINES]
    assert m.select_idiom(m.AREA_SERVICES) == m.IDIOMS[m.AREA_SERVICES]
    assert m.select_idiom(m.AREA_NETWORK) == m.IDIOMS[m.AREA_NETWORK]
    assert m.select_idiom(m.AREA_COMPOSE) == m.IDIOMS[m.AREA_COMPOSE]
    assert m.select_idiom(m.AREA_DNS) == m.IDIOMS[m.AREA_DNS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('the caddyfile is edited directly on the running host', ['caddyfile_edited_directly'])),
        (('raw docker commands run instead of uc-managed operations', ['raw_docker_commands'])),
        (('a port range is published with unsupported syntax', ['bad_port_syntax'])),
        (('a mutable tag is redeployed to the service', ['immutable_redeploy'])),
        (('the required x-ports extension is omitted from the compose file', ['missing_extensions'])),
        (('dns placeholder substitution missing leaving empty domains', ['dns_placeholder_missing'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The uc cli manages machines and services, with ports published one per flag and caddy generated from templates.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_uncloud_code('The uc cli manages machines and services, with ports published one per flag and caddy generated from templates.')
    assert review.area == m.classify_pattern_area('The uc cli manages machines and services, with ports published one per flag and caddy generated from templates.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_uncloud_code('The uc cli manages machines and services, with ports published one per flag and caddy generated from templates.')
    out = m.format_review(review)
    assert "# Uncloud Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['the caddyfile is edited directly on the running host', 'raw docker commands run instead of uc-managed operations', 'a port range is published with unsupported syntax', 'a mutable tag is redeployed to the service', 'the required x-ports extension is omitted from the compose file', 'dns placeholder substitution missing leaving empty domains'])
    review = m.review_uncloud_code(code)
    assert set(review.anti_patterns) == {'missing_extensions', 'dns_placeholder_missing', 'bad_port_syntax', 'immutable_redeploy', 'raw_docker_commands', 'caddyfile_edited_directly'}


def test_uncloud_patterns_cli_entrypoints_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_cli_entrypoints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_cli_entrypoints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_machine_lifecycle_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_machine_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_machine_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_service_lifecycle_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_service_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_service_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_network_exposure_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_network_exposure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_network_exposure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_compose_extensions_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_compose_extensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_compose_extensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_dns_provisioning_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_dns_provisioning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_dns_provisioning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_anti_caddyfile_edited_directly_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_anti_caddyfile_edited_directly_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_anti_caddyfile_edited_directly_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_anti_raw_docker_commands_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_anti_raw_docker_commands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_anti_raw_docker_commands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_anti_bad_port_syntax_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_anti_bad_port_syntax_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_anti_bad_port_syntax_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_anti_immutable_redeploy_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_anti_immutable_redeploy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_anti_immutable_redeploy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_anti_missing_extensions_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_anti_missing_extensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_anti_missing_extensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_uncloud_patterns_anti_dns_placeholder_missing_decision():
    import capri_runtime.uncloud_patterns as m
    r1 = m.uncloud_patterns_anti_dns_placeholder_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.uncloud_patterns_anti_dns_placeholder_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
