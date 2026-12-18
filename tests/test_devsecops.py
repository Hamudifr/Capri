"""Tests for S66 — DevSecOps."""

from __future__ import annotations

import unittest

from capri_runtime.devsecops import (
    Change,
    DeploymentGate,
    Gate,
    Pipeline,
    run_pipeline,
    scan_iac,
    scan_secrets,
)


class TestPipeline(unittest.TestCase):
    def test_pass_when_all_gates_pass(self) -> None:
        pipeline = Pipeline()
        pipeline.add_gate(Gate("secrets"))
        pipeline.add_gate(Gate("iac"))
        run_pipeline(pipeline, {"secrets": (True, "clean"), "iac": (True, "clean")})
        self.assertEqual(pipeline.status(), "passed")

    def test_fail_on_blocking_gate(self) -> None:
        pipeline = Pipeline()
        pipeline.add_gate(Gate("secrets", blocking=True))
        pipeline.add_gate(Gate("style", blocking=False))
        run_pipeline(pipeline, {
            "secrets": (False, "AKIA123 found"),
            "style": (False, "lint issues"),
        })
        self.assertEqual(pipeline.status(), "failed")

    def test_non_blocking_gate_does_not_fail(self) -> None:
        pipeline = Pipeline()
        pipeline.add_gate(Gate("secrets", blocking=True))
        pipeline.add_gate(Gate("style", blocking=False))
        run_pipeline(pipeline, {"secrets": (True, "clean"), "style": (False, "lint")})
        self.assertEqual(pipeline.status(), "passed")


class TestSecrets(unittest.TestCase):
    def test_detects_secrets(self) -> None:
        scan = scan_secrets(
            "aws_key = 'AKIA1234567890ABCDEF'\n"
            "token = 'ghp_abcdefghijklmnopqrstuvwxyz0123'\n"
        )
        self.assertFalse(scan.clean)
        kinds = [k for k, _ in scan.findings]
        self.assertIn("aws_access_key", kinds)
        self.assertIn("github_token", kinds)

    def test_clean_content(self) -> None:
        self.assertTrue(scan_secrets("just normal code").clean)

    def test_private_key(self) -> None:
        scan = scan_secrets("-----BEGIN RSA PRIVATE KEY-----")
        self.assertFalse(scan.clean)


class TestIaCScan(unittest.TestCase):
    def test_finds_risky_config(self) -> None:
        content = (
            "resource s3_bucket { acl = \"public\" }\n"
            "resource db { encryption = false }\n"
            "resource iam { principal = \"*\" }\n"
            "resource sg { cidr = \"0.0.0.0/0\" }\n"
        )
        scan = scan_iac(content)
        self.assertFalse(scan.clean)
        rules = [r for r, _, _ in scan.findings]
        self.assertIn("publicly exposed resource", rules)
        self.assertIn("encryption disabled", rules)
        self.assertIn("wildcard principal grant", rules)
        self.assertIn("open to all IPs", rules)

    def test_clean_config(self) -> None:
        scan = scan_iac("resource s3_bucket { encryption = true }")
        self.assertTrue(scan.clean)


class TestDeploymentGate(unittest.TestCase):
    def test_critical_requires_approval(self) -> None:
        gate = DeploymentGate()
        change = Change("payments", "critical")
        self.assertFalse(gate.can_deploy(change))
        gate.approve("payments")
        self.assertTrue(gate.can_deploy(change))

    def test_standard_deploys_without_approval(self) -> None:
        gate = DeploymentGate()
        self.assertTrue(gate.can_deploy(Change("web", "standard")))


if __name__ == "__main__":
    unittest.main()
