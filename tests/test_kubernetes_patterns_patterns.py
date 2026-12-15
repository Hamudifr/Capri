"""Tests for kubernetes_patterns_patterns."""

import pytest

from capri_runtime import kubernetes_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_WORKLOADS, m.AREA_RESOURCES, m.AREA_RBAC,
        m.AREA_PROBES, m.AREA_AUTOSCALING, m.AREA_CONFIG,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_WORKLOADS", "AREA_RESOURCES", "AREA_RBAC",
        "AREA_PROBES", "AREA_AUTOSCALING", "AREA_CONFIG",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Workload design selects appropriate controllers for Deployments, StatefulSets, and Jobs.') == m.AREA_WORKLOADS
    assert m.classify_pattern_area('Resource management sets resource requests and limits on every workload.') == m.AREA_RESOURCES
    assert m.classify_pattern_area('RBAC applies least-privilege roles and bindings.') == m.AREA_RBAC
    assert m.classify_pattern_area('Probes configure liveness, readiness, and startup probes on workloads.') == m.AREA_PROBES
    assert m.classify_pattern_area('Autoscaling configures HPA or VPA scaling strategies.') == m.AREA_AUTOSCALING
    assert m.classify_pattern_area('Config and secrets manage configuration through ConfigMaps and Secrets.') == m.AREA_CONFIG


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_WORKLOADS) == m.IDIOMS[m.AREA_WORKLOADS]
    assert m.select_idiom(m.AREA_RESOURCES) == m.IDIOMS[m.AREA_RESOURCES]
    assert m.select_idiom(m.AREA_RBAC) == m.IDIOMS[m.AREA_RBAC]
    assert m.select_idiom(m.AREA_PROBES) == m.IDIOMS[m.AREA_PROBES]
    assert m.select_idiom(m.AREA_AUTOSCALING) == m.IDIOMS[m.AREA_AUTOSCALING]
    assert m.select_idiom(m.AREA_CONFIG) == m.IDIOMS[m.AREA_CONFIG]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('latest image tags used in deployments', ['latest_tag'])),
        (('probe configuration omitted from workload manifests', ['missing_probes'])),
        (('containers running as root in pod specs', ['root_container'])),
        (('resource requests and limits omitted from pod specs', ['missing_resource_limits'])),
        (('rbac roles granted with excessive privileges', ['over_privileged_rbac'])),
        (('configuration stored in environment variables instead of configmaps', ['config_in_env'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Kubernetes manifests pin image tags, set resource limits, apply least-privilege RBAC, configure probes, enable autoscaling, and manage config through ConfigMaps and Secrets.') == []


def test_review_is_frozen_dataclass():
    review = m.review_kubernetes_patterns_code('Kubernetes manifests pin image tags, set resource limits, apply least-privilege RBAC, configure probes, enable autoscaling, and manage config through ConfigMaps and Secrets.')
    assert review.area == m.classify_pattern_area('Kubernetes manifests pin image tags, set resource limits, apply least-privilege RBAC, configure probes, enable autoscaling, and manage config through ConfigMaps and Secrets.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_kubernetes_patterns_code('Kubernetes manifests pin image tags, set resource limits, apply least-privilege RBAC, configure probes, enable autoscaling, and manage config through ConfigMaps and Secrets.')
    out = m.format_review(review)
    assert "# Kubernetes Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['latest image tags used in deployments', 'probe configuration omitted from workload manifests', 'containers running as root in pod specs', 'resource requests and limits omitted from pod specs', 'rbac roles granted with excessive privileges', 'configuration stored in environment variables instead of configmaps'])
    review = m.review_kubernetes_patterns_code(code)
    assert set(review.anti_patterns) == {'missing_probes', 'over_privileged_rbac', 'latest_tag', 'config_in_env', 'root_container', 'missing_resource_limits'}


def test_kubernetes_patterns_patterns_workload_design_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_workload_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_workload_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_resource_management_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_resource_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_resource_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_rbac_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_rbac_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_rbac_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_probes_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_probes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_probes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_autoscaling_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_autoscaling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_autoscaling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_config_secrets_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_config_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_config_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_anti_latest_tag_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_anti_latest_tag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_anti_latest_tag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_anti_missing_probes_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_anti_missing_probes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_anti_missing_probes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_anti_root_container_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_anti_root_container_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_anti_root_container_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_anti_missing_resource_limits_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_anti_missing_resource_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_anti_missing_resource_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_anti_over_privileged_rbac_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_anti_over_privileged_rbac_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_anti_over_privileged_rbac_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_patterns_anti_config_in_env_decision():
    import capri_runtime.kubernetes_patterns_patterns as m
    r1 = m.kubernetes_patterns_patterns_anti_config_in_env_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_patterns_anti_config_in_env_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
