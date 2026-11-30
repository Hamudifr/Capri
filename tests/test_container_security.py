"""Tests for S78 — container & Kubernetes security."""

from __future__ import annotations

import unittest

from capri_runtime.container_security import (
    ContainerImage,
    RBACModel,
    RBACRole,
    RoleBinding,
    Subject,
    PodSpec,
    check_network,
    inspect_image,
    inspect_runtime,
    score_pod,
)


class TestImageInspection(unittest.TestCase):
    def test_safe_image(self) -> None:
        image = ContainerImage("app", "1.0", digest="sha256:abc")
        verdict = inspect_image(image)
        self.assertTrue(verdict.safe)

    def test_risks(self) -> None:
        image = ContainerImage(
            "app", runs_as_root=True,
            capabilities=["CAP_SYS_ADMIN"], has_secrets=True)
        verdict = inspect_image(image)
        self.assertFalse(verdict.safe)
        self.assertIn("runs-as-root", verdict.risks)
        self.assertIn("dangerous-capability:CAP_SYS_ADMIN", verdict.risks)
        self.assertIn("embedded-secrets", verdict.risks)

    def test_mutable_tag(self) -> None:
        image = ContainerImage("app", "latest")
        verdict = inspect_image(image)
        self.assertIn("mutable-tag", verdict.risks)


class TestRuntimeInspection(unittest.TestCase):
    def test_safe_pod(self) -> None:
        pod = PodSpec("web", automount_service_account=False)
        verdict = inspect_runtime(pod)
        self.assertTrue(verdict.safe)

    def test_dangerous_pod(self) -> None:
        pod = PodSpec("db", privileged=True, host_path_mounts=["/var/lib/data"])
        verdict = inspect_runtime(pod)
        self.assertFalse(verdict.safe)
        self.assertIn("privileged-container", verdict.risks)
        self.assertIn("host-path-mount:/var/lib/data", verdict.risks)


class TestRBAC(unittest.TestCase):
    def _model(self) -> RBACModel:
        model = RBACModel()
        model.add_role(RBACRole("reader", [("get", "pods")]))
        model.add_binding(RoleBinding(
            "readers", role=RBACRole("reader", [("get", "pods")]),
            subjects=[Subject("ServiceAccount", "svc-reader")]))
        return model

    def test_allowed(self) -> None:
        model = self._model()
        self.assertTrue(model.can(
            Subject("ServiceAccount", "svc-reader"), "get", "pods"))

    def test_denied(self) -> None:
        model = self._model()
        self.assertFalse(model.can(
            Subject("ServiceAccount", "svc-reader"), "delete", "pods"))
        self.assertFalse(model.can(
            Subject("User", "alice"), "get", "pods"))


class TestNetworkPolicy(unittest.TestCase):
    def test_default_open(self) -> None:
        from capri_runtime.container_security import NetworkPolicyModel
        model = NetworkPolicyModel()
        verdict = check_network(model, "ns1", "ingress", "ns2", "pod1", 80)
        self.assertTrue(verdict.allowed)

    def test_rule_matched(self) -> None:
        from capri_runtime.container_security import (
            NetworkPolicyModel,
            NetworkPolicyRule,
        )
        model = NetworkPolicyModel()
        model.add("ns1", NetworkPolicyRule(
            "ingress", from_namespace="ns2", port=80))
        verdict = check_network(model, "ns1", "ingress", "ns2", "pod1", 80)
        self.assertTrue(verdict.allowed)

    def test_no_matching_rule(self) -> None:
        from capri_runtime.container_security import (
            NetworkPolicyModel,
            NetworkPolicyRule,
        )
        model = NetworkPolicyModel()
        model.add("ns1", NetworkPolicyRule(
            "ingress", from_namespace="other", port=80))
        verdict = check_network(model, "ns1", "ingress", "ns2", "pod1", 80)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "no-matching-rule")


class TestPodPosture(unittest.TestCase):
    def test_low_risk(self) -> None:
        image = ContainerImage("app", "1.0", digest="sha256:abc")
        pod = PodSpec("web")
        posture = score_pod(pod, image, inspect_image(image),
                            inspect_runtime(pod))
        self.assertEqual(posture.risk_level, "low")

    def test_critical_risk(self) -> None:
        image = ContainerImage("app", "1.0", digest="sha256:abc")
        pod = PodSpec("web", privileged=True, host_network=True)
        posture = score_pod(pod, image, inspect_image(image),
                            inspect_runtime(pod))
        self.assertEqual(posture.risk_level, "critical")


if __name__ == "__main__":
    unittest.main()
