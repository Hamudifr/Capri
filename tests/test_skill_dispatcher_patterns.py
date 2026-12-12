"""Tests for the SkillDispatcher runtime contract (S566 always-on skills)."""

from __future__ import annotations

import os
import sys
import json
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from capri_runtime.skill_dispatcher_patterns import SkillDispatcher, Skill, _tokens, _STOPWORDS  # noqa: E402


class RuntimeDispatcherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.skills_dir = os.path.join(self.tmp.name, "skills")
        self.ledger_path = os.path.join(self.tmp.name, "ledger.jsonl")
        self._write("testbundle", "alpha",
                    "alpha", "Use for routing and catalog selection tasks.")
        self._write("testbundle", "beta",
                    "beta", "Use for security scanning and trust boundaries.")
        self._write("capri-github", "capri-github",
                    "capri-github", "Use when Capri inspects or changes software in GitHub.")
        self._write("testbundle", "routing-selection-skill",
                    "routing-selection-skill", "Use for routing and selection of skills.")
        self._write("testbundle", "security-trust-skill",
                    "security-trust-skill", "Use for security scanning and trust boundaries.")
        self.dispatcher = SkillDispatcher(skills_dir=self.skills_dir,
                                          ledger_path=self.ledger_path)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, bundle, name, fname, desc):
        d = os.path.join(self.skills_dir, bundle, name)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as fh:
            fh.write(f"---\nname: {fname}\ndescription: {desc}\n---\n\nBody of {fname}.\n")

    def test_scan_skills(self):
        names = {s.name for s in self.dispatcher.scan_skills()}
        self.assertIn("alpha", names)
        self.assertIn("capri-github", names)

    def test_route_returns_matches_and_core(self):
        result = self.dispatcher.route("routing and catalog selection")
        self.assertIn("alpha", result.names)
        self.assertIn("capri-github", [s.name for s in result.core])

    def test_route_empty_task(self):
        result = self.dispatcher.route("")
        self.assertEqual(result.matches, [])
        self.assertTrue(result.core)

    def test_block_scalar_description(self):
        self._write("testbundle", "gamma", "gamma", "")
        path = os.path.join(self.skills_dir, "testbundle", "gamma", "SKILL.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("---\nname: gamma\ndescription: >\n  First line of\n  the description.\n---\n\nBody.\n")
        skills = self.dispatcher.scan_skills()
        gamma = next(s for s in skills if s.name == "gamma")
        self.assertIn("First line", gamma.description)

    def test_record_and_confidence(self):
        self.dispatcher.record("do a routing task", ["alpha"], outcome="completed")
        stats = self.dispatcher.ledger_stats()
        self.assertEqual(stats["alpha"]["completed"], 1)
        conf = self.dispatcher.confidence("alpha", stats)
        self.assertGreater(conf, 0.5)

    def test_helpful_effectiveness_blend(self):
        self.dispatcher.record("task", ["alpha"], outcome="completed",
                               helpful=["alpha"])
        self.dispatcher.record("task2", ["alpha"], outcome="completed",
                               helpful=["alpha"])
        stats = self.dispatcher.ledger_stats()
        self.assertEqual(stats["alpha"]["helpful_evals"], 2)
        self.assertEqual(stats["alpha"]["helpful"], 2)

    def test_capture_skill_creates_skill_and_prior(self):
        self.dispatcher.capture_skill("my-skill", "A new pattern skill.",
                                      "Body.", source_task="capture a pattern")
        self.assertTrue(os.path.isfile(os.path.join(
            self.skills_dir, "capri-learned", "my-skill", "SKILL.md")))
        prior = self.dispatcher._capture_prior_boosts("capture a pattern")
        self.assertIn("my-skill", prior)
        # routed by capture-prior
        result = self.dispatcher.route("capture a pattern")
        self.assertIn("my-skill", result.names)

    def test_suggest_excludes_core(self):
        for _i in range(3):
            self.dispatcher.record("t1", ["alpha"], outcome="failed")
        self.dispatcher.record("t2", ["capri-github"], outcome="failed")
        report = self.dispatcher.suggest()
        retire_names = {c["skill"] for c in report["retire_candidates"]}
        self.assertIn("alpha", retire_names)
        self.assertNotIn("capri-github", retire_names)

    def test_retire_revive(self):
        self.dispatcher.retire("alpha", "test")
        self.assertIn("alpha", self.dispatcher._retired_skills())
        self.dispatcher.revive("alpha", "test")
        self.assertNotIn("alpha", self.dispatcher._retired_skills())

    def test_retire_excludes_from_routing_revive_restores(self):
        # Regression: a retired skill must be EXCLUDED from routing, and a
        # revived skill must route again.
        self.assertIn("alpha", self.dispatcher.route(
            "do a routing and catalog task").names)
        self.dispatcher.retire("alpha", "test")
        self.assertNotIn("alpha", self.dispatcher.route(
            "do a routing and catalog task").names)
        self.dispatcher.revive("alpha", "test")
        self.assertIn("alpha", self.dispatcher.route(
            "do a routing and catalog task").names)

    def test_find_duplicates(self):
        self._write("testbundle", "dup-a", "dup-a",
                    "golang patterns patterns golang pattern patterns")
        self._write("testbundle", "dup-b", "dup-b",
                    "golang patterns patterns golang pattern patterns")
        report = self.dispatcher.find_duplicates(threshold=0.5)
        self.assertGreaterEqual(report["pair_count"], 1)

    def test_evaluate_risk_unseen(self):
        # evaluate_risk must return the four unseen-evaluation sections and
        # compute concentration from real routing.
        for i in range(4):
            self.dispatcher.record(f"routing task {i}", ["alpha"],
                                   outcome="completed")
        report = self.dispatcher.evaluate_risk(top_k=8)
        self.assertIn("routing_concentration", report)
        self.assertIn("single_point_of_failure", report)
        self.assertIn("counterfactual_capture_value", report)
        self.assertIn("retire_blast_radius", report)
        conc = report["routing_concentration"]
        self.assertIn(conc["risk"], ("low", "moderate", "high"))
        self.assertGreater(conc["tasks_evaluated"], 0)
        self.assertTrue(conc["top_skill"])
        self.assertGreater(conc["top_skill_share"], 0.5)
        self.assertGreater(conc["top3_share"], 0.0)
        self.assertIsInstance(report["retire_blast_radius"], list)

    def test_evaluate_temporal_unseen_across_time(self):
        # evaluate_temporal must return the temporal-unseen sections and
        # ground them in the real observed span.
        for i in range(4):
            self.dispatcher.record(f"routing task {i}", ["alpha"],
                                   outcome="completed")
        report = self.dispatcher.evaluate_temporal(top_k=8)
        self.assertIn("temporal_window", report)
        self.assertIn("silent_periods", report)
        self.assertIn("blind_spot_risk", report)
        self.assertIn("drift_trends", report)
        self.assertIn("long_signal_persistence", report)
        self.assertIn("near_term_horizon", report)
        w = report["temporal_window"]
        self.assertIn("span_days", w)
        self.assertGreaterEqual(w["events"], 0)
        self.assertIn(report["blind_spot_risk"],
                      ("none", "moderate", "high"))
        for d in report["drift_trends"]:
            self.assertIn(d["trend"], ("stable", "improving", "declining"))
        for p in report["long_signal_persistence"]:
            self.assertIn(p["staleness"],
                          ("fresh", "aging", "stale", "ancient"))
        for n in report["near_term_horizon"]:
            self.assertEqual(n["trend"], "declining")
            self.assertLess(n["late_effectiveness"], 0.5)

    def test_attack_produces_structured_plan_not_proof(self):
        # attack_problem must produce a barrier-aware attack plan with
        # honest calibration — NOT a fabricated proof.
        report = self.dispatcher.attack_problem(problem="p_vs_np")
        self.assertTrue(report["attacked"])
        self.assertEqual(report["problem"], "P versus NP")
        self.assertIn("problem_structure", report)
        self.assertIn("known_barriers", report)
        self.assertIn("attack_vectors", report)
        self.assertIn("ranked_trajectories", report)
        self.assertIn("calibration", report)
        barrier_names = {b["barrier"] for b in report["known_barriers"]}
        self.assertTrue({"relativization", "algebrization",
                         "natural proofs"} <= barrier_names)
        for v in report["attack_vectors"]:
            self.assertIn("structural_fit", v)
            self.assertIn(v["risk"], ("low", "moderate", "high"))
            self.assertIn("breakthrough_requirement", v)
            self.assertIn("projected_breakthrough_value", v)
        values = [t["projected_breakthrough_value"]
                  for t in report["ranked_trajectories"]]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertIn("not a proof", report["calibration"].lower())

    def test_attack_unknown_problem_is_safe_noop(self):
        report = self.dispatcher.attack_problem(problem="does_not_exist")
        self.assertFalse(report["attacked"])
        self.assertIn("reason", report)

    def test_solve_solves_to_proven_optimality(self):
        # evaluate_solve must produce a real, verified dual-engine solve
        # with a certificate — not a fabricated theorem. Small fast instance.
        report = self.dispatcher.evaluate_solve(
            problem="max_clique", n=80, p=0.5, seed=1, planted=0,
            validate=True)
        self.assertTrue(report.get("solved", True))
        self.assertEqual(report["problem"], "maximum clique (NP-hard, Karp 1972)")
        self.assertIn("engine_a", report)
        self.assertIn("engine_b", report)
        self.assertIn("cross_validation", report)
        self.assertTrue(report["validation"]["validated_against_brute_force"])
        self.assertIn("optimal_clique_size", report["result"])
        self.assertIn("feasibility_verified", report["certificate"])
        self.assertTrue(report["certificate"]["feasibility_verified"])
        self.assertTrue(report["certificate"]["optimal"])
        self.assertTrue(report["certificate"]["engines_agree"])
        self.assertTrue(report["cross_validation"]["full_agreement"])
        members = report["result"]["members"]
        self.assertEqual(len(members), report["result"]["optimal_clique_size"])
        hb = report["invented_hybrid_bound_benchmark"]
        self.assertTrue(hb["sound_never_loosens"])
        self.assertIn("not a general theorem", report["action"].lower())

    def test_solve_unknown_problem_is_safe_noop(self):
        report = self.dispatcher.evaluate_solve(problem="does_not_exist")
        self.assertFalse(report["solved"])
        self.assertIn("reason", report)

    def test_compose_discovers_emergent(self):
        # A recurring multi-skill combination must be detected as emergent.
        for i in range(3):
            self.dispatcher.record(f"compose task {i}", ["alpha", "beta"],
                                   outcome="completed")
        report = self.dispatcher.discover_compositions(min_support=2)
        self.assertGreaterEqual(report["composition_count"], 1)
        self.assertGreater(report["emergent_count"], 0)
        combos = {tuple(c["composite"]) for c in report["compositions"]}
        self.assertIn(("alpha", "beta"), combos)
        comp = next(c for c in report["compositions"]
                    if tuple(c["composite"]) == ("alpha", "beta"))
        self.assertEqual(comp["support"], 3)
        self.assertTrue(comp["emergent"])
        self.assertTrue(comp["suggested_name"].endswith("-composite"))

    def test_foresight_ranks_trajectories(self):
        # foresight must project & rank trajectories, surfacing a best one.
        for i in range(3):
            self.dispatcher.record(f"compose task {i}", ["alpha", "beta"],
                                   outcome="completed")
        report = self.dispatcher.foresight(top_k=8, min_support=2)
        self.assertIn("trajectories", report)
        self.assertIn("best_trajectory", report)
        self.assertGreater(len(report["trajectories"]), 0)
        values = {"high": 2, "moderate": 1, "low": 0}
        ranks = [values[t["projected_value"]] for t in report["trajectories"]]
        self.assertEqual(ranks, sorted(ranks, reverse=True))
        self.assertIsNotNone(report["best_trajectory"])

    def test_execute_closes_loop_and_calibrates(self):
        # execute must capture the best foresight trajectory and verify it.
        for i in range(3):
            self.dispatcher.record(f"compose task {i}", ["alpha", "beta"],
                                   outcome="completed")
        result = self.dispatcher.execute_foresight(top_k=8, min_support=2)
        self.assertTrue(result["executed"])
        self.assertIn("skill", result)
        self.assertIn("projected_gain", result)
        self.assertIn("actual_gain", result)
        self.assertIn("calibration", result)
        self.assertIn(result["calibration"],
                      ("accurate", "underestimated (better than projected)",
                       "overestimated"))
        # the composite skill is written to the runtime skills dir
        captured = os.path.join(
            self.dispatcher.skills_dir, "capri-learned",
            result["skill"], "SKILL.md")
        self.assertTrue(os.path.isfile(captured))
        # the foresight_executed event is recorded
        with open(self.dispatcher.ledger_path, encoding="utf-8") as fh:
            events = [json.loads(l) for l in fh if l.strip()]
        self.assertTrue(any(e.get("event") == "foresight_executed"
                           for e in events))

    def test_execute_noop_without_emergence(self):
        # safe no-op (read-only) when no emergent trajectory exists.
        result = self.dispatcher.execute_foresight(top_k=8, min_support=99)
        self.assertFalse(result["executed"])
        self.assertIn("reason", result)

    def test_routing_audit_probe_mode(self):
        report = self.dispatcher.routing_audit(top_k=8)
        self.assertEqual(report["mode"], "probes")
        self.assertEqual(report["probe_count"], 12)
        sec = next(r for r in report["results"]
                   if r["expected_theme"] == "Security & Trust")
        self.assertTrue(sec["hit"])

    def test_routing_audit_history_mode(self):
        self.dispatcher.record("do a routing and catalog task",
                               ["alpha"], outcome="completed")
        report = self.dispatcher.routing_audit(top_k=8, history=True)
        self.assertEqual(report["mode"], "history")
        self.assertGreaterEqual(report["probe_count"], 1)
        task_result = next(r for r in report["results"]
                           if r["task"] == "do a routing and catalog task")
        self.assertTrue(task_result["hit"])

    def test_routing_audit_suggest_mode(self):
        report = self.dispatcher.routing_audit(suggest=True)
        self.assertIn("evolution_actions", report)
        thin = [a for a in report["evolution_actions"] if a["type"] == "thin_theme"]
        self.assertGreater(len(thin), 0)

    def test_audit_evolution_actions_direct(self):
        # Unified engine: refine candidates derive from the REAL ledger, not
        # the synthetic report. Record beta used for a task with no token
        # overlap with beta's description, so it does not route back.
        self.dispatcher.record("implement a neural network trainer",
                               ["beta"], outcome="completed")
        suggestions = self.dispatcher._evolution_suggestions(
            self.dispatcher.scan_skills(),
            self.dispatcher.ledger_stats(), set())
        refine = [c for c in suggestions["refine_candidates"]
                  if c["skill"] == "beta"]
        self.assertTrue(refine, "beta should be a refine candidate")
        # _audit_evolution_actions unifies these + adds theme_route_gap from a
        # missed probe in the report.
        report = {"results": [{
            "task": "build proficiency through spaced practice and decay",
            "expected_theme": "Practice & Proficiency",
            "hit": False,
        }]}
        actions = self.dispatcher._audit_evolution_actions(report)
        types = {a["type"] for a in actions}
        self.assertIn("refine_description", types)
        self.assertIn("thin_theme", types)
        self.assertIn("theme_route_gap", types)

    def test_load(self):
        body = self.dispatcher.load("alpha")
        self.assertIn("Body of alpha", body)
        self.assertIsNone(self.dispatcher.load("nonexistent"))

    def test_evolution_plan_read_only(self):
        before = self.dispatcher.scan_skills()
        plan = self.dispatcher.evolution_plan()
        after = self.dispatcher.scan_skills()
        self.assertEqual(len(before), len(after))
        self.assertIn("capture_plans", plan)
        self.assertIn("retire_plans", plan)
        self.assertIn("refine_plans", plan)

    def test_apply_plan_refine(self):
        self.dispatcher.record("implement a neural network trainer",
                               ["alpha"], outcome="completed")
        plan = self.dispatcher.evolution_plan()
        self.assertGreater(len(plan["refine_plans"]), 0)
        executed = self.dispatcher.apply_plan(refine=True)
        self.assertIn("alpha", executed["refined"])
        alpha = next(s for s in self.dispatcher.scan_skills() if s.name == "alpha")
        self.assertIn("neural", alpha.description)
        self.assertIn("implement", alpha.description)
        self.assertTrue(all(w not in _STOPWORDS
                           for p in plan["refine_plans"]
                           for w in p["missing_keywords"]))

    def test_apply_plan_no_flags_noop(self):
        executed = self.dispatcher.apply_plan()
        self.assertEqual(executed["captured"], [])
        self.assertEqual(executed["retired"], [])
        self.assertEqual(executed["refined"], [])
        self.assertTrue(executed["skipped"])


if __name__ == "__main__":
    unittest.main()
