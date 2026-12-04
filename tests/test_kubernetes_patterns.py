import dataclasses

import pytest

from capri_runtime.kubernetes_patterns import (
    AREA_WORKLOADS, AREA_PROBES, AREA_RESOURCES, AREA_RBAC,
    AREA_CONFIG, AREA_AUTOSCALING, AREA_DEBUGGING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    K8sReview, review_k8s_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 7
        assert set(PATTERN_AREAS) == {
            AREA_WORKLOADS, AREA_PROBES, AREA_RESOURCES, AREA_RBAC,
            AREA_CONFIG, AREA_AUTOSCALING, AREA_DEBUGGING,
        }

    def test_workloads(self):
        assert classify_pattern_area("deployment workload service ingress job cronjob rollout replicas") == AREA_WORKLOADS

    def test_probes(self):
        assert classify_pattern_area("probe liveness readiness startup probe failurethreshold periodseconds") == AREA_PROBES

    def test_resources(self):
        assert classify_pattern_area("resource requests limits resource management oom") == AREA_RESOURCES

    def test_rbac(self):
        assert classify_pattern_area("rbac serviceaccount role rolebinding least privilege clusterrole token automount") == AREA_RBAC

    def test_config(self):
        assert classify_pattern_area("configmap secret envfrom config secret management sealed secrets") == AREA_CONFIG

    def test_autoscaling(self):
        assert classify_pattern_area("autoscaling hpa horizontal pod autoscaler pod disruption budget pdb minreplicas") == AREA_AUTOSCALING

    def test_debugging(self):
        assert classify_pattern_area("debugging kubectl logs describe events port-forward crashloopbackoff pod churn") == AREA_DEBUGGING

    def test_default_workloads(self):
        assert classify_pattern_area("some unrelated topic") == AREA_WORKLOADS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_workloads_idiom(self):
        assert "RollingUpdate" in select_idiom(AREA_WORKLOADS)

    def test_probes_idiom(self):
        assert "startupProbe" in select_idiom(AREA_PROBES)

    def test_rbac_idiom(self):
        assert "ServiceAccount" in select_idiom(AREA_RBAC)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_WORKLOADS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "latest_tag", "running_as_root", "no_resource_limits",
            "plaintext_secrets_configmap", "cluster_admin_app",
            "pdb_min_available_zero", "job_restart_always",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "kind: Deployment\n"
            "containers:\n"
            "  - name: app\n"
            "    image: ghcr.io/org/myapp:1.4.2\n"
            "    resources:\n"
            "      requests:\n"
            "        cpu: \"100m\"\n"
            "        memory: \"128Mi\"\n"
            "      limits:\n"
            "        cpu: \"500m\"\n"
            "        memory: \"256Mi\"\n"
        )
        assert detect_anti_pattern(code) == []

    def test_latest_tag(self):
        code = "kind: Deployment\nimage: myapp:latest\n"
        assert "latest_tag" in detect_anti_pattern(code)

    def test_pinned_tag_not_flagged(self):
        code = "kind: Deployment\nimage: ghcr.io/org/myapp:1.4.2\n"
        assert "latest_tag" not in detect_anti_pattern(code)

    def test_running_as_root(self):
        code = "securityContext: {}\n"
        assert "running_as_root" in detect_anti_pattern(code)

    def test_non_root_not_flagged(self):
        code = "securityContext:\n  runAsNonRoot: true\n  runAsUser: 1001\n"
        assert "running_as_root" not in detect_anti_pattern(code)

    def test_no_resource_limits(self):
        code = "kind: Deployment\ncontainers:\n  - name: app\n    image: myapp:1.0.0\n"
        assert "no_resource_limits" in detect_anti_pattern(code)

    def test_with_resources_not_flagged(self):
        code = "kind: Deployment\ncontainers:\n  - name: app\n    resources:\n      limits:\n        memory: 256Mi\n"
        assert "no_resource_limits" not in detect_anti_pattern(code)

    def test_plaintext_secrets_configmap(self):
        code = "kind: ConfigMap\ndata:\n  DB_PASSWORD: \"mysecretpassword\"\n"
        assert "plaintext_secrets_configmap" in detect_anti_pattern(code)

    def test_configmap_without_secret_not_flagged(self):
        code = "kind: ConfigMap\ndata:\n  LOG_LEVEL: info\n"
        assert "plaintext_secrets_configmap" not in detect_anti_pattern(code)

    def test_cluster_admin_app(self):
        code = "kind: ClusterRoleBinding\nroleRef:\n  name: cluster-admin\n"
        assert "cluster_admin_app" in detect_anti_pattern(code)

    def test_pdb_min_available_zero(self):
        code = "kind: PodDisruptionBudget\nspec:\n  minAvailable: 0\n"
        assert "pdb_min_available_zero" in detect_anti_pattern(code)

    def test_job_restart_always(self):
        code = "kind: Job\nspec:\n  restartPolicy: Always\n"
        assert "job_restart_always" in detect_anti_pattern(code)

    def test_job_onfailure_not_flagged(self):
        code = "kind: Job\nspec:\n  restartPolicy: OnFailure\n"
        assert "job_restart_always" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "kind: Deployment\n"
            "containers:\n"
            "  - name: app\n"
            "    image: myapp:latest\n"
        )
        review = review_k8s_code(code)
        assert review.area == AREA_WORKLOADS
        assert "latest_tag" in review.anti_patterns
        assert "no_resource_limits" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "kind: Deployment\n"
            "containers:\n"
            "  - name: app\n"
            "    image: ghcr.io/org/myapp:1.4.2\n"
            "    resources:\n"
            "      requests:\n"
            "        cpu: \"100m\"\n"
            "        memory: \"128Mi\"\n"
            "      limits:\n"
            "        cpu: \"500m\"\n"
            "        memory: \"256Mi\"\n"
        )
        review = review_k8s_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_k8s_code("kind: Deployment\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_k8s_code("probe liveness readiness startup probe periodseconds")
        assert review.area == AREA_PROBES
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = K8sReview(
            area=AREA_RESOURCES,
            anti_patterns=("no_resource_limits",),
            idiom="Set requests and limits on every container",
        )
        text = format_review(review)
        assert "Kubernetes Pattern Review" in text
        assert "resource_management" in text
        assert "no_resource_limits" in text
        assert "Set requests and limits" in text

    def test_format_review_no_anti_patterns(self):
        review = K8sReview(area=AREA_RBAC, anti_patterns=(), idiom="least-privilege RBAC")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_kubernetes_patterns_workloads_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_workloads_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_workloads_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_probes_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_probes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_probes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_resource_management_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_resource_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_resource_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_rbac_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_rbac_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_rbac_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_config_secrets_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_config_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_config_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_autoscaling_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_autoscaling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_autoscaling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_debugging_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_debugging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_debugging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_anti_latest_tag_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_anti_latest_tag_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_anti_latest_tag_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_anti_running_as_root_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_anti_running_as_root_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_anti_running_as_root_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_anti_no_resource_limits_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_anti_no_resource_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_anti_no_resource_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_anti_plaintext_secrets_configmap_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_anti_plaintext_secrets_configmap_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_anti_plaintext_secrets_configmap_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_anti_cluster_admin_app_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_anti_cluster_admin_app_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_anti_cluster_admin_app_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_anti_pdb_min_available_zero_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_anti_pdb_min_available_zero_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_anti_pdb_min_available_zero_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kubernetes_patterns_anti_job_restart_always_decision():
    import capri_runtime.kubernetes_patterns as m
    r1 = m.kubernetes_patterns_anti_job_restart_always_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kubernetes_patterns_anti_job_restart_always_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
