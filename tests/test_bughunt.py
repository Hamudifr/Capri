"""Tests for the distill bughunt slice (host-injected, no router coupling)."""
from __future__ import annotations

import json
import os
import tempfile
import unittest

from bughunt import BugHunt


def _hunt(tmp: str, **kw) -> BugHunt:
    kw.setdefault("root", tmp)
    kw.setdefault("results_path", os.path.join(tmp, "results.jsonl"))
    kw.setdefault("skills_dir", os.path.join(tmp, "skills"))
    kw.setdefault("core_modules", [])
    return BugHunt(**kw)


class BugHuntSliceTests(unittest.TestCase):
    def test_empty_defaults_claim_no_engine_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = _hunt(tmp).run()
            self.assertEqual(report["finding_count"], 0)
            self.assertTrue(report["persisted"])

    def test_injected_engine_contract_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            hunt = _hunt(
                tmp,
                engine_map={"demo": ("json", "dumps")},
                default_params={"demo": {"obj": None, "nope": 1}},
            )
            findings = hunt._check_engine_contracts()
            self.assertEqual(len(findings), 1)
            self.assertIn("nope", findings[0]["evidence"])

    def test_missing_engine_module_is_high_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            hunt = _hunt(tmp, engine_map={"x": ("no_such_module_xyz", "f")})
            findings = hunt._check_engine_contracts()
            self.assertEqual(findings[0]["severity"], "high")

    def test_memory_integrity_opt_in_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_hunt(tmp)._check_memory_integrity(), [])
            with open(os.path.join(tmp, "ledger.jsonl"), "w") as f:
                f.write(json.dumps({"ok": True}) + "\nnot json\n")
            hunt = _hunt(tmp, memory_files=(("ledger.jsonl", "ledger"),))
            findings = hunt._check_memory_integrity()
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0]["line"], 2)

    def test_skill_validity_flags_bad_frontmatter(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = os.path.join(tmp, "skills", "demo-skill")
            os.makedirs(skill)
            with open(os.path.join(skill, "SKILL.md"), "w") as f:
                f.write("# no frontmatter\n")
            findings = _hunt(tmp)._check_skills()
            self.assertTrue(any(f["severity"] == "high" for f in findings))

    def test_hygiene_flags_mutable_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "mod_demo.py"), "w") as f:
                f.write("def f(x=[]):\n    return x\n")
            hunt = _hunt(tmp, core_modules=["mod_demo"])
            findings = hunt._check_hygiene()
            self.assertEqual(len(findings), 1)
            self.assertIn("mutable default", findings[0]["evidence"])

    def test_persist_failure_reported_not_swallowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            hunt = _hunt(tmp, results_path=os.path.join(tmp, "no", "r.jsonl"))
            self.assertFalse(hunt.run()["persisted"])


if __name__ == "__main__":
    unittest.main()
