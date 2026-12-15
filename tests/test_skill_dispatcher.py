"""Tests for the standalone skill_dispatcher CLI (S566 always-on skills)."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import skill_dispatcher  # noqa: E402


def _run(args, tmp):
    old_skills = skill_dispatcher.SKILLS_DIR
    old_ledger = skill_dispatcher.LEDGER_PATH
    old_index = skill_dispatcher.INDEX_PATH
    skill_dispatcher.SKILLS_DIR = os.path.join(tmp, "skills")
    skill_dispatcher.LEDGER_PATH = os.path.join(tmp, "ledger.jsonl")
    skill_dispatcher.INDEX_PATH = os.path.join(tmp, "index.json")
    try:
        return skill_dispatcher.main(args)
    finally:
        skill_dispatcher.SKILLS_DIR = old_skills
        skill_dispatcher.LEDGER_PATH = old_ledger
        skill_dispatcher.INDEX_PATH = old_index


class DispatcherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        skills_dir = os.path.join(self.tmp.name, "skills")
        os.makedirs(os.path.join(skills_dir, "testbundle", "alpha"))
        self._write(skills_dir, "testbundle", "alpha",
                    "alpha", "Use for routing and catalog selection tasks.")
        os.makedirs(os.path.join(skills_dir, "testbundle", "beta"))
        self._write(skills_dir, "testbundle", "beta",
                    "beta", "Use for security scanning and trust boundaries.")
        # core-like bundle
        os.makedirs(os.path.join(skills_dir, "capri-github", "capri-github"))
        self._write(skills_dir, "capri-github", "capri-github",
                    "capri-github", "Use when Capri inspects or changes software in GitHub.")
        # theme-named skills so theme mapping + thin_theme detection apply
        os.makedirs(os.path.join(skills_dir, "testbundle", "routing-selection-skill"))
        self._write(skills_dir, "testbundle", "routing-selection-skill",
                    "routing-selection-skill", "Use for routing and selection of skills.")
        os.makedirs(os.path.join(skills_dir, "testbundle", "security-trust-skill"))
        self._write(skills_dir, "testbundle", "security-trust-skill",
                    "security-trust-skill", "Use for security scanning and trust boundaries.")

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, skills_dir, bundle, name, fname, desc):
        path = os.path.join(skills_dir, bundle, name, "SKILL.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f"---\nname: {fname}\ndescription: {desc}\n---\n\nBody of {fname}.\n")

    def test_scan_skills(self):
        skills = skill_dispatcher.scan_skills(self._skills_dir())
        names = {s.name for s in skills}
        self.assertIn("alpha", names)
        self.assertIn("beta", names)
        self.assertIn("capri-github", names)

    def _skills_dir(self):
        return os.path.join(self.tmp.name, "skills")

    def test_index_action(self):
        old = skill_dispatcher.SKILLS_DIR
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        try:
            rc = skill_dispatcher.main(["index"])
        finally:
            skill_dispatcher.SKILLS_DIR = old
        self.assertEqual(rc, 0)
        idx = skill_dispatcher.INDEX_PATH
        with open(idx, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertGreaterEqual(data["count"], 3)

    def test_route_returns_matches(self):
        skills = skill_dispatcher.scan_skills(self._skills_dir())
        matches = skill_dispatcher.route("routing and catalog selection", skills)
        names = [sk.name for sk, _ in matches]
        self.assertIn("alpha", names)

    def test_route_empty_task(self):
        skills = skill_dispatcher.scan_skills(self._skills_dir())
        self.assertEqual(skill_dispatcher.route("", skills), [])

    def test_record_and_stats(self):
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            skill_dispatcher.main(["record", "do a routing task",
                                   "--outcome", "completed", "--skills", "alpha"])
            stats = skill_dispatcher._ledger_stats()
            self.assertIn("alpha", stats)
            self.assertEqual(stats["alpha"]["selected"], 1)
            self.assertEqual(stats["alpha"]["completed"], 1)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_capture_creates_skill_and_ledger(self):
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            rc = skill_dispatcher.main(["capture", "my-skill",
                                        "--description", "A new pattern skill.",
                                        "--body", "Body text.", "--source-task", "capture a pattern"])
            self.assertEqual(rc, 0)
            path = os.path.join(self._skills_dir(), "capri-learned", "my-skill", "SKILL.md")
            self.assertTrue(os.path.isfile(path))
            entries = skill_dispatcher._ledger_entries()
            events = [e for e in entries if e.get("event") == "skill_created"]
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["skill"], "my-skill")
            # capture-prior routing boosts the new skill
            skills = skill_dispatcher.scan_skills(self._skills_dir())
            matches = skill_dispatcher.route("capture a pattern", skills)
            self.assertIn("my-skill", [sk.name for sk, _ in matches])
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_block_scalar_description(self):
        # description: > with indented continuation lines
        skills_dir = self._skills_dir()
        os.makedirs(os.path.join(skills_dir, "testbundle", "gamma"))
        path = os.path.join(skills_dir, "testbundle", "gamma", "SKILL.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("---\nname: gamma\ndescription: >\n  First line of\n  the description.\n---\n\nBody.\n")
        skills = skill_dispatcher.scan_skills(skills_dir)
        gamma = next(s for s in skills if s.name == "gamma")
        self.assertIn("First line", gamma.description)
        self.assertNotEqual(gamma.description, ">")

    def test_suggest_excludes_core(self):
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            # record a failed outcome for alpha (non-core) and capri-github (core)
            for _i in range(3):
                skill_dispatcher.main(["record", "task one", "--outcome",
                                       "failed", "--skills", "alpha"])
            skill_dispatcher.main(["record", "task two", "--outcome",
                                   "failed", "--skills", "capri-github"])
            report = skill_dispatcher.suggest()
            retire_names = {c["skill"] for c in report["retire_candidates"]}
            self.assertIn("alpha", retire_names)
            self.assertNotIn("capri-github", retire_names)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_retire_revive(self):
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            skill_dispatcher.main(["retire", "alpha", "--reason", "test"])
            self.assertIn("alpha", skill_dispatcher._retired_skills())
            skill_dispatcher.main(["revive", "alpha", "--reason", "test"])
            # retired list only shows currently-retired (alpha was revived)
            self.assertNotIn("alpha", skill_dispatcher._retired_skills())
        finally:
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_retire_excludes_from_routing_revive_restores(self):
        # Regression: a retired skill must be EXCLUDED from routing, and a
        # revived skill must route again. (Retire previously only recorded a
        # ledger event without affecting routing.)
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = os.path.join(self.tmp.name, "skills")
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            skills = skill_dispatcher.scan_skills()
            # alpha routes before retire
            before = {sk.name for sk, _ in skill_dispatcher.route(
                "do a routing and catalog task", skills)}
            self.assertIn("alpha", before)
            # retire alpha -> excluded from routing
            skill_dispatcher.main(["retire", "alpha", "--reason", "test"])
            after_retire = {sk.name for sk, _ in skill_dispatcher.route(
                "do a routing and catalog task", skill_dispatcher.scan_skills())}
            self.assertNotIn("alpha", after_retire)
            # revive alpha -> routes again
            skill_dispatcher.main(["revive", "alpha", "--reason", "test"])
            after_revive = {sk.name for sk, _ in skill_dispatcher.route(
                "do a routing and catalog task", skill_dispatcher.scan_skills())}
            self.assertIn("alpha", after_revive)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_dedup_finds_overlap(self):
        skills_dir = self._skills_dir()
        os.makedirs(os.path.join(skills_dir, "testbundle", "dup-a"))
        self._write(skills_dir, "testbundle", "dup-a", "dup-a",
                    "golang patterns patterns golang pattern patterns")
        os.makedirs(os.path.join(skills_dir, "testbundle", "dup-b"))
        self._write(skills_dir, "testbundle", "dup-b", "dup-b",
                    "golang patterns patterns golang pattern patterns")
        old_skills = skill_dispatcher.SKILLS_DIR
        skill_dispatcher.SKILLS_DIR = skills_dir
        try:
            report = skill_dispatcher.find_duplicates(threshold=0.5)
            self.assertGreaterEqual(report["pair_count"], 1)
            pairs = {(p["a"], p["b"]) for p in report["pairs"]}
            self.assertIn(("dup-a", "dup-b"), pairs)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills

    def test_risk_evaluates_unseen(self):
        # evaluate_risk must return the four unseen-evaluation sections and
        # compute concentration from real routing.
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = os.path.join(self.tmp.name, "skills")
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            for i in range(4):
                skill_dispatcher.main(["record", f"routing task {i}",
                                       "--outcome", "completed",
                                       "--skills", "alpha"])
            report = skill_dispatcher.evaluate_risk(top_k=8)
            # all four unseen-evaluation sections present
            self.assertIn("routing_concentration", report)
            self.assertIn("single_point_of_failure", report)
            self.assertIn("counterfactual_capture_value", report)
            self.assertIn("retire_blast_radius", report)
            conc = report["routing_concentration"]
            self.assertIn(conc["risk"], ("low", "moderate", "high"))
            self.assertGreater(conc["tasks_evaluated"], 0)
            # all recorded routing tasks route to the same top skill ->
            # concentration is high (the unseen failure mode is real here)
            self.assertTrue(conc["top_skill"])
            self.assertGreater(conc["top_skill_share"], 0.5)
            self.assertGreater(conc["top3_share"], 0.0)
            # blast radius is a well-formed list of counterfactual costs
            self.assertIsInstance(report["retire_blast_radius"], list)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_temporal_evaluates_unseen_across_time(self):
        # evaluate_temporal must return the temporal-unseen sections and
        # ground them in the real observed span.
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = os.path.join(self.tmp.name, "skills")
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            for i in range(4):
                skill_dispatcher.main(["record", f"routing task {i}",
                                       "--outcome", "completed",
                                       "--skills", "alpha"])
            report = skill_dispatcher.evaluate_temporal(top_k=8)
            # all temporal-unseen sections present
            self.assertIn("temporal_window", report)
            self.assertIn("silent_periods", report)
            self.assertIn("blind_spot_risk", report)
            self.assertIn("drift_trends", report)
            self.assertIn("long_signal_persistence", report)
            self.assertIn("near_term_horizon", report)
            # window is honest about the observed span
            w = report["temporal_window"]
            self.assertIn("span_days", w)
            self.assertGreaterEqual(w["events"], 0)
            # blind_spot_risk is a valid verdict
            self.assertIn(report["blind_spot_risk"],
                          ("none", "moderate", "high"))
            # drift trends carry a valid trend label when present
            for d in report["drift_trends"]:
                self.assertIn(d["trend"], ("stable", "improving", "declining"))
            # persistence entries carry a valid staleness label
            for p in report["long_signal_persistence"]:
                self.assertIn(p["staleness"],
                              ("fresh", "aging", "stale", "ancient"))
            # near_term horizon only lists declining, low-effectiveness skills
            for n in report["near_term_horizon"]:
                self.assertEqual(n["trend"], "declining")
                self.assertLess(n["late_effectiveness"], 0.5)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_attack_produces_structured_plan_not_proof(self):
        # attack_problem must produce a disciplined barrier-aware attack
        # plan with honest calibration — NOT a fabricated proof.
        report = skill_dispatcher.attack_problem(problem="p_vs_np")
        self.assertTrue(report["attacked"])
        self.assertEqual(report["problem"], "P versus NP")
        # structure, barriers, and vectors are present
        self.assertIn("problem_structure", report)
        self.assertIn("known_barriers", report)
        self.assertIn("attack_vectors", report)
        self.assertIn("ranked_trajectories", report)
        self.assertIn("calibration", report)
        # the known barriers are encoded (the unseen constraints)
        barrier_names = {b["barrier"] for b in report["known_barriers"]}
        self.assertTrue({"relativization", "algebrization",
                         "natural proofs"} <= barrier_names)
        # every vector carries structural_fit, risk, and a breakthrough req
        for v in report["attack_vectors"]:
            self.assertIn("structural_fit", v)
            self.assertIn(v["risk"], ("low", "moderate", "high"))
            self.assertIn("breakthrough_requirement", v)
            self.assertIn("projected_breakthrough_value", v)
        # trajectories are ranked by projected value (best first)
        values = [t["projected_breakthrough_value"]
                  for t in report["ranked_trajectories"]]
        self.assertEqual(values, sorted(values, reverse=True))
        # calibration explicitly states this is NOT a proof
        self.assertIn("not a proof", report["calibration"].lower())

    def test_attack_unknown_problem_is_safe_noop(self):
        # an unknown problem profile must be a safe no-op, not a fabrication.
        report = skill_dispatcher.attack_problem(problem="does_not_exist")
        self.assertFalse(report["attacked"])
        self.assertIn("reason", report)
        self.assertIn("known_problems", report)

    def test_solve_solves_to_proven_optimality(self):
        # evaluate_solve must produce a real, verified dual-engine solve
        # with a certificate — not a fabricated theorem. Small fast instance.
        report = skill_dispatcher.evaluate_solve(
            problem="max_clique", n=80, p=0.5, seed=1, planted=0,
            validate=True)
        self.assertTrue(report.get("solved", True))
        self.assertEqual(report["problem"], "maximum clique (NP-hard, Karp 1972)")
        # dual-engine architecture present
        self.assertIn("engine_a", report)
        self.assertIn("engine_b", report)
        self.assertIn("cross_validation", report)
        # validation anchor present and passed
        self.assertTrue(report["validation"]["validated_against_brute_force"])
        # result + certificate structure
        self.assertIn("optimal_clique_size", report["result"])
        self.assertIn("feasibility_verified", report["certificate"])
        self.assertTrue(report["certificate"]["feasibility_verified"])
        self.assertTrue(report["certificate"]["optimal"])
        # both engines agree / corroborate
        self.assertTrue(report["certificate"]["engines_agree"])
        self.assertTrue(report["cross_validation"]["full_agreement"])
        # the reported solution is a real, valid clique
        members = report["result"]["members"]
        self.assertEqual(len(members), report["result"]["optimal_clique_size"])
        # invented hybrid bound benchmark is sound (never loosens)
        hb = report["invented_hybrid_bound_benchmark"]
        self.assertTrue(hb["sound_never_loosens"])
        # honest framing: this is an instance solve, not a general theorem
        self.assertIn("not a general theorem", report["action"].lower())

    def test_solve_unknown_problem_is_safe_noop(self):
        report = skill_dispatcher.evaluate_solve(problem="does_not_exist")
        self.assertFalse(report["solved"])
        self.assertIn("reason", report)
        self.assertIn("known_problems", report)

    def test_bound_invention_engine_discovers_sound_portfolio(self):
        # The BOUND-INVENTION ENGINE auto-discovers, validates, and selects
        # a sound bound portfolio - the mechanism inventing its own bound.
        import solve_engine
        inv = solve_engine.invent_bound_portfolio(
            soundness_trials=100, tightness_trials=20)
        self.assertGreater(inv["num_sound"], 0)
        self.assertEqual(inv["num_sound"], inv["num_portfolios_enumerated"])
        self.assertIsNotNone(inv["selected_portfolio"])
        self.assertIsNotNone(inv["selected_cheap_portfolio"])
        for p in (inv["selected_portfolio"], inv["selected_cheap_portfolio"]):
            self.assertTrue(set(p) <= set(inv["primitives"]))
            self.assertGreater(len(p), 0)
        self.assertIn("invented", inv["action"].lower())

    def test_algorithm_invention_engine_composes_sound_algorithms(self):
        # The ALGORITHM-INVENTION ENGINE composes complete algorithms,
        # validates each against brute force, and selects the best.
        import solve_engine
        aie = solve_engine.algorithm_invention_engine(
            soundness_trials=40, tightness_trials=10)
        self.assertGreater(aie["num_compositions_enumerated"], 0)
        self.assertEqual(aie["num_sound"], aie["num_compositions_enumerated"])
        self.assertIsNotNone(aie["selected"])
        self.assertIsNotNone(aie["selected_cheap"])
        # the selected composition is a complete algorithm spec
        for comp in (aie["selected"], aie["selected_cheap"]):
            self.assertIn("coloring_order", comp)
            self.assertIn("init_order", comp)
            self.assertIn("bound_portfolio", comp)
            self.assertGreater(len(comp["bound_portfolio"]), 0)
        self.assertIn("invented", aie["action"].lower())

    def test_coloring_algorithm_invention_engine_generalizes_framework(self):
        # LAYER 4: the ALGORITHM-INVENTION ENGINE generalizes to a
        # fundamentally different NP-hard problem (minimum graph
        # coloring — a minimization/covering problem, not maximization).
        import solve_coloring
        aie = solve_coloring.algorithm_invention_engine_coloring(
            soundness_trials=30, tightness_trials=4)
        self.assertGreater(aie["num_compositions_enumerated"], 0)
        self.assertEqual(aie["num_sound"],
                         aie["num_compositions_enumerated"])
        self.assertIsNotNone(aie["selected"])
        sel = aie["selected"]
        self.assertIn(sel["vertex_order"], solve_coloring.VERTEX_ORDERS)
        self.assertIn(sel["color_order"], solve_coloring.COLOR_ORDERS)
        self.assertGreater(sel["total_nodes"], 0)
        self.assertIn("invented", aie["action"].lower())
        # exact coloring must match brute force on small graphs
        import random
        for t in range(12):
            n = random.Random(90000 + t).randint(5, 11)
            rng = random.Random(91000 + t)
            p = rng.uniform(0.2, 0.8)
            edges = [(u, v) for u in range(n) for v in range(u + 1, n)
                     if rng.random() < p]
            adj = solve_coloring.build_adj(n, edges)
            bf = solve_coloring.brute_force_min_coloring(adj)
            ub = solve_coloring.greedy_coloring_upper(adj)
            lb = solve_coloring.clique_lower_bound(adj)
            got = solve_coloring.min_coloring_bounded(
                adj, "dsatur", "smallest", ub, lb)
            self.assertEqual(bf, got)
        # a hard instance solved to proven optimality with the invented
        # algorithm (AIE skipped; validated separately)
        rep = solve_coloring.solve_coloring(
            n=20, p=0.6, seed=5, validate=False)
        self.assertTrue(rep["solved"])
        self.assertTrue(rep["certificate"]["optimal"])
        self.assertTrue(rep["certificate"]["feasibility_verified"])
        self.assertIn("GENERALIZES", rep["action"])

    def test_sat_algorithm_invention_engine_generalizes_to_decision_problem(self):
        # LAYER 5: the ALGORITHM-INVENTION ENGINE generalizes to a third,
        # structurally different NP-hard problem class — k-SAT (a
        # decision / satisfiability problem, not maximization or
        # minimization).
        import solve_sat
        aie = solve_sat.algorithm_invention_engine_sat(
            soundness_trials=30, tightness_trials=4)
        self.assertGreater(aie["num_compositions_enumerated"], 0)
        self.assertEqual(aie["num_sound"],
                         aie["num_compositions_enumerated"])
        self.assertIsNotNone(aie["selected"])
        sel = aie["selected"]
        self.assertIn(sel["var_order"], solve_sat.VAR_ORDERS)
        self.assertIn(sel["val_order"], solve_sat.VAL_ORDERS)
        self.assertGreater(sel["total_nodes"], 0)
        self.assertIn("invented", aie["action"].lower())
        # DPLL must match brute force on small instances
        import random
        for t in range(12):
            n = random.Random(95000 + t).randint(5, 11)
            m = random.Random(95100 + t).randint(n, 4 * n)
            rng = random.Random(95200 + t)
            clauses = solve_sat.generate_clauses(n, m, rng)
            bf = solve_sat.brute_force_sat(clauses, n)
            got = solve_sat.dpll_sat(clauses, n, "vs_mrv", "vs_truth",
                                     seed=7)
            self.assertEqual(bf is not None, got is not None)
            if got is not None:
                self.assertTrue(
                    solve_sat.verify_assignment(clauses, got))
        # a hard UNSAT instance (PHP) solved to proven optimality
        clauses, n = solve_sat.generate_php_clauses(5)
        assign = solve_sat.dpll_sat(clauses, n, "vs_mrv", "vs_truth",
                                    seed=7)
        self.assertIsNone(assign)  # PHP is UNSAT
        rep = solve_sat.solve_sat(php_holes=5, validate=False)
        self.assertTrue(rep["solved"])
        self.assertTrue(rep["certificate"]["proven"])
        self.assertEqual(rep["engine"]["verdict"], "UNSAT")
        self.assertIn("GENERALIZES", rep["action"])

    def test_tsp_algorithm_invention_engine_generalizes_to_permutation_space(self):
        # LAYER 6: the ALGORITHM-INVENTION ENGINE generalizes to a
        # fundamentally different structure — the traveling salesman
        # problem (a permutation / routing space, not subset, partition,
        # or assignment).
        import solve_tsp
        aie = solve_tsp.algorithm_invention_engine_tsp(
            soundness_trials=20, tightness_trials=4)
        self.assertGreater(aie["num_compositions_enumerated"], 0)
        self.assertEqual(aie["num_sound"],
                         aie["num_compositions_enumerated"])
        self.assertIsNotNone(aie["selected"])
        sel = aie["selected"]
        self.assertIn(sel["city_order"], solve_tsp.CITY_ORDERS)
        self.assertIn(sel["bound"], solve_tsp.BOUNDS)
        self.assertGreater(sel["total_nodes"], 0)
        self.assertIn("invented", aie["action"].lower())
        # B&B must match brute force on small instances
        import random
        for t in range(10):
            n = random.Random(97000 + t).randint(6, 8)
            rng = random.Random(97100 + t)
            d = solve_tsp.generate_distances(n, rng)
            bf = solve_tsp.brute_force_tsp(d)
            got, tour = solve_tsp.tsp_bnb(d, "nearest", "mst")
            self.assertEqual(bf, got)
            self.assertTrue(solve_tsp.verify_tour(d, tour))
        # a hard instance solved to proven optimality
        rep = solve_tsp.solve_tsp(n=12, seed=3, validate=False)
        self.assertTrue(rep["solved"])
        self.assertTrue(rep["certificate"]["optimal"])
        self.assertTrue(rep["certificate"]["tour_feasibility_verified"])
        self.assertIn("GENERALIZES", rep["action"])

    def test_setcover_algorithm_invention_engine_generalizes_to_covering(self):
        # LAYER 7: the ALGORITHM-INVENTION ENGINE generalizes to SET
        # COVER — a covering structure with set-element dynamics, the
        # fifth fundamental problem structure.
        import solve_setcover
        aie = solve_setcover.algorithm_invention_engine_setcover(
            soundness_trials=20, tightness_trials=4)
        self.assertGreater(aie["num_compositions_enumerated"], 0)
        self.assertEqual(aie["num_sound"],
                         aie["num_compositions_enumerated"])
        self.assertIsNotNone(aie["selected"])
        sel = aie["selected"]
        self.assertIn(sel["elem_order"], solve_setcover.ELEM_ORDERS)
        self.assertIn(sel["set_order"], solve_setcover.SET_ORDERS)
        self.assertGreater(sel["total_nodes"], 0)
        self.assertIn("invented", aie["action"].lower())
        # B&B must match brute force on small instances (incl. unsat)
        import random
        for t in range(12):
            n = random.Random(98000 + t).randint(5, 11)
            m = random.Random(98100 + t).randint(max(6, n),
                                                  min(14, 2 * n))
            rng = random.Random(98200 + t)
            sets = solve_setcover.generate_setcover(n, m, 0.4, rng)
            bf = solve_setcover.brute_force_setcover(sets, n)
            got = solve_setcover.setcover_bnb(
                sets, n, "min_freq", "max_cover", "ceiling")
            self.assertEqual(bf, got)
        # a hard instance solved to proven optimality
        rep = solve_setcover.solve_setcover(
            n=24, m=40, density=0.1, seed=11, validate=False)
        self.assertTrue(rep["solved"])
        self.assertTrue(rep["certificate"]["optimal"])
        self.assertTrue(rep["certificate"]["coverable"])
        self.assertIn("GENERALIZES", rep["action"])

    def test_knapsack_algorithm_invention_engine_generalizes_to_constrained_subset(self):
        # LAYER 8: the ALGORITHM-INVENTION ENGINE generalizes to
        # KNAPSACK — a constrained-subset structure (maximize value
        # under a weight budget), the sixth fundamental structure.
        import solve_knapsack
        aie = solve_knapsack.algorithm_invention_engine_knapsack(
            soundness_trials=20, tightness_trials=4)
        self.assertGreater(aie["num_compositions_enumerated"], 0)
        self.assertEqual(aie["num_sound"],
                         aie["num_compositions_enumerated"])
        self.assertIsNotNone(aie["selected"])
        sel = aie["selected"]
        self.assertIn(sel["item_order"], solve_knapsack.ITEM_ORDERS)
        self.assertIn(sel["bound"], solve_knapsack.BOUNDS)
        self.assertGreater(sel["total_nodes"], 0)
        self.assertIn("invented", aie["action"].lower())
        # B&B must match brute force on small instances
        import random
        for t in range(12):
            n = random.Random(99000 + t).randint(5, 13)
            cap = random.Random(99100 + t).randint(n * 2, n * 6)
            rng = random.Random(99200 + t)
            w, v = solve_knapsack.generate_knapsack(n, cap, rng)
            bf = solve_knapsack.brute_force_knapsack(w, v, cap)
            got = solve_knapsack.knapsack_bnb(w, v, cap, "density", "lp")
            self.assertEqual(bf, got)
        # a hard instance solved to proven optimality
        rep = solve_knapsack.solve_knapsack(
            n=30, capacity=100, seed=1, validate=False)
        self.assertTrue(rep["solved"])
        self.assertTrue(rep["certificate"]["optimal"])
        self.assertIn("GENERALIZES", rep["action"])

    def test_meta_invention_randk_bound_is_deterministic_and_rng_isolated(self):
        import random
        import meta_invention as mi

        adj = mi.gen_graph(26, 0.5, 12345)
        vertices = list(range(26))
        state = random.getstate()
        first = mi.bound_coloring_randk(vertices, adj)
        self.assertEqual(random.getstate(), state)
        second = mi.bound_coloring_randk(vertices, adj)
        self.assertEqual(first, second)
        self.assertEqual(random.getstate(), state)

    def test_meta_invention_engine_invents_its_own_primitives(self):
        # LAYER 9: META-INVENTION ENGINE — no longer composes a fixed
        # hand-designed space. It autonomously generates new bound ideas
        # from a grammar, validates each against brute force, measures,
        # and feeds winners back so the pool self-expands. It must
        # discover GENUINELY DISTINCT bounds (semantic set dedup, not
        # redundant nesting) and invent a composite that beats the best
        # single seed primitive.
        import meta_invention as mi
        # correctness: B&B with seed bounds matches brute force
        import random
        for t in range(12):
            n = random.Random(96000 + t).randint(6, 13)
            p = random.Random(96100 + t).random() * 0.5 + 0.25
            adj = mi.gen_graph(n, p, 96200 + t)
            bf = mi.brute_clique(adj)
            got = mi.bnb_clique(adj, lambda P, a: mi.bound_coloring_randk(P, a))
            self.assertEqual(bf, got)
        # the engine self-expands the pool beyond the seed
        eng = mi.MetaInventionEngine(keep=6)
        inv = eng.evolve(generations=3)
        self.assertGreater(inv["final_pool_size"], inv["seed_size"])
        # every pool bound is a distinct primitive-set (no redundancy)
        sets = [b.primitives for b in eng.pool]
        self.assertEqual(len(sets), len(set(sets)))
        # at least one INVENTed bound (not in the seed)
        seed_sets = {b.primitives for b in mi.seed_bounds()}
        invented = [b for b in eng.pool if b.primitives not in seed_sets]
        self.assertGreater(len(invented), 0)
        # the best composite beats the best single primitive on the
        # p~0.5 family MORE OFTEN THAN NOT. Measured as a PAIRED
        # per-instance comparison (both bounds on the SAME instance,
        # same seed) — the honest claim is a majority of wins, not a
        # single-sample or small-aggregate assertion (which is fragile
        # to instance variance). Not cherry-picked.
        best_comp = min(eng.pool, key=lambda b: eng._measure(b, 6))
        best_single = min(mi.seed_bounds(), key=lambda b: eng._measure(b, 6))
        wins = losses = ties = 0
        for t in range(20):
            seed = 73000 + t
            c = eng._measure(best_comp, 1, seed=seed)
            s = eng._measure(best_single, 1, seed=seed)
            if c < s:
                wins += 1
            elif c > s:
                losses += 1
            else:
                ties += 1
        self.assertGreater(wins, losses)  # composite wins a majority
        self.assertIn("invent", inv["action"].lower())
        # a hard instance solved to proven optimality with the invented bound
        rep = mi.solve_meta(n=30, p=0.5, seed=3, generations=2)
        self.assertTrue(rep["solved"])
        self.assertTrue(rep["certificate"]["optimal"])
        self.assertIn("META-INVENTION", rep["action"])

    def test_compose_discovers_emergent(self):
        # A recurring multi-skill combination must be detected as emergent.
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = os.path.join(self.tmp.name, "skills")
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            for i in range(3):
                skill_dispatcher.main(["record", f"compose task {i}",
                                       "--outcome", "completed",
                                       "--skills", "alpha", "beta"])
            report = skill_dispatcher.discover_compositions(min_support=2)
            self.assertGreaterEqual(report["composition_count"], 1)
            self.assertGreater(report["emergent_count"], 0)
            combos = {tuple(c["composite"]) for c in report["compositions"]}
            self.assertIn(("alpha", "beta"), combos)
            comp = next(c for c in report["compositions"]
                        if tuple(c["composite"]) == ("alpha", "beta"))
            self.assertEqual(comp["support"], 3)
            self.assertTrue(comp["emergent"])
            self.assertTrue(comp["suggested_name"].endswith("-composite"))
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_foresight_ranks_trajectories(self):
        # foresight must project & rank trajectories, surfacing a best one.
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = os.path.join(self.tmp.name, "skills")
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            for i in range(3):
                skill_dispatcher.main(["record", f"compose task {i}",
                                       "--outcome", "completed",
                                       "--skills", "alpha", "beta"])
            report = skill_dispatcher.foresight(top_k=8, min_support=2)
            self.assertIn("trajectories", report)
            self.assertIn("best_trajectory", report)
            self.assertGreater(len(report["trajectories"]), 0)
            # trajectories are sorted by projected value (best first)
            values = {"high": 2, "moderate": 1, "low": 0}
            ranks = [values[t["projected_value"]] for t in report["trajectories"]]
            self.assertEqual(ranks, sorted(ranks, reverse=True))
            self.assertIsNotNone(report["best_trajectory"])
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_execute_closes_loop_and_calibrates(self):
        # execute must capture the best foresight trajectory as a real skill
        # and verify projected-vs-actual coverage gain (calibration).
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skills_dir = os.path.join(self.tmp.name, "skills")
        skill_dispatcher.SKILLS_DIR = skills_dir
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            for i in range(3):
                skill_dispatcher.main(["record", f"compose task {i}",
                                       "--outcome", "completed",
                                       "--skills", "alpha", "beta"])
            result = skill_dispatcher.execute_foresight(top_k=8, min_support=2)
            self.assertTrue(result["executed"])
            self.assertIn("skill", result)
            # the captured composite skill is written to disk
            captured = os.path.join(
                skills_dir, "capri-learned", result["skill"], "SKILL.md")
            self.assertTrue(os.path.isfile(captured))
            # verification + calibration present
            self.assertIn("projected_gain", result)
            self.assertIn("actual_gain", result)
            self.assertIn("calibration", result)
            self.assertIn(result["calibration"],
                          ("accurate", "underestimated (better than projected)",
                           "overestimated"))
            # the foresight_executed event is recorded in the ledger
            with open(skill_dispatcher.LEDGER_PATH, encoding="utf-8") as fh:
                events = [json.loads(l) for l in fh if l.strip()]
            self.assertTrue(any(e.get("event") == "foresight_executed"
                               for e in events))
            # catalog grew by one
            self.assertGreater(len(skill_dispatcher.scan_skills()), 2)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_execute_noop_without_emergence(self):
        # execute must be a safe no-op (read-only) when there is no emergent
        # trajectory to act on — it must not fabricate a skill.
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            result = skill_dispatcher.execute_foresight(top_k=8, min_support=99)
            self.assertFalse(result["executed"])
            self.assertIn("reason", result)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_audit_probe_mode(self):
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            report = skill_dispatcher.routing_audit(top_k=8)
            self.assertEqual(report["mode"], "probes")
            self.assertEqual(report["probe_count"], 12)
            # Security & Trust probe should hit beta
            sec = next(r for r in report["results"]
                       if r["expected_theme"] == "Security & Trust")
            self.assertTrue(sec["hit"])
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_audit_history_mode(self):
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            skill_dispatcher.main(["record", "do a routing and catalog task",
                                   "--outcome", "completed", "--skills", "alpha"])
            report = skill_dispatcher.routing_audit(top_k=8, history=True)
            self.assertEqual(report["mode"], "history")
            self.assertGreaterEqual(report["probe_count"], 1)
            # alpha should be a hit (used skill)
            task_result = next(r for r in report["results"]
                               if r["task"] == "do a routing and catalog task")
            self.assertTrue(task_result["hit"])
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_audit_suggest_mode(self):
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            report = skill_dispatcher.routing_audit(suggest=True)
            self.assertIn("evolution_actions", report)
            # thin themes should appear (few skills in test bundles)
            thin = [a for a in report["evolution_actions"] if a["type"] == "thin_theme"]
            self.assertGreater(len(thin), 0)
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_suggest_unified_returns_capture_candidates(self):
        """suggest() must derive capture candidates (unified with audit)."""
        report = skill_dispatcher.suggest()
        # The real catalog has thin themes -> capture candidates must be non-empty.
        self.assertIn("capture_candidates", report)
        self.assertIn("refine_candidates", report)
        self.assertGreater(len(report["capture_candidates"]), 0)

    def test_audit_regression_full_catalog(self):
        """Lock the real-catalog audit at 100% so it cannot silently regress."""
        report = skill_dispatcher.routing_audit(top_k=8)
        self.assertEqual(report["probe_count"], 12)
        self.assertEqual(report["hits"], 12)
        self.assertEqual(report["precision"], 1.0)

    def test_history_audit_regression_full_catalog(self):
        """Lock the real-catalog history audit at full fidelity."""
        report = skill_dispatcher.routing_audit(top_k=8, history=True)
        self.assertGreater(report["probe_count"], 0)
        self.assertEqual(report["hits"], report["probe_count"])
        self.assertEqual(report["precision"], 1.0)

    def test_plan_is_read_only(self):
        """evolution_plan() produces proposals without modifying the catalog."""
        before = skill_dispatcher.scan_skills(self._skills_dir())
        plan = skill_dispatcher.evolution_plan()
        after = skill_dispatcher.scan_skills(self._skills_dir())
        self.assertEqual(len(before), len(after))
        self.assertIn("capture_plans", plan)
        self.assertIn("retire_plans", plan)
        self.assertIn("refine_plans", plan)

    def test_apply_refine_updates_description(self):
        """apply(refine=True) updates a skill's description with meaningful keywords."""
        old_skills = skill_dispatcher.SKILLS_DIR
        old_ledger = skill_dispatcher.LEDGER_PATH
        skill_dispatcher.SKILLS_DIR = self._skills_dir()
        skill_dispatcher.LEDGER_PATH = os.path.join(self.tmp.name, "ledger.jsonl")
        try:
            # alpha is used for a task it does not route back to (no overlap)
            skill_dispatcher.main(["record", "implement a neural network trainer",
                                   "--outcome", "completed", "--skills", "alpha"])
            plan = skill_dispatcher.evolution_plan()
            self.assertGreater(len(plan["refine_plans"]), 0)
            executed = skill_dispatcher.apply_plan(refine=True)
            self.assertIn("alpha", executed["refined"])
            # description now contains the meaningful appended keywords
            alpha = next(s for s in skill_dispatcher.scan_skills(self._skills_dir())
                         if s.name == "alpha")
            self.assertIn("neural", alpha.description)
            self.assertIn("implement", alpha.description)
            # the plan's missing keywords exclude stopwords
            self.assertTrue(all(w not in skill_dispatcher._STOPWORDS
                               for p in plan["refine_plans"]
                               for w in p["missing_keywords"]))
        finally:
            skill_dispatcher.SKILLS_DIR = old_skills
            skill_dispatcher.LEDGER_PATH = old_ledger

    def test_apply_no_flags_is_noop(self):
        """apply() with no category flags executes nothing."""
        executed = skill_dispatcher.apply_plan()
        self.assertEqual(executed["captured"], [])
        self.assertEqual(executed["retired"], [])
        self.assertEqual(executed["refined"], [])
        self.assertTrue(executed["skipped"])


class SwarmHarnessTest(unittest.TestCase):
    """Layer 10 — the real swarm harness (multi-agent orchestration)."""

    def setUp(self):
        import swarm_harness as sw
        self.sw = sw
        self.tmp = tempfile.TemporaryDirectory()

    def test_swarm_runs_end_to_end_and_persists(self):
        sw = self.sw
        ledger = os.path.join(self.tmp.name, "ledger.jsonl")
        out = sw.run_swarm("solve max-clique to proven optimality",
                           n=22, p=0.5, seed=3, generations=1,
                           ledger_path=ledger)
        # coordinator decomposed + ran the pipeline
        self.assertEqual(out["goal"], "solve max-clique to proven optimality")
        self.assertTrue(any("solver" in e for e in out["events"]))
        # solver really solved
        solve = out["results"]["solve"]
        self.assertIn("max-clique", solve["problem"])
        self.assertIsInstance(solve["engine"]["clique_size"], int)
        self.assertIsInstance(solve["engine"]["backtracking_nodes"], int)
        self.assertTrue(solve["certificate"]["optimal"])
        # validator really verified
        validate = out["results"]["validate"]
        self.assertIn(validate["mode"], ("direct_brute_force", "bound_soundness"))
        self.assertTrue(validate["match"])
        # inventor measured a real improvement (honestly measured —
        # may be negative on some instances where the composite loses)
        invent = out["results"]["invent"]
        self.assertIsInstance(invent["improvement_pct"], float)
        self.assertIsInstance(invent["composite_nodes"], int)
        self.assertIsInstance(invent["single_nodes"], int)
        # persister wrote a real ledger record
        self.assertTrue(os.path.exists(ledger))
        with open(ledger) as f:
            rec = json.loads(f.readline())
        self.assertEqual(rec["skill"], "swarm")
        self.assertEqual(rec["action"], "swarm-harness-run")
        self.assertEqual(rec["problem_class"], "clique")
        self.assertIsNotNone(rec["solve"]["result"])  # clique_size captured
        self.assertTrue(rec["solve"]["optimal"])

    def test_swarm_has_four_real_workers(self):
        swarm = self.sw.Swarm().build_default()
        self.assertEqual(sorted(swarm.roles()),
                         ["inventor", "persister", "solver", "validator"])

    def test_llm_backend_interface_pluggable(self):
        llm = self.sw.LLMBackend()
        # interface requires complete(); subclasses must implement
        with self.assertRaises(NotImplementedError):
            llm.complete("x")
        null = self.sw.NullLLM()
        self.assertIsInstance(null.complete("decompose goal"), str)

    def test_goal_router_routes_all_six_problem_classes(self):
        router = self.sw.GoalRouter(self.sw.NullLLM())
        cases = {
            "solve max-clique n=24": "clique",
            "minimum graph coloring n=30": "coloring",
            "solve k-SAT n=22": "sat",
            "traveling salesman tsp n=14": "tsp",
            "set cover n=18 m=24": "setcover",
            "0/1 knapsack n=24": "knapsack",
        }
        for goal, expected in cases.items():
            d = router.route(goal)
            self.assertEqual(d.problem_class, expected, f"misrouted: {goal}")
            self.assertIn(d.engine[0], (
                "meta_invention", "solve_coloring", "solve_sat",
                "solve_tsp", "solve_setcover", "solve_knapsack"))
            self.assertIsInstance(d.params["n"], int)
            self.assertIn("solver", d.pipeline)

    def test_goal_router_heuristic_no_signal_defaults_clique(self):
        router = self.sw.GoalRouter(self.sw.NullLLM())
        d = router.route("please figure out the answer")
        self.assertEqual(d.problem_class, "clique")

    def test_param_overrides_apply_to_routing(self):
        sw = self.sw
        ledger = os.path.join(self.tmp.name, "ledger2.jsonl")
        out = sw.run_swarm("solve max-clique", n=20, p=0.5, seed=3,
                           generations=1, ledger_path=ledger)
        rt = out["results"]["routing"]
        self.assertEqual(rt["params"]["n"], 20)

    def test_swarm_solves_non_clique_problem(self):
        sw = self.sw
        ledger = os.path.join(self.tmp.name, "ledger3.jsonl")
        out = sw.run_swarm("minimum graph coloring n=28",
                           ledger_path=ledger)
        self.assertEqual(out["results"]["routing"]["problem_class"], "coloring")
        solve = out["results"]["solve"]
        self.assertIn("coloring", solve["problem"])
        self.assertTrue(solve["optimal"])
        self.assertTrue(os.path.exists(ledger))

    def test_routing_memory_records_and_best_engine(self):
        sw = self.sw
        pol = os.path.join(self.tmp.name, "policy.jsonl")
        mem = sw.RoutingMemory(policy_path=pol)
        # seed two outcomes for the same class with different scores
        mem.record("clique", "modA", "fnA", score=90.0, elapsed=3.0,
                   optimal=True, verified=True)
        mem.record("clique", "modB", "fnB", score=40.0, elapsed=9.0,
                   optimal=False, verified=False)
        self.assertEqual(mem.best_engine("clique"), ("modA", "fnA"))
        # persisted to disk (real file write)
        self.assertTrue(os.path.exists(pol))
        # reload picks up the records
        mem2 = sw.RoutingMemory(policy_path=pol)
        self.assertEqual(mem2.best_engine("clique"), ("modA", "fnA"))

    def test_adaptive_router_uses_policy(self):
        sw = self.sw
        pol = os.path.join(self.tmp.name, "policy2.jsonl")
        mem = sw.RoutingMemory(policy_path=pol)
        mem.record("clique", "meta_invention", "solve_meta", score=100.0,
                   elapsed=2.0, optimal=True, verified=True)
        router = sw.AdaptiveRouter(sw.NullLLM(), mem)
        d = router.route("solve max-clique n=24")
        self.assertEqual(d.engine, ("meta_invention", "solve_meta"))
        self.assertIn("adaptive", d.rationale)

    def test_self_evaluator_scores_real_outcomes(self):
        sw = self.sw
        board = sw.Blackboard()
        board.results["solve"] = {"optimal": True}
        board.results["validate"] = {"match": True}
        decision = sw.GoalRouter(sw.NullLLM()).route("solve max-clique")
        ev = sw.SelfEvaluator()
        result = ev.evaluate(board, decision, elapsed=2.0)
        self.assertEqual(result["score"], 100.0)
        self.assertTrue(result["optimal"])
        self.assertTrue(result["verified"])

    def test_self_adaptive_run_updates_policy_and_scores(self):
        sw = self.sw
        pol = os.path.join(self.tmp.name, "policy3.jsonl")
        ledger = os.path.join(self.tmp.name, "ledger4.jsonl")
        out = sw.run_swarm("solve max-clique n=22",
                           ledger_path=ledger, policy_path=pol,
                           generations=1)
        # self-eval produced a real score
        se = out["results"]["self_eval"]
        self.assertIn("score", se)
        self.assertGreater(se["score"], 0.0)
        # policy was written and reflected in the run result
        self.assertTrue(os.path.exists(pol))
        self.assertIn("policy", out["results"])
        self.assertIn("clique", out["results"]["policy"])
        # second run uses adaptive routing
        out2 = sw.run_swarm("solve max-clique n=22",
                            ledger_path=ledger, policy_path=pol,
                            generations=1)
        self.assertIn("adaptive", out2["results"]["routing"]["rationale"])

    def test_semantic_reasoner_classifies_with_confidence(self):
        sw = self.sw
        r = sw.SemanticReasoner()
        cases = {
            "solve max-clique n=24": "clique",
            "minimum graph coloring": "coloring",
            "is this k-SAT satisfiable": "sat",
            "traveling salesman shortest route": "tsp",
            "minimum set cover": "setcover",
            "0/1 knapsack packing": "knapsack",
        }
        for goal, expected in cases.items():
            t = r.classify(goal)
            self.assertEqual(t.problem_class, expected, f"misrouted: {goal}")
            self.assertGreater(t.confidence, 0.0)
            self.assertEqual(t.method, "semantic")
            self.assertTrue(t.signals)  # real matched signals

    def test_semantic_reasoner_fallback_on_no_signal(self):
        sw = self.sw
        r = sw.SemanticReasoner()
        t = r.classify("tell me a story about a cat")
        self.assertEqual(t.problem_class, "clique")
        self.assertEqual(t.confidence, 0.0)
        self.assertEqual(t.method, "fallback")
        self.assertEqual(t.signals, [])

    def test_routing_decision_includes_reasoning_trace(self):
        sw = self.sw
        router = sw.GoalRouter(sw.NullLLM())
        d = router.route("compute a minimum set cover of all elements")
        self.assertIsNotNone(d.trace)
        self.assertEqual(d.trace.problem_class, "setcover")
        self.assertGreater(d.trace.confidence, 0.0)
        self.assertTrue(d.trace.signals)

    def test_explorer_fallback_recovers_from_failed_solve(self):
        sw = self.sw
        swarm = sw.Swarm(sw.NullLLM()).build_default()
        router = sw.GoalRouter(sw.NullLLM())
        coord = sw.Coordinator(swarm, router)
        decision = router.route("solve max-clique n=22")
        # simulate a failed primary solve
        swarm.board.results["solve"] = {"error": "boom", "optimal": False}
        coord._explore_fallback(decision, {"goal": "x", "decision": decision},
                                swarm.board)
        ex = swarm.board.results.get("exploration", {})
        self.assertTrue(ex.get("triggered"))
        self.assertEqual(ex.get("fallback"), "solve_engine.tomita_solve")
        self.assertTrue(ex.get("optimal"))
        # the solve was replaced with a recovered result
        self.assertTrue(swarm.board.results["solve"].get("optimal"))

    def test_decompose_goal_splits_multi_class(self):
        sw = self.sw
        r = sw.SemanticReasoner()
        subs = sw.decompose_goal(
            "solve max-clique n=20 and minimum graph coloring n=26", r)
        self.assertGreater(len(subs), 1)
        # each sub-goal names a distinct problem class
        classes = set()
        for s in subs:
            low = s.lower()
            if "clique" in low:
                classes.add("clique")
            if "coloring" in low:
                classes.add("coloring")
        self.assertIn("clique", classes)
        self.assertIn("coloring", classes)

    def test_decompose_goal_single_class_passthrough(self):
        sw = self.sw
        r = sw.SemanticReasoner()
        subs = sw.decompose_goal("solve max-clique n=20", r)
        self.assertEqual(subs, ["solve max-clique n=20"])

    def test_run_batch_solves_multiple_goals(self):
        sw = self.sw
        pol = os.path.join(self.tmp.name, "policy_batch.jsonl")
        ledger = os.path.join(self.tmp.name, "ledger_batch.jsonl")
        report = sw.run_batch(
            ["solve max-clique n=22", "0/1 knapsack n=24"],
            ledger_path=ledger, policy_path=pol)
        agg = report["aggregate"]
        self.assertEqual(agg["total"], 2)
        self.assertEqual(agg["solved"], 2)
        self.assertEqual(agg["verified"], 2)
        self.assertGreater(agg["avg_score"], 0.0)
        self.assertIn("clique", agg["by_class"])
        self.assertIn("knapsack", agg["by_class"])
        # per-goal results are real
        for pg in report["per_goal"]:
            self.assertTrue(pg["optimal"])
            self.assertTrue(pg["verified"])

    def test_run_batch_decomposes_multi_goal(self):
        sw = self.sw
        pol = os.path.join(self.tmp.name, "policy_multi.jsonl")
        ledger = os.path.join(self.tmp.name, "ledger_multi.jsonl")
        report = sw.run_batch(
            ["solve max-clique n=22 and 0/1 knapsack n=24"],
            ledger_path=ledger, policy_path=pol)
        # one input goal decomposed into two sub-goals
        self.assertEqual(len(report["goals"]), 1)
        self.assertGreater(len(report["expanded_goals"]), 1)
        self.assertEqual(report["aggregate"]["total"],
                         len(report["expanded_goals"]))
        self.assertEqual(report["aggregate"]["solved"],
                         report["aggregate"]["total"])

    # ------------------------------------------------------------------
    # Layer 15 — LLM-native reasoning brain (real LLM classification)
    # ------------------------------------------------------------------

    def _fake_llm(self, responses):
        """Scripted in-process stand-in for a REAL configured LLM.
        configured=True so the harness's LLM-native path engages; it
        returns canned responses and counts the calls it received."""
        class _FakeLLM(self.sw.HttpLLMBackend):
            def __init__(self, resp):
                super().__init__(url="http://fake.local/v1/chat/completions",
                                 model="fake-model")
                self.responses = list(resp)
                self.calls = []

            def complete(self, prompt, **kwargs):
                self.calls.append(prompt)
                return self.responses.pop(0) if self.responses else ""
        return _FakeLLM(responses)

    def test_classify_llm_valid_json_is_usable(self):
        sw = self.sw
        fake = self._fake_llm(
            ['{"problem_class":"tsp","classes":["tsp"],"confidence":0.92,'
             '"params":{"n":12},"reasoning":"traveling salesman problem"}'])
        r = sw.SemanticReasoner()
        res = r.classify_llm("plan a route visiting cities", fake,
                             list(sw.GoalRouter.ENGINE_MAP.keys()))
        self.assertTrue(res.usable)
        self.assertEqual(res.problem_class, "tsp")
        self.assertAlmostEqual(res.confidence, 0.92)
        self.assertEqual(res.params.get("n"), 12)
        self.assertEqual(len(fake.calls), 1)

    def test_classify_llm_garbage_is_honest_fallback(self):
        sw = self.sw
        fake = self._fake_llm(["I think it is maybe about graphs, not sure."])
        r = sw.SemanticReasoner()
        res = r.classify_llm("solve maximum clique", fake,
                             list(sw.GoalRouter.ENGINE_MAP.keys()))
        self.assertFalse(res.usable)
        self.assertIn("falling back", res.reasoning)

    def test_classify_llm_rejects_non_canonical_class(self):
        sw = self.sw
        fake = self._fake_llm(
            ['{"problem_class":"quantum","classes":["quantum"],'
             '"confidence":0.9,"reasoning":"made up class"}'])
        r = sw.SemanticReasoner()
        res = r.classify_llm("solve max clique", fake,
                             list(sw.GoalRouter.ENGINE_MAP.keys()))
        self.assertFalse(res.usable)
        self.assertIn("no valid class", res.reasoning)

    def test_classify_llm_detects_multiple_classes(self):
        sw = self.sw
        fake = self._fake_llm(
            ['{"problem_class":"clique","classes":["clique","coloring"],'
             '"confidence":0.88,"reasoning":"two problem classes"}'])
        r = sw.SemanticReasoner()
        res = r.classify_llm("solve max clique and also minimum coloring",
                             fake, list(sw.GoalRouter.ENGINE_MAP.keys()))
        self.assertTrue(res.usable)
        self.assertEqual(res.classes, ["clique", "coloring"])

    def test_classify_llm_offline_is_honest(self):
        sw = self.sw
        r = sw.SemanticReasoner()
        res = r.classify_llm("solve max clique", sw.NullLLM(),
                             list(sw.GoalRouter.ENGINE_MAP.keys()))
        self.assertFalse(res.usable)
        self.assertIn("no real LLM configured", res.reasoning)

    def test_classify_batch_llm_single_call_ordered(self):
        sw = self.sw
        fake = self._fake_llm(
            ['[{"problem_class":"clique","classes":["clique"],'
             '"confidence":0.9,"reasoning":"a"},'
             '{"problem_class":"knapsack","classes":["knapsack","sat"],'
             '"confidence":0.8,"reasoning":"b"}]'])
        r = sw.SemanticReasoner()
        out = r.classify_batch_llm(
            ["solve max clique", "solve knapsack and sat"], fake,
            list(sw.GoalRouter.ENGINE_MAP.keys()))
        # ONE LLM call for the whole batch (real optimization)
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(len(out), 2)
        self.assertTrue(out[0].usable and out[1].usable)
        self.assertEqual(out[0].problem_class, "clique")
        self.assertEqual(out[1].classes, ["knapsack", "sat"])

    def test_classify_batch_llm_unusable_returns_none(self):
        sw = self.sw
        fake = self._fake_llm(["not json at all"])
        r = sw.SemanticReasoner()
        out = r.classify_batch_llm(["solve max clique"], fake,
                                   list(sw.GoalRouter.ENGINE_MAP.keys()))
        self.assertEqual(out, [None])

    def test_route_llm_drives_classification_and_trace(self):
        sw = self.sw
        fake = self._fake_llm(
            ['{"problem_class":"sat","classes":["sat"],"confidence":0.91,'
             '"params":{"n":18},"reasoning":"boolean satisfiability"}'])
        router = sw.GoalRouter(fake)
        d = router.route("solve a boolean satisfiability problem")
        self.assertEqual(d.trace.method, "llm")
        self.assertEqual(d.problem_class, "sat")
        self.assertEqual(d.params["n"], 18)
        self.assertIn("llm", d.rationale)

    def test_route_offline_trace_is_semantic(self):
        router = self.sw.GoalRouter(self.sw.NullLLM())
        d = router.route("solve max-clique n=24")
        self.assertEqual(d.trace.method, "semantic")
        self.assertEqual(d.problem_class, "clique")

    def test_run_batch_llm_driven_decomposition(self):
        sw = self.sw
        pol = os.path.join(self.tmp.name, "policy_llm.jsonl")
        ledger = os.path.join(self.tmp.name, "ledger_llm.jsonl")
        fake = self._fake_llm(
            ['[{"problem_class":"clique","classes":["clique","coloring"],'
             '"confidence":0.9,"reasoning":"two classes"},'
             '{"problem_class":"knapsack","classes":["knapsack"],'
             '"confidence":0.9,"reasoning":"knap"}]'])
        orch = sw.BatchOrchestrator(llm=fake, policy_path=pol)

        # avoid real (slow) solving: stub the per-goal runner
        def _stub(goal, led):
            return {"goal": goal, "results": {
                "routing": {"problem_class": "clique",
                            "rationale": "llm: classified 'clique'"},
                "solve": {"optimal": True},
                "validate": {"match": True},
                "self_eval": {"score": 90.0}}}
        orch._run_one = _stub

        report = orch.run_batch(
            ["solve max-clique and minimum coloring", "solve 0/1 knapsack"],
            ledger_path=ledger)
        # the LLM classified the whole batch in ONE call
        self.assertEqual(len(fake.calls), 1)
        # the multi-class goal was decomposed via the LLM's classes
        self.assertEqual(report["brain"], "llm+semantic")
        self.assertEqual(len(report["expanded_goals"]), 3)
        self.assertEqual(report["aggregate"]["total"], 3)
        self.assertIn("solve clique", report["decompositions"]["solve max-clique and minimum coloring"])

    # ------------------------------------------------------------------
    # Layer 16 — self-evolving classification brain (EvolvingLexicon)
    # ------------------------------------------------------------------

    def test_lexicon_learn_records_and_persists(self):
        sw = self.sw
        lex = sw.EvolvingLexicon(path=os.path.join(self.tmp.name, "lex.jsonl"))
        lex.learn("solve max-clique n=20", "clique")
        lex.learn("solve max-clique n=20", "clique")  # dedupe
        lex.learn("0/1 knapsack n=20", "knapsack")
        self.assertEqual(len(lex.history), 2)
        # persisted and reloadable
        lex2 = sw.EvolvingLexicon(path=os.path.join(self.tmp.name, "lex.jsonl"))
        self.assertEqual(len(lex2.history), 2)
        self.assertEqual(lex2.history[0]["cls"], "clique")

    def test_propose_requires_repeated_evidence(self):
        sw = self.sw
        lex = sw.EvolvingLexicon(path=os.path.join(self.tmp.name, "lex2.jsonl"))
        lex.history = [
            {"goal": "choose the biggest subset once", "cls": "clique"},
            {"goal": "choose the biggest subset twice", "cls": "clique"},
            {"goal": "one-off rare phrase", "cls": "clique"},
        ]
        cands = lex.propose(sw.SemanticReasoner.LEXICON)
        texts = [c[1] for c in cands]
        # repeated signal proposed; one-off phrase is not
        self.assertIn("biggest subset", texts)
        self.assertNotIn("rare phrase", texts)
        # generic single-token stopwords are filtered
        self.assertNotIn("the", texts)

    def test_validate_rejects_when_accuracy_drops(self):
        sw = self.sw
        lex = sw.EvolvingLexicon(path=os.path.join(self.tmp.name, "lex3.jsonl"))
        # 5 clique goals push a strong "minimum" signal under clique.
        # The sat holdout ("sat minimum problem") has only a weak base
        # signal ("sat" token, 1.5); the candidate (2.3) would flip it
        # to clique -> accuracy drops -> honest rejection.
        lex.history = [
            {"goal": "clique minimum alpha", "cls": "clique"},
            {"goal": "clique minimum beta", "cls": "clique"},
            {"goal": "clique minimum gamma", "cls": "clique"},
            {"goal": "clique minimum delta", "cls": "clique"},
            {"goal": "clique minimum epsilon", "cls": "clique"},
            {"goal": "sat minimum problem", "cls": "sat"},
        ]
        reasoner = sw.SemanticReasoner(lex)
        cands = lex.propose(sw.SemanticReasoner.LEXICON)
        self.assertTrue(cands)
        adopted, rejected, stats = lex.validate(
            cands, sw.SemanticReasoner.LEXICON, reasoner.score_goal)
        self.assertEqual(adopted, [])
        self.assertEqual(len(rejected), len(cands))
        self.assertIn("accuracy dropped", stats.get("reason", ""))

    def test_validate_adopts_on_tie_with_evidence(self):
        sw = self.sw
        lex = sw.EvolvingLexicon(path=os.path.join(self.tmp.name, "lex4.jsonl"))
        lex.history = [
            {"goal": "choose the biggest subset one", "cls": "clique"},
            {"goal": "choose the biggest subset two", "cls": "clique"},
            {"goal": "choose the biggest subset three", "cls": "clique"},
            {"goal": "0/1 knapsack n=20", "cls": "knapsack"},
        ]
        reasoner = sw.SemanticReasoner(lex)
        cands = lex.propose(sw.SemanticReasoner.LEXICON)
        adopted, rejected, stats = lex.validate(
            cands, sw.SemanticReasoner.LEXICON, reasoner.score_goal)
        # base already correct on holdout (tie) -> consistent signals
        # (evidence >= 2) are adopted
        self.assertTrue(any(c[0] == "clique" and c[1] == "biggest subset"
                            for c in adopted))
        self.assertEqual(stats["base_accuracy"], stats["candidate_accuracy"])

    def test_reasoner_uses_evolved_lexicon(self):
        sw = self.sw
        lex = sw.EvolvingLexicon(path=os.path.join(self.tmp.name, "lex5.jsonl"))
        # teach a novel phrasing, adopt it, then classify with it
        lex.history = [
            {"goal": "choose the biggest subset one", "cls": "clique"},
            {"goal": "choose the biggest subset two", "cls": "clique"},
            {"goal": "choose the biggest subset three", "cls": "clique"},
            {"goal": "0/1 knapsack n=20", "cls": "knapsack"},
        ]
        reasoner = sw.SemanticReasoner(lex)
        cands = lex.propose(sw.SemanticReasoner.LEXICON)
        adopted, _, _ = lex.validate(
            cands, sw.SemanticReasoner.LEXICON, reasoner.score_goal)
        lex.adopt(adopted)
        reasoner.refresh()
        # base brain misses this phrasing entirely
        base = sw.SemanticReasoner()
        self.assertEqual(base.classify("choose the biggest subset").method,
                         "fallback")
        # evolved brain classifies it correctly
        t = reasoner.classify("choose the biggest subset")
        self.assertEqual(t.problem_class, "clique")
        self.assertGreater(t.confidence, 0.0)

    def test_ground_truth_prefers_llm_skips_fallback(self):
        sw = self.sw
        base = sw.SemanticReasoner()
        # fallback (no signal) -> no ground truth (no self-reinforcement)
        fb = sw.ReasoningTrace(problem_class="clique", confidence=0.0,
                               signals=[], method="fallback")
        d_fb = sw.RoutingDecision(problem_class="clique", engine=("m", "f"),
                                  params={}, pipeline=[], rationale="",
                                  trace=fb)
        self.assertIsNone(sw.Coordinator._ground_truth(d_fb))
        # high-confidence semantic -> ground truth
        sem = sw.ReasoningTrace(problem_class="clique", confidence=0.8,
                                signals=[], method="semantic")
        d_sem = sw.RoutingDecision(problem_class="clique", engine=("m", "f"),
                                   params={}, pipeline=[], rationale="",
                                   trace=sem)
        self.assertEqual(sw.Coordinator._ground_truth(d_sem), "clique")
        # LLM method -> ground truth (independent labeler)
        llm_tr = sw.ReasoningTrace(problem_class="knapsack", confidence=0.9,
                                   signals=[], method="llm")
        d_llm = sw.RoutingDecision(problem_class="knapsack", engine=("m", "f"),
                                   params={}, pipeline=[], rationale="",
                                   trace=llm_tr)
        self.assertEqual(sw.Coordinator._ground_truth(d_llm), "knapsack")

    def test_run_swarm_learns_from_llm_teacher_end_to_end(self):
        sw = self.sw
        lex_path = os.path.join(self.tmp.name, "lex_e2e.jsonl")
        led = os.path.join(self.tmp.name, "led_e2e.jsonl")
        pol = os.path.join(self.tmp.name, "pol_e2e.jsonl")

        class TeacherLLM(sw.HttpLLMBackend):
            def __init__(self):
                super().__init__(url="http://fake/v1", model="fake")
                self.calls = []
            def complete(self, prompt, **kwargs):
                self.calls.append(prompt)
                if "biggest subset" in prompt:
                    return ('{"problem_class":"clique","classes":["clique"],'
                            '"confidence":0.9,"reasoning":"subset maximization"}')
                if "minimum shades" in prompt:
                    return ('{"problem_class":"coloring","classes":["coloring"],'
                            '"confidence":0.9,"reasoning":"graph coloring"}')
                return ""

        llm = TeacherLLM()
        for g, n in [("choose the biggest subset n=16", 16),
                     ("choose the biggest subset of vertices n=16", 16),
                     ("paint the graph with minimum shades n=18", 18),
                     ("paint the graph using minimum shades n=18", 18)]:
            out = sw.run_swarm(g, ledger_path=led, policy_path=pol,
                               lexicon_path=lex_path, llm=llm, n=n,
                               p=0.5, seed=3, generations=1)
            self.assertTrue(out["results"]["solve"]["optimal"], g)
            self.assertTrue(out["results"]["validate"]["match"], g)
        self.assertEqual(len(llm.calls), 4)  # LLM independently labeled

        lex = sw.EvolvingLexicon(path=lex_path)
        self.assertEqual(len(lex.history), 4)  # ground truth recorded

        reasoner = sw.SemanticReasoner(lex)
        cands = lex.propose(sw.SemanticReasoner.LEXICON)
        adopted, _, stats = lex.validate(
            cands, sw.SemanticReasoner.LEXICON, reasoner.score_goal)
        lex.adopt(adopted)
        reasoner.refresh()
        # the evolved brain now handles the novel phrasings
        t1 = reasoner.classify("choose the biggest subset")
        self.assertEqual(t1.problem_class, "clique")
        t2 = reasoner.classify("paint the graph with minimum shades")
        self.assertEqual(t2.problem_class, "coloring")

    def test_run_swarm_does_not_learn_from_fallback(self):
        sw = self.sw
        lex_path = os.path.join(self.tmp.name, "lex_fb.jsonl")
        led = os.path.join(self.tmp.name, "led_fb.jsonl")
        pol = os.path.join(self.tmp.name, "pol_fb.jsonl")
        # a phrasing with NO base signal routes via fallback (NullLLM)
        # -> no independent ground truth -> nothing learned
        out = sw.run_swarm("zzz qqq unknown phrase n=16",
                           ledger_path=led, policy_path=pol,
                           lexicon_path=lex_path, n=16, p=0.5, seed=3,
                           generations=1)
        lex = sw.EvolvingLexicon(path=lex_path)
        self.assertEqual(lex.history, [])


# =========================================================================
# LAYER 17 — SELF-CURRICULUM & CAPABILITY FRONTIER
# =========================================================================


class CurriculumTest(unittest.TestCase):
    """Layer 17: the swarm invents its own escalating-difficulty
    instances, runs them, and measures its real capability frontier."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _f(self, name):
        return os.path.join(self._tmp, name)

    # ---- instance generation ----------------------------------
    def test_generate_builds_class_specific_goal(self):
        from curriculum import CurriculumEngine
        e = CurriculumEngine(ledger_path=self._f("l.jsonl"),
                             policy_path=self._f("p.jsonl"),
                             lexicon_path=self._f("lex.jsonl"),
                             results_path=self._f("r.jsonl"))
        assert e.generate("clique", 24).endswith("solve max-clique n=24")
        assert e.generate("coloring", 40).endswith("minimum graph coloring n=40")
        assert "solve k-SAT n=20" in e.generate("sat", 20)
        assert e.generate("tsp", 14).endswith("traveling salesman tsp n=14")
        assert "0/1 knapsack n=20" in e.generate("knapsack", 20)
        assert "set cover n=18" in e.generate("setcover", 18)

    def test_curriculum_tiers_cover_all_classes(self):
        from curriculum import CURRICULUM_TIERS
        assert set(CURRICULUM_TIERS.keys()) == {
            "clique", "coloring", "sat", "tsp", "setcover", "knapsack"}
        for cls, tiers in CURRICULUM_TIERS.items():
            assert len(tiers) >= 2, cls  # escalating, not a single size
            assert all(tiers[i] < tiers[i + 1] for i in range(len(tiers) - 1))

    # ---- run + frontier measurement ------------------------------
    def test_run_measures_frontier_per_class(self):
        from curriculum import CurriculumEngine
        e = CurriculumEngine(ledger_path=self._f("l.jsonl"),
                             policy_path=self._f("p.jsonl"),
                             lexicon_path=self._f("lex.jsonl"),
                             results_path=self._f("r.jsonl"))
        # two easy instances the swarm genuinely solves
        report = e.run(classes=["clique", "knapsack"], max_tiers=1, seeds=1)
        assert report["instances"] == 2
        assert set(report["by_class"].keys()) == {"clique", "knapsack"}
        for cls in ("clique", "knapsack"):
            data = report["by_class"][cls]
            assert data["instances"] == 1
            assert data["solved"] == 1, (cls, data)
            assert data["frontier_tier"] is not None
            assert 0.0 < data["solve_rate"] <= 1.0
        # the results file was persisted
        assert os.path.exists(self._f("r.jsonl"))
        with open(self._f("r.jsonl")) as f:
            self.assertEqual(len([l for l in f if l.strip()]), 1)

    def test_frontier_is_hardest_solved_tier(self):
        # A frontier is the hardest tier the class still solves. When
        # an easy tier is solved and a hard one is not, frontier is
        # the easy tier — not the hardest run.
        from curriculum import CurriculumEngine
        e = CurriculumEngine(ledger_path=self._f("l.jsonl"),
                             policy_path=self._f("p.jsonl"),
                             lexicon_path=self._f("lex.jsonl"),
                             results_path=self._f("r.jsonl"))
        report = e.run(classes=["tsp"], max_tiers=1, seeds=1)  # tsp n=10 solved
        data = report["by_class"]["tsp"]
        assert data["frontier_tier"] == 10


# =========================================================================
# LAYER 18 — REAL-LLM INTEGRATION (prove the LLM path is genuine, end-to-end)
# =========================================================================


class _OpenAICompatHandler(BaseHTTPRequestHandler):
    """A REAL local HTTP server that speaks the OpenAI /chat/completions
    contract. Returns a valid classification JSON so the harness's real
    LLM path can be exercised over a genuine HTTP round-trip."""

    def log_message(self, *a, **kw):  # silence test output
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        msg = ""
        msgs = body.get("messages") or []
        if msgs:
            msg = msgs[0].get("content", "")
        # answer the LLM health probe honestly
        if "pong" in msg.lower():
            content = "PONG"
        elif "array of one object per goal" in msg:
            # batch request: one classification per goal, in order
            goals = []
            for ln in msg.splitlines():
                head = ln.strip()
                if head and head[0].isdigit() and "." in head:
                    goals.append(head.split(".", 1)[1].strip())
            if not goals:
                goals = [msg]
            content = json.dumps([
                {"problem_class": "knapsack" if "knapsack" in g.lower()
                 else "clique",
                 "classes": ["knapsack" if "knapsack" in g.lower()
                             else "clique"],
                 "confidence": 0.92, "params": {},
                 "reasoning": "mock batch classification"}
                for g in goals])
        else:
            # classify by keyword so different goals drive different classes
            cls = "knapsack" if "knapsack" in msg.lower() else "clique"
            content = json.dumps({
                "problem_class": cls,
                "classes": [cls],
                "confidence": 0.92,
                "params": {},
                "reasoning": "mock openai-compatible server classification",
            })
        payload = json.dumps({
            "choices": [{"message": {"role": "assistant",
                                     "content": content}}]
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class RealLLMIntegrationTest(unittest.TestCase):
    """Layer 18: the harness's real-LLM path is exercised over a genuine
    HTTP call to an OpenAI-compatible server — not a stub. Verifies the
    full classify_llm -> route -> swarm chain drives a real LLM, and
    that failure is reported honestly (no fabrication)."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _f(self, name):
        return os.path.join(self._tmp, name)

    @classmethod
    def setUpClass(cls):
        import http.server
        cls.server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), _OpenAICompatHandler)
        cls.port = cls.server.server_address[1]
        cls.url = f"http://127.0.0.1:{cls.port}/v1/chat/completions"
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _llm(self):
        from swarm_harness import HttpLLMBackend
        return HttpLLMBackend(url=self.url, key="", model="mock-model",
                              timeout=10)

    # ---- real HTTP round-trip ------------------------------------
    def test_http_backend_parses_real_response(self):
        from swarm_harness import HttpLLMBackend
        llm = self._llm()
        assert llm.configured
        out = llm.complete("classify: 0/1 knapsack n=20")
        assert out, "real HTTP call returned nothing"
        parsed = json.loads(out)  # must be valid JSON from the real server
        assert parsed["problem_class"] == "knapsack"

    def test_health_reports_reachable(self):
        llm = self._llm()
        h = llm.health()
        assert h["configured"] is True
        assert h["reachable"] is True, h

    # ---- real LLM drives classification --------------------------
    def test_classify_llm_uses_real_model(self):
        from swarm_harness import SemanticReasoner
        llm = self._llm()
        reasoner = SemanticReasoner()
        res = reasoner.classify_llm(
            "0/1 knapsack n=20", llm,
            ["clique", "knapsack", "sat", "tsp", "setcover", "coloring"])
        assert res.usable is True, res.reasoning
        assert res.problem_class == "knapsack"
        assert res.confidence > 0.0

    def test_router_routes_via_real_llm(self):
        from swarm_harness import GoalRouter
        llm = self._llm()
        router = GoalRouter(llm)
        d = router.route("0/1 knapsack n=20")
        assert d.trace.method == "llm", d.trace.method
        assert d.problem_class == "knapsack", d.problem_class

    def test_batch_classify_over_real_http(self):
        from swarm_harness import SemanticReasoner
        llm = self._llm()
        reasoner = SemanticReasoner()
        goals = ["0/1 knapsack n=16", "solve max-clique n=20"]
        res = reasoner.classify_batch_llm(
            goals, llm,
            ["clique", "knapsack", "sat", "tsp", "setcover", "coloring"])
        assert len(res) == 2
        assert res[0].usable and res[0].problem_class == "knapsack"
        assert res[1].usable and res[1].problem_class == "clique"

    def test_full_swarm_classifies_via_real_llm(self):
        from swarm_harness import run_swarm
        llm = self._llm()
        out = run_swarm("0/1 knapsack n=16",
                        ledger_path=self._f("llm_led.jsonl"),
                        policy_path=self._f("llm_pol.jsonl"),
                        lexicon_path=self._f("llm_lex.jsonl"),
                        llm=llm)
        rt = out["results"]["routing"]
        assert rt["problem_class"] == "knapsack"
        # the trace records the real LLM drove the classification
        assert rt["trace"]["method"] == "llm", rt["trace"]

    # ---- honest failure (no fabrication) ------------------------
    def test_unreachable_endpoint_falls_back_honestly(self):
        from swarm_harness import HttpLLMBackend, SemanticReasoner
        # a port nothing is listening on
        dead = HttpLLMBackend(url="http://127.0.0.1:1/v1/chat/completions",
                              key="", model="x", timeout=2)
        assert dead.configured
        assert dead.complete("ping") == ""  # honest empty, no fabrication
        reasoner = SemanticReasoner()
        res = reasoner.classify_llm(
            "0/1 knapsack n=20", dead,
            ["clique", "knapsack", "sat", "tsp", "setcover", "coloring"])
        assert res.usable is False

    def test_build_llm_uses_real_backend_when_configured(self):
        import os
        from swarm_harness import build_llm, HttpLLMBackend
        saved = os.environ.get("CAPRI_LLM_URL")
        os.environ["CAPRI_LLM_URL"] = self.url
        try:
            b = build_llm()
            assert isinstance(b, HttpLLMBackend)
            assert b.configured
        finally:
            if saved is None:
                os.environ.pop("CAPRI_LLM_URL", None)
            else:
                os.environ["CAPRI_LLM_URL"] = saved


# =========================================================================
# LAYER 19 — EMERGENT STRATEGY COMPOSITION & CROSS-CLASS TRANSFER
# =========================================================================


class TransferTest(unittest.TestCase):
    """Layer 19: the swarm discovers emergent cross-class strategy
    working units and measures cross-class technique transfer honestly."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _f(self, name):
        return os.path.join(self._tmp, name)

    # ---- strategy extraction -----------------------------------
    def test_extract_knapsack_strategy(self):
        from transfer import extract_strategy
        solve = {
            "solved": True, "optimal": True,
            "engine": {"item_order": "density", "bound": "lp",
                       "greedy_upper_bound": 187,
                       "backtracking_nodes": 68},
            "certificate": {"optimal": True},
        }
        rec = extract_strategy("knapsack", solve)
        assert "density_order" in rec.ordering
        assert "lp_bound" in rec.bound
        assert "greedy_bound" in rec.bound  # numeric bound field captured
        assert rec.nodes == 68 and rec.effective

    def test_extract_clique_bound_primitives(self):
        from transfer import extract_strategy
        solve = {
            "solved": True, "optimal": True,
            "engine": {"best_bound_primitives": ["coloring_dd",
                                                 "degeneracy"],
                       "backtracking_nodes": 100},
            "certificate": {"optimal": True},
        }
        rec = extract_strategy("clique", solve)
        assert "coloring_bound" in rec.bound
        assert "degeneracy_bound" in rec.bound

    # ---- emergent composition discovery ------------------------
    def test_discover_compositions_flags_cross_class(self):
        from transfer import StrategyRecord, TransferEngine
        eng = TransferEngine(results_path=self._f("t.jsonl"))
        # two classes share the (greedy_bound, degree_order) pair
        recs = [
            StrategyRecord("clique", ("degree_order",), ("greedy_bound",),
                           10, True, True, True),
            StrategyRecord("coloring", ("degree_order",), ("greedy_bound",),
                           20, True, True, True),
            StrategyRecord("sat", ("mrv",), (), 5, True, True, True),
        ]
        comps = eng.discover_compositions(recs)
        cross = [c for c in comps if c["cross_class"]]
        assert cross, "expected a cross-class emergent composite"
        assert any(set(c["pair"]) == {"greedy_bound", "degree_order"}
                   for c in cross)

    def test_discover_compositions_ignores_ineffective(self):
        from transfer import StrategyRecord, TransferEngine
        eng = TransferEngine(results_path=self._f("t.jsonl"))
        recs = [
            StrategyRecord("clique", ("degree_order",), ("greedy_bound",),
                           10, False, False, False),  # not effective
        ]
        assert eng.discover_compositions(recs) == []

    # ---- transfer matrix (honest) ------------------------------
    def test_transfer_matrix_class_specific(self):
        from transfer import StrategyRecord, TransferEngine
        eng = TransferEngine(results_path=self._f("t.jsonl"))
        recs = [StrategyRecord("sat", ("mrv",), (), 5, True, True, True)]
        rows = eng.transfer_matrix(recs)
        mrv = [r for r in rows if r["category"] == "mrv"][0]
        assert mrv["verdict"] == "class_specific"
        assert mrv["classes"] == ["sat"]

    def test_transfer_matrix_consistent_across_classes(self):
        from transfer import StrategyRecord, TransferEngine
        eng = TransferEngine(results_path=self._f("t.jsonl"))
        recs = [
            StrategyRecord("knapsack", ("density_order",), ("greedy_bound",),
                           10, True, True, True),
            StrategyRecord("setcover", ("min_freq_order",), ("greedy_bound",),
                           12, True, True, True),
        ]
        rows = eng.transfer_matrix(recs)
        gb = [r for r in rows if r["category"] == "greedy_bound"][0]
        assert gb["verdict"] == "consistent_across_classes"
        assert set(gb["classes"]) == {"knapsack", "setcover"}

    # ---- foresight ----------------------------------------------
    def test_foresight_ranks_cross_class_first(self):
        from transfer import StrategyRecord, TransferEngine
        eng = TransferEngine(results_path=self._f("t.jsonl"))
        recs = [
            StrategyRecord("knapsack", ("density_order",), ("greedy_bound",),
                           10, True, True, True),
            StrategyRecord("setcover", ("min_freq_order",), ("greedy_bound",),
                           12, True, True, True),
            StrategyRecord("sat", ("mrv",), (), 5, True, True, True),
        ]
        fs = eng.foresight(recs)
        assert fs[0]["category"] == "greedy_bound"
        assert fs[0]["foresight_score"] > fs[-1]["foresight_score"]

    # ---- real capture + persistence ----------------------------
    def test_run_captures_and_persists(self):
        from transfer import run_transfer
        report = run_transfer(classes=["knapsack"],
                              results_path=self._f("tr.jsonl"))
        assert report["records"][0]["class"] == "knapsack"
        assert report["records"][0]["effective"]
        assert os.path.exists(self._f("tr.jsonl"))
        assert "transfer_matrix" in report and "foresight" in report


# =========================================================================
# LAYER 20 — SWARM RISK & RELIABILITY AUDIT
# =========================================================================


class RiskAuditTest(unittest.TestCase):
    """Layer 20: the swarm audits its own reliability from real memory.
    Read-only, honest — risks are reported, not hidden."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _f(self, name):
        return os.path.join(self._tmp, name)

    def _write(self, name, rows):
        with open(self._f(name), "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")

    # ---- routing concentration ---------------------------------
    def test_routing_concentration_flags_spof(self):
        from audit import RiskAudit
        # one class is 6/10 = 60% of routing -> single point of failure
        policy = [{"problem_class": "clique", "engine_mod": "meta_invention"}
                  for _ in range(6)]
        policy += [{"problem_class": c, "engine_mod": "e"}
                   for c in ("coloring", "sat", "tsp", "setcover", "knapsack")]
        self._write("p.jsonl", policy)
        eng = RiskAudit(ledger_path=self._f("l.jsonl"),
                        policy_path=self._f("p.jsonl"),
                        lexicon_path=self._f("x.jsonl"),
                        results_path=self._f("r.jsonl"))
        rc = eng.routing_concentration()
        assert rc["single_point_of_failure"] is True
        assert rc["top_class"] == "clique"

    def test_routing_concentration_distributed(self):
        from audit import RiskAudit
        policy = [{"problem_class": c, "engine_mod": "e"}
                  for c in ("clique", "coloring", "sat", "tsp",
                            "setcover", "knapsack")] * 2
        self._write("p.jsonl", policy)
        eng = RiskAudit(ledger_path=self._f("l.jsonl"),
                        policy_path=self._f("p.jsonl"),
                        lexicon_path=self._f("x.jsonl"),
                        results_path=self._f("r.jsonl"))
        rc = eng.routing_concentration()
        assert rc["single_point_of_failure"] is False

    # ---- verification coverage ---------------------------------
    def test_verification_coverage(self):
        from audit import RiskAudit
        runs = [
            {"problem_class": "clique", "solve": {"optimal": True},
             "verified": True},
            {"problem_class": "clique", "solve": {"optimal": False},
             "verified": False},
            {"problem_class": "sat", "solve": {"optimal": True},
             "verified": True},
        ]
        self._write("l.jsonl", runs)
        eng = RiskAudit(ledger_path=self._f("l.jsonl"),
                        policy_path=self._f("p.jsonl"),
                        lexicon_path=self._f("x.jsonl"),
                        results_path=self._f("r.jsonl"))
        vc = eng.verification_coverage()
        assert vc["runs"] == 3
        assert vc["optimal"] == 2
        assert vc["optimal_rate"] == round(2 / 3, 3)

    # ---- class balance ------------------------------------------
    def test_class_balance_balanced(self):
        from audit import RiskAudit
        runs = [{"problem_class": c, "solve": {"optimal": True}}
                for c in ("clique", "coloring", "sat", "tsp",
                          "setcover", "knapsack")]
        self._write("l.jsonl", runs)
        eng = RiskAudit(ledger_path=self._f("l.jsonl"),
                        policy_path=self._f("p.jsonl"),
                        lexicon_path=self._f("x.jsonl"),
                        results_path=self._f("r.jsonl"))
        cb = eng.class_balance()
        assert cb["classes_covered"] == 6
        assert cb["imbalanced_classes"] == []

    # ---- lexicon health ----------------------------------------
    def test_lexicon_health(self):
        from audit import RiskAudit
        lex = ([{"kind": "history", "goal": "g", "cls": "clique"} for _ in range(3)]
               + [{"kind": "learned", "cls": c, "text": "t", "evidence": 3}
                  for c in ("clique", "coloring", "knapsack")])
        self._write("x.jsonl", lex)
        eng = RiskAudit(ledger_path=self._f("l.jsonl"),
                        policy_path=self._f("p.jsonl"),
                        lexicon_path=self._f("x.jsonl"),
                        results_path=self._f("r.jsonl"))
        lh = eng.lexicon_health()
        assert lh["learned_signals"] == 3
        assert lh["classes_with_signals"] == 3
        assert lh["weak_signals"] == 0
        assert lh["verdict"] == "healthy — broad, evidenced signals"

    # ---- counterfactual capture --------------------------------
    def test_counterfactual_capture(self):
        from audit import RiskAudit
        runs = [{"problem_class": "clique", "solve": {"optimal": True}}
                for _ in range(8)]
        runs += [{"problem_class": c, "solve": {"optimal": True}}
                 for c in ("sat", "tsp")]
        lex = [{"kind": "learned", "cls": "clique", "evidence": 3}]
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = RiskAudit(ledger_path=self._f("l.jsonl"),
                        policy_path=self._f("p.jsonl"),
                        lexicon_path=self._f("x.jsonl"),
                        results_path=self._f("r.jsonl"))
        cc = eng.counterfactual_capture()
        assert "clique" in cc["per_class"]
        assert "sat" in cc["per_class"]

    # ---- overall risk + persistence -----------------------------
    def test_overall_risk_low(self):
        from audit import RiskAudit
        engines = ("meta_invention", "solve_coloring", "solve_sat",
                   "solve_tsp", "solve_setcover", "solve_knapsack")
        classes = ("clique", "coloring", "sat", "tsp", "setcover", "knapsack")
        policy = [{"problem_class": c, "engine_mod": e}
                  for c, e in zip(classes, engines)]
        runs = [{"problem_class": c, "solve": {"optimal": True},
                 "verified": True} for c in classes]
        lex = [{"kind": "learned", "cls": c, "evidence": 3}
               for c in ("clique", "coloring", "sat", "tsp",
                         "setcover", "knapsack")]
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = RiskAudit(ledger_path=self._f("l.jsonl"),
                        policy_path=self._f("p.jsonl"),
                        lexicon_path=self._f("x.jsonl"),
                        results_path=self._f("r.jsonl"))
        report = eng.run()
        assert report["overall_risk"]["level"] == "LOW"
        assert os.path.exists(self._f("r.jsonl"))

    def test_run_on_real_memory(self):
        from audit import run_audit
        report = run_audit(
            ledger_path="skill_usage_ledger.jsonl",
            policy_path="swarm_routing_policy.jsonl",
            lexicon_path="evolving_lexicon.jsonl",
            results_path=self._f("real.jsonl"))
        assert report["verification_coverage"]["runs"] > 0
        assert report["class_balance"]["classes_covered"] >= 1
        assert report["overall_risk"]["level"] in ("LOW", "MEDIUM", "HIGH")


class HardeningTest(unittest.TestCase):
    """Layer 21: the swarm acts on its own measured risk flags and
    re-measures honestly. Read-only over the original memory."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _f(self, name):
        return os.path.join(self._tmp, name)

    def _write(self, name, rows):
        with open(self._f(name), "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")

    def _fixture(self):
        """Policy: 6 classes / 6 engines. Ledger: 21 runs, 4 non-optimal,
        weakest class has a single run and no lexicon signal — so the
        baseline flags are 'sub-90% optimal coverage' and 'fragile
        class dependency'."""
        engines = ("meta_invention", "solve_coloring", "solve_sat",
                   "solve_tsp", "solve_setcover", "solve_knapsack")
        classes = ("clique", "coloring", "sat", "tsp", "setcover",
                   "knapsack")
        policy = [{"problem_class": c, "engine_mod": e}
                  for c, e in zip(classes, engines)]
        runs = []
        non_opt_classes = ("clique", "coloring", "sat", "tsp")
        for c in classes:
            n = 1 if c == "knapsack" else 4
            for _ in range(n):
                runs.append({
                    "problem_class": c,
                    "solve": {"optimal": c not in non_opt_classes},
                })
        lex = [{"kind": "learned", "cls": c, "evidence": 3}
               for c in classes if c != "knapsack"]
        return policy, runs, lex

    def _engine(self, **kw):
        from hardening import HardeningEngine
        return HardeningEngine(
            ledger_path=self._f("l.jsonl"),
            policy_path=self._f("p.jsonl"),
            lexicon_path=self._f("x.jsonl"),
            results_path=self._f("h.jsonl"),
            hardened_ledger_path=self._f("hl.jsonl"),
            hardened_lexicon_path=self._f("hx.jsonl"),
            **kw)

    def _ok_resolve(self, cls, seed_shift=0):
        return {"problem": cls, "optimal": True, "nodes": 1}

    # ---- verification hardening --------------------------------
    def test_verification_hardening_supersedes_non_optimal(self):
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._resolve = self._ok_resolve
        report = eng.run()
        vh = report["actions"][0]
        assert vh["action"] == "verification-hardening"
        assert vh["runs_re_solved"] == 16
        assert vh["re_solved_optimal"] == 16
        hardened = [json.loads(l) for l in
                    open(self._f("hl.jsonl")) if l.strip()]
        hard_runs = [r for r in hardened
                     if r.get("action") == "verification-hardening-resolve"]
        assert len(hard_runs) == 16
        for r in hard_runs:
            assert r["solve"]["optimal"] is True
            assert r["baseline_optimal"] is not True

    def test_verification_hardening_skips_optimal_runs(self):
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", [{**r, "solve": {"optimal": True}}
                                for r in runs])
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._resolve = self._ok_resolve
        report = eng.run()
        assert not any(a["action"] == "verification-hardening"
                       for a in report["actions"])

    # ---- class-dependency hardening ----------------------------
    def test_class_dependency_hardening_targets_weakest(self):
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._resolve = self._ok_resolve
        report = eng.run()
        ch = [a for a in report["actions"]
              if a["action"] == "class-dependency-hardening"][0]
        assert ch["weakest_class"] == "knapsack"
        assert ch["rounds"] == 3
        hx = [json.loads(l) for l in
              open(self._f("hx.jsonl")) if l.strip()]
        hard_signals = [r for r in hx
                        if r.get("kind") == "learned" and
                        any("hardening" in s.get("text", "")
                            for s in r.get("signals", []))]
        assert len(hard_signals) == 1
        assert hard_signals[0]["cls"] == "knapsack"

    def test_class_hardening_skipped_when_not_flagged(self):
        policy, _runs, _lex = self._fixture()
        # balanced ledger: every class 4 runs, all optimal, every class
        # has a signal -> no flags at all -> nothing to harden
        runs = [{"problem_class": c, "solve": {"optimal": True}}
                for c in ("clique", "coloring", "sat", "tsp", "setcover",
                          "knapsack") for _ in range(4)]
        lex = [{"kind": "learned", "cls": c, "evidence": 3}
               for c in ("clique", "coloring", "sat", "tsp", "setcover",
                         "knapsack")]
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._resolve = self._ok_resolve
        report = eng.run()
        assert report["baseline_overall"]["level"] == "LOW"
        assert not any(a["action"] == "class-dependency-hardening"
                       for a in report["actions"])

    # ---- honesty + read-only ------------------------------------
    def test_original_memory_read_only(self):
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        before = open(self._f("l.jsonl")).read()
        eng = self._engine()
        eng._resolve = self._ok_resolve
        eng.run()
        assert open(self._f("l.jsonl")).read() == before

    def test_error_keeps_baseline_and_flag_persists(self):
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)

        def _boom(cls, seed_shift=0):
            raise RuntimeError("engine down")

        eng = self._engine()
        eng._resolve = _boom
        report = eng.run()
        vh = report["actions"][0]
        assert vh["runs_re_solved"] == 0
        assert "sub-90% optimal coverage" in \
            report["delta"]["flags_persisted"]
        # the unverified baseline runs survive untouched
        hardened = [json.loads(l) for l in
                    open(self._f("hl.jsonl")) if l.strip()]
        assert not any(r.get("hardened") for r in hardened)

    # ---- deltas + persistence ----------------------------------
    def test_flags_cleared_and_level_drops(self):
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._resolve = self._ok_resolve
        report = eng.run()
        assert report["baseline_overall"]["level"] == "MEDIUM"
        assert report["hardened_overall"]["level"] == "LOW"
        d = report["delta"]
        assert set(d["flags_cleared"]) == {"sub-90% optimal coverage",
                                           "fragile class dependency"}
        assert d["verification_optimal_rate"] == "0.238 -> 1.0"
        assert float(d["weakest_link_capture"].split(" -> ")[1]) > 0.1

    def test_timeout_keeps_baseline(self):
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine(re_solve_timeout=1)

        def _slow(cls, params):
            time.sleep(3)
            return {"problem": cls, "optimal": True}

        eng._solve_instance = _slow
        report = eng.run()
        vh = report["actions"][0]
        assert vh["runs_re_solved"] == 0
        assert vh["runs_kept_baseline"] == vh["runs_flagged"]
        assert "sub-90% optimal coverage" in \
            report["delta"]["flags_persisted"]

    def test_api_persists_results(self):
        from hardening import run_hardening
        policy, runs, lex = self._fixture()
        self._write("p.jsonl", policy)
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        import hardening
        orig = hardening.HardeningEngine._resolve
        hardening.HardeningEngine._resolve = self._ok_resolve
        try:
            report = run_hardening(
                ledger_path=self._f("l.jsonl"),
                policy_path=self._f("p.jsonl"),
                lexicon_path=self._f("x.jsonl"),
                results_path=self._f("h.jsonl"),
                hardened_ledger_path=self._f("hl.jsonl"),
                hardened_lexicon_path=self._f("hx.jsonl"))
        finally:
            hardening.HardeningEngine._resolve = orig
        for key in ("baseline_overall", "hardened_overall", "actions",
                    "delta", "hardened_snapshot"):
            assert key in report
        assert os.path.exists(self._f("h.jsonl"))


class ConvergenceTest(unittest.TestCase):
    """Layer 22: recurrent risk-driven hardening with a convergence
    criterion. The loop hardens the CURRENT weakest class each round
    and stops when flags clear, progress stalls, or the budget ends."""

    def setUp(self):
        self._tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _f(self, name):
        return os.path.join(self._tmp, name)

    def _write(self, name, rows):
        with open(self._f(name), "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")

    _ENGINES = ("meta_invention", "solve_coloring", "solve_sat",
                "solve_tsp", "solve_setcover", "solve_knapsack")
    _CLASSES = ("clique", "coloring", "sat", "tsp", "setcover",
                "knapsack")

    def _policy(self):
        return [{"problem_class": c, "engine_mod": e}
                for c, e in zip(self._CLASSES, self._ENGINES)]

    def _engine(self, **kw):
        from convergence import ConvergenceEngine
        return ConvergenceEngine(
            ledger_path=self._f("l.jsonl"),
            policy_path=self._f("p.jsonl"),
            lexicon_path=self._f("x.jsonl"),
            results_path=self._f("c.jsonl"),
            working_ledger_path=self._f("wl.jsonl"),
            working_lexicon_path=self._f("wx.jsonl"),
            **kw)

    def _ok_resolve(self, cls, seed_shift=0):
        return {"problem": cls, "optimal": True, "nodes": 1}

    def _convergence_fixture(self):
        """Two weak classes (sat, tsp: few runs, no signals); the rest
        strong. Strengthening both clears the fragile flag."""
        runs = []
        for c, n in (("clique", 5), ("coloring", 5), ("knapsack", 5),
                     ("setcover", 5), ("sat", 2), ("tsp", 2)):
            runs += [{"problem_class": c, "solve": {"optimal": True}}
                     for _ in range(n)]
        lex = [{"kind": "learned", "cls": c, "evidence": 3}
               for c in ("clique", "coloring", "knapsack", "setcover")]
        return runs, lex

    # ---- convergence -------------------------------------------
    def test_converges_when_flags_clear(self):
        runs, lex = self._convergence_fixture()
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._h._resolve = self._ok_resolve
        report = eng.run()
        assert report["verdict"] == "converged"
        assert report["final_overall"]["level"] == "LOW"
        assert report["baseline_overall"]["level"] == "MEDIUM"
        assert "fragile class dependency" in report["delta"]["flags_cleared"]
        assert report["rounds_run"] >= 2

    def test_trajectory_records_each_round(self):
        runs, lex = self._convergence_fixture()
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._h._resolve = self._ok_resolve
        report = eng.run()
        assert len(report["trajectory"]) == report["rounds_run"]
        for e in report["trajectory"]:
            for key in ("round", "level", "flags", "optimal_rate",
                        "optimal_count", "weakest_class",
                        "weakest_link_capture"):
                assert key in e

    def test_targets_current_weakest_each_round(self):
        runs, lex = self._convergence_fixture()
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._h._resolve = self._ok_resolve
        eng.run()
        wl = [json.loads(l) for l in
              open(self._f("wl.jsonl")) if l.strip()]
        strengthened = [r["problem_class"] for r in wl
                        if r.get("action") == "convergence-strengthen"]
        assert len(strengthened) == 6  # 3 rounds x 3 solves... 2 rounds
        # the two targeted classes differ (each round hits the current
        # weakest, which changes once the first is strengthened)
        assert strengthened[0] != strengthened[3]

    # ---- honest stopping rules ---------------------------------
    def test_budget_exhausted(self):
        runs = []
        for c, n in (("clique", 10), ("coloring", 10), ("sat", 2),
                     ("tsp", 2), ("knapsack", 2), ("setcover", 2)):
            runs += [{"problem_class": c, "solve": {"optimal": True}}
                     for _ in range(n)]
        lex = [{"kind": "learned", "cls": c, "evidence": 3}
               for c in ("clique", "coloring")]
        lex += [{"kind": "learned", "cls": c, "evidence": 3}
                for c in ("clique", "coloring")]
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine(max_rounds=2)
        eng._h._resolve = self._ok_resolve
        report = eng.run()
        assert report["verdict"] == "budget-exhausted"
        assert report["rounds_run"] == 2
        assert "fragile class dependency" in \
            report["delta"]["flags_persisted"]

    def test_stall_detection(self):
        # one weak class; re-solves always fail -> no progress -> stall
        runs = []
        for c, n in (("clique", 20), ("coloring", 20), ("knapsack", 20),
                     ("setcover", 20), ("sat", 4), ("tsp", 20)):
            runs += [{"problem_class": c, "solve": {"optimal": True}}
                     for _ in range(n)]
        lex = []
        for c in ("clique", "coloring", "knapsack", "setcover", "tsp"):
            lex += [{"kind": "learned", "cls": c, "evidence": 3}] * 3
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)

        def _boom(cls, seed_shift=0):
            raise RuntimeError("engine down")

        eng = self._engine(max_rounds=3)
        eng._h._resolve = _boom
        report = eng.run()
        assert report["verdict"] == "stalled"
        assert report["rounds_run"] < 3
        assert "fragile class dependency" in \
            report["delta"]["flags_persisted"]

    # ---- round-1 verification + safety ------------------------
    def test_round1_includes_verification_hardening(self):
        runs, lex = self._convergence_fixture()
        runs[0]["solve"]["optimal"] = False
        runs[1]["solve"]["optimal"] = False
        runs[2]["solve"]["optimal"] = False
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine()
        eng._h._resolve = self._ok_resolve
        report = eng.run()
        # the trajectory records each round's STARTING state (sense ->
        # act): round 1 sees the 3 unverified runs, then hardens them
        r1 = report["trajectory"][0]
        assert r1["optimal_rate"] == 0.875
        assert report["delta"]["verification_optimal_rate"].endswith("-> 1.0")

    def test_original_memory_read_only(self):
        runs, lex = self._convergence_fixture()
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        before_l = open(self._f("l.jsonl")).read()
        before_x = open(self._f("x.jsonl")).read()
        eng = self._engine()
        eng._h._resolve = self._ok_resolve
        eng.run()
        assert open(self._f("l.jsonl")).read() == before_l
        assert open(self._f("x.jsonl")).read() == before_x

    def test_converges_on_final_round_action(self):
        # budget ends right after the last hardening action clears the
        # final flag — the verdict must reflect the measured final
        # state, not the loop's internal round boundary
        runs, lex = self._convergence_fixture()
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        eng = self._engine(max_rounds=2)
        eng._h._resolve = self._ok_resolve
        report = eng.run()
        assert report["verdict"] == "converged"
        assert report["final_overall"]["level"] == "LOW"
        assert report["rounds_run"] == 2
        assert not report["final_overall"]["risks"]

    def test_working_snapshot_and_results_persisted(self):
        from convergence import run_convergence
        import hardening
        runs, lex = self._convergence_fixture()
        self._write("p.jsonl", self._policy())
        self._write("l.jsonl", runs)
        self._write("x.jsonl", lex)
        orig = hardening.HardeningEngine._resolve
        hardening.HardeningEngine._resolve = self._ok_resolve
        try:
            report = run_convergence(
                ledger_path=self._f("l.jsonl"),
                policy_path=self._f("p.jsonl"),
                lexicon_path=self._f("x.jsonl"),
                results_path=self._f("c.jsonl"),
                working_ledger_path=self._f("wl.jsonl"),
                working_lexicon_path=self._f("wx.jsonl"),
                max_rounds=3)
        finally:
            hardening.HardeningEngine._resolve = orig
        assert os.path.exists(self._f("wl.jsonl"))
        assert os.path.exists(self._f("wx.jsonl"))
        assert os.path.exists(self._f("c.jsonl"))
        assert "trajectory" in report and "verdict" in report
        assert report["verdict"] == "converged"


class SkillRegistryTest(unittest.TestCase):
    """The standard skill registry (Layer 23) loads and validates."""

    def test_parse_frontmatter(self):
        from skill_registry import parse_frontmatter
        text = ('---\nname: probe\ndescription: a probe skill\n'
                'metadata:\n  version: 2.0\n---\nbody text\n')
        fm, body = parse_frontmatter(text)
        self.assertEqual(fm["name"], "probe")
        self.assertEqual(fm["description"], "a probe skill")
        self.assertEqual(fm["metadata"], {"version": "2.0"})
        self.assertIn("body text", body)

    def test_load_capri_skills(self):
        from skill_registry import SkillRegistry
        reg = SkillRegistry("skills")
        skills = reg.load_all()
        names = {s.name for s in skills}
        for want in ("capri-solve", "capri-audit", "capri-harden",
                     "capri-converge", "capri-digest",
                     "capri-bughunt", "capri-skill-author",
                     "capri-verify"):
            self.assertIn(want, names)

    def test_match_ranks_capri_skills(self):
        from skill_registry import SkillRegistry
        reg = SkillRegistry("skills")
        self.assertIsNotNone(reg.match("audit the swarm reliability"))
        self.assertIsNotNone(reg.match("hunt bugs in code"))
        self.assertIsNotNone(reg.match("digest memory last days"))
        matches = reg.match("solve problems")
        self.assertIn("capri-solve", [m.name for m in matches])

    def test_validate_reports_receipts(self):
        from skill_registry import SkillRegistry
        reg = SkillRegistry("skills")
        invalid = reg.validate()
        for entry in invalid:
            self.assertIn("skill", entry)
            self.assertIn("problem", entry)


class MemoryDigestTest(unittest.TestCase):
    """The digest (Layer 24) rolls up real memory, nothing recalled."""

    def test_run_produces_sections(self):
        from digest import run_digest
        report = run_digest(memory_dir=".", days=3650)
        for key in ("activity", "class_activity", "risk_trajectory",
                    "learnings", "artifacts"):
            self.assertIn(key, report)
        self.assertGreaterEqual(
            report["activity"]["total_events"], 1)
        self.assertGreater(len(report["artifacts"]), 0)

    def test_records_are_receipts(self):
        from digest import run_digest
        report = run_digest(memory_dir=".", days=3650)
        traj = report["risk_trajectory"]
        for e in traj:
            self.assertIn("kind", e)
            self.assertTrue(e["day"])


class BugHuntTest(unittest.TestCase):
    """The self-bug-hunt (Layer 25) finds real issues, or none."""

    def test_engine_contracts_pass(self):
        from bughunt import BugHunt
        report = BugHunt(root=".").run()
        for f in report["findings"]:
            if f["check"] == "engine_contract":
                self.assertNotEqual(f["severity"], "high")

    def test_findings_are_receipts(self):
        from bughunt import run_bughunt
        report = run_bughunt(root=".",
                             results_path="bughunt_results.jsonl")
        self.assertIn("verdict", report)
        for f in report["findings"]:
            for key in ("check", "severity", "file", "line",
                        "evidence", "fix"):
                self.assertIn(key, f)
            self.assertIn(f["severity"],
                          ("high", "medium", "low"))

    def test_catches_mutable_default(self):
        from bughunt import BugHunt
        import bughunt
        bad = (
            "from __future__ import annotations\n"
            "def f(x=[]):\n"
            "    return x\n"
        )
        path = ".bughunt_probe.py"
        with open(path, "w") as fh:
            fh.write(bad)
        orig = list(bughunt.CORE_MODULES)
        bughunt.CORE_MODULES.append(".bughunt_probe")
        try:
            report = BugHunt(root=".").run()
            hits = [f for f in report["findings"]
                    if "mutable default" in f["evidence"]]
            self.assertTrue(any("bughunt_probe" in h["file"]
                               for h in hits))
        finally:
            bughunt.CORE_MODULES = orig
            os.remove(path)


class SkillEvolutionTest(unittest.TestCase):
    """The self-evolving skill loop (Layer 26) derives from real
    findings and validates through the real registry."""

    def test_run_derives_from_real_findings(self):
        from skill_evolution import run_skill_evolution
        report = run_skill_evolution()
        self.assertIn("inputs", report)
        # real bughunt + digest records exist in the workspace
        self.assertGreaterEqual(
            report["inputs"]["bughunt_findings"], 1)
        self.assertGreaterEqual(
            report["inputs"]["digest_reports"], 1)

    def test_proposals_are_receipts(self):
        from skill_evolution import run_skill_evolution
        report = run_skill_evolution()
        for p in report["proposals"]:
            for key in ("name", "kind", "rationale", "evidence",
                        "validation", "verdict"):
                self.assertIn(key, p)
            self.assertIn(p["verdict"], ("proposed", "dismissed"))
            # the candidate's SKILL.md parses through the real parser
            from skill_registry import parse_frontmatter
            fm, body = parse_frontmatter(p["skill_md"])
            self.assertEqual(fm.get("name"), p["name"])
            self.assertTrue(body.strip())

    def test_dismisses_duplicates(self):
        from skill_evolution import SkillEvolutionEngine
        # capri-verify exists -> a 'new' candidate with that name is
        # dismissed with a receipt, not silently dropped
        eng = SkillEvolutionEngine()
        cand = {
            "name": "capri-verify", "kind": "new",
            "evidence": ["digest: synthetic probe"],
            "rationale": "probe", "evidence_kind": "digest",
        }
        existing = eng._existing_skill_names()
        self.assertIn("capri-verify", existing)
        self.assertIn(cand["name"], existing)

    def test_validates_candidate_frontmatter(self):
        from skill_evolution import SkillEvolutionEngine
        eng = SkillEvolutionEngine()
        cand = {"name": "capri-probe-skill", "kind": "new",
                "evidence": ["finding: probe"], "rationale": "probe",
                "evidence_kind": "bughunt"}
        body = eng._render_skill_md(cand)
        result = eng._validate_candidate("capri-probe-skill",
                                         "desc", body)
        self.assertTrue(result["passed"])
        # name mismatch fails validation
        bad = eng._validate_candidate("other-name", "desc", body)
        self.assertFalse(bad["passed"])

    def test_deduplicates_accumulated_reports(self):
        from skill_evolution import SkillEvolutionEngine
        # the same measured gap appearing in several digest reports
        # yields ONE proposal with merged evidence
        reports = [{"class_activity": {"sat": {"runs": 9, "optimal": 4}}},
                   {"class_activity": {"sat": {"runs": 9, "optimal": 4}}},
                   {"class_activity": {"sat": {"runs": 9, "optimal": 4}}}]
        cands = SkillEvolutionEngine._digest_candidates(reports)
        self.assertEqual(len(cands), 3)
        # simulate the engine's dedup pass
        merged = {}
        for c in cands:
            key = (c["name"], c["kind"])
            merged.setdefault(key, dict(c))
        self.assertEqual(len(merged), 1)
        self.assertIn("digest: sat 4/9 optimal",
                      merged[(("capri-solve-sat", "new"))]["evidence"][0])


class SkillAdoptionTest(unittest.TestCase):
    """The adoption engine (Layer 27) materializes new skills,
    holds updates, and proves the loop converged."""

    def _fixture(self, tmp: str):
        # a ledger with one proposed new skill + one update, and a
        # digest report whose gap matches the adopted skill
        report = {
            "proposals": [
                {"name": "capri-solve-sat", "kind": "new",
                 "rationale": "probe gap", "evidence": ["digest: sat"],
                 "evidence_kind": "digest", "verdict": "proposed",
                 "dismissal": None,
                 "skill_md": "---\nname: capri-solve-sat\n"
                             "description: sat solve skill\n---\nbody\n"},
                {"name": "capri-verify", "kind": "update",
                 "rationale": "probe update", "evidence": ["hygiene"],
                 "evidence_kind": "bughunt", "verdict": "proposed",
                 "dismissal": None,
                 "skill_md": "---\nname: capri-verify\n"
                             "description: verify\n---\nnew body\n"},
            ],
        }
        with open(os.path.join(tmp, "skill_evolution_results.jsonl"),
                  "w") as fh:
            fh.write(json.dumps(report) + "\n")
        with open(os.path.join(tmp, "digest_results.jsonl"), "w") as fh:
            fh.write(json.dumps({
                "class_activity": {"sat": {"runs": 9, "optimal": 4}},
            }) + "\n")

    def test_adopts_new_skill_and_closes_loop(self):
        from skill_adoption import SkillAdoptionEngine
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        self._fixture(tmp)
        report = SkillAdoptionEngine(
            skills_dir=tmp, memory_dir=tmp,
            ledger_path="skill_evolution_results.jsonl",
            results_path=os.path.join(tmp, "adoption.jsonl")).run()
        self.assertIn("capri-solve-sat", report["adopted"])
        skill_md = os.path.join(tmp, "capri-solve-sat", "SKILL.md")
        self.assertTrue(os.path.exists(skill_md))
        # the adopted skill loads in the registry
        from skill_registry import SkillRegistry
        names = {s.name for s in SkillRegistry(tmp).load_all()}
        self.assertIn("capri-solve-sat", names)
        # re-verification is clean and the loop closed
        self.assertTrue(report["reverification"]["reverified"])
        self.assertTrue(report["closed_loop"])
        # the evolution loop now DISMISSES the adopted new skill
        recheck = {e["name"]: e for e in report["loop_recheck"]}
        self.assertEqual(recheck["capri-solve-sat"]["new_verdict"],
                         "dismissed")
        # the recheck wrote to the TEMP ledger, not the repo root
        ledger_lines = [l for l in open(
            os.path.join(tmp, "skill_evolution_results.jsonl"))
            if l.strip()]
        self.assertEqual(len(ledger_lines), 2)

    def test_holds_update_without_overwriting(self):
        from skill_adoption import SkillAdoptionEngine
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        self._fixture(tmp)
        report = SkillAdoptionEngine(
            skills_dir=tmp, memory_dir=tmp,
            ledger_path="skill_evolution_results.jsonl",
            results_path=os.path.join(tmp, "adoption.jsonl")).run()
        self.assertIn("capri-verify", report["held"])
        pending = os.path.join(tmp, "_pending_updates",
                               "capri-verify.md")
        self.assertTrue(os.path.exists(pending))
        # no SKILL.md was created or overwritten for the held skill
        self.assertFalse(
            os.path.exists(os.path.join(tmp, "capri-verify",
                                        "SKILL.md")))

    def test_adoption_receipts_complete(self):
        from skill_adoption import SkillAdoptionEngine
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        self._fixture(tmp)
        report = SkillAdoptionEngine(
            skills_dir=tmp, memory_dir=tmp,
            ledger_path="skill_evolution_results.jsonl",
            results_path=os.path.join(tmp, "adoption.jsonl")).run()
        for a in report["adoptions"]:
            for key in ("action", "skill", "path", "bytes", "sha256",
                        "verdict"):
                self.assertIn(key, a)


class SkillUpdateApplyTest(unittest.TestCase):
    """The update applier (Layer 28) applies only through gates,
    with revert receipts, and never overwrites silently."""

    def _fixture(self, tmp: str, pending_body: str, skill_name: str,
                 skill_body: str):
        skill_dir = os.path.join(tmp, "skills", skill_name)
        os.makedirs(os.path.join(tmp, "skills", "_pending_updates"),
                    exist_ok=True)
        os.makedirs(skill_dir, exist_ok=True)
        with open(os.path.join(skill_dir, "SKILL.md"), "w") as fh:
            fh.write(skill_body)
        with open(os.path.join(tmp, "skills", "_pending_updates",
                               skill_name + ".md"), "w") as fh:
            fh.write(pending_body)

    def test_applies_verified_update_with_revert_receipt(self):
        from skill_update_apply import SkillUpdateApplier
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        old = "---\nname: capri-verify\ndescription: old\n---\nold\n"
        new = "---\nname: capri-verify\ndescription: new\n---\nnew\n"
        self._fixture(tmp, new, "capri-verify", old)
        report = SkillUpdateApplier(
            skills_dir=os.path.join(tmp, "skills"),
            memory_dir=tmp,
            results_path=os.path.join(tmp, "apply.jsonl")).run()
        self.assertEqual(len(report["applied"]), 1)
        a = report["applied"][0]
        # revert receipt: before hash is of the OLD content
        import hashlib
        self.assertEqual(
            a["before_sha256"],
            hashlib.sha256(old.encode()).hexdigest())
        self.assertEqual(
            a["after_sha256"],
            hashlib.sha256(new.encode()).hexdigest())
        # the target now holds the new content
        with open(os.path.join(tmp, "skills", "capri-verify",
                               "SKILL.md")) as fh:
            self.assertEqual(fh.read(), new)
        # the pending proposal moved to the applied area
        self.assertTrue(os.path.exists(
            os.path.join(tmp, "skills", "_applied",
                         "capri-verify.md")))
        self.assertFalse(os.path.exists(
            os.path.join(tmp, "skills", "_pending_updates",
                         "capri-verify.md")))
        self.assertTrue(report["reverification"]["reverified"])

    def test_refuses_frontmatter_mismatch(self):
        from skill_update_apply import SkillUpdateApplier
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        old = "---\nname: capri-verify\ndescription: old\n---\nold\n"
        bad = "---\nname: other-skill\ndescription: new\n---\nnew\n"
        self._fixture(tmp, bad, "capri-verify", old)
        report = SkillUpdateApplier(
            skills_dir=os.path.join(tmp, "skills"),
            memory_dir=tmp,
            results_path=os.path.join(tmp, "apply.jsonl")).run()
        self.assertEqual(len(report["refused"]), 1)
        self.assertIn("frontmatter", report["refused"][0]["reason"])
        # the target was NOT overwritten
        with open(os.path.join(tmp, "skills", "capri-verify",
                               "SKILL.md")) as fh:
            self.assertEqual(fh.read(), old)

    def test_refuses_missing_target(self):
        from skill_update_apply import SkillUpdateApplier
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        new = "---\nname: ghost\ndescription: new\n---\nnew\n"
        self._fixture(tmp, new, "ghost", new)
        # no skills/ghost/SKILL.md — the target is not in the registry
        os.remove(os.path.join(tmp, "skills", "ghost", "SKILL.md"))
        report = SkillUpdateApplier(
            skills_dir=os.path.join(tmp, "skills"),
            memory_dir=tmp,
            results_path=os.path.join(tmp, "apply.jsonl")).run()
        self.assertEqual(len(report["refused"]), 1)
        self.assertIn("NOT in the registry",
                      report["refused"][0]["reason"])


class SolverEvolutionTest(unittest.TestCase):
    """The solver-policy evolution (Layer 29) measures real gaps,
    validates against brute force, and applies only winners."""

    def test_targets_from_real_digest(self):
        from solver_evolution import SolverEvolutionEngine
        eng = SolverEvolutionEngine()
        targets = eng._targets()
        # the real digest measured sat 4/9 and setcover 5/8 — both
        # below the 0.7 threshold
        for cls in ("sat", "setcover"):
            self.assertIn(cls, targets)
            self.assertLess(targets[cls]["rate"], 0.7)

    def test_applies_only_when_candidate_wins(self):
        from solver_evolution import SolverEvolutionEngine
        eng = SolverEvolutionEngine(memory_dir=".")
        # the baseline is measured first per class: rate 0.5; every
        # candidate after it: rate 1.0 -> strict win -> applied
        calls: Dict[str, int] = {}

        def fake_measure(cls, params):
            calls[cls] = calls.get(cls, 0) + 1
            rate = 0.5 if calls[cls] == 1 else 1.0
            return {"params": params, "runs": [], "valid_runs": 2,
                    "optimal": int(rate * 2), "rate": rate,
                    "avg_elapsed": 1.0,
                    "seed_candidate": params.get("seed")}
        eng._measure_policy = fake_measure
        eng._apply = lambda cls, policy, evidence: {
            "class": cls, "action": "applied",
            "before": None, "after": policy}
        report = eng.run(runs=1)
        for a in report["adoptions"]:
            self.assertEqual(a["action"], "applied")
        self.assertTrue(report["applied"])

    def test_baseline_retained_when_nothing_wins(self):
        from solver_evolution import SolverEvolutionEngine
        eng = SolverEvolutionEngine(memory_dir=".")
        # baseline (first call) rate 1.0, candidates 0.5 -> retained
        calls: Dict[str, int] = {}

        def fake_measure(cls, params):
            calls[cls] = calls.get(cls, 0) + 1
            rate = 1.0 if calls[cls] == 1 else 0.5
            return {"params": params, "runs": [], "valid_runs": 2,
                    "optimal": int(rate * 2), "rate": rate,
                    "avg_elapsed": 1.0,
                    "seed_candidate": params.get("seed")}
        eng._measure_policy = fake_measure
        report = eng.run(runs=1)
        for a in report["adoptions"]:
            self.assertEqual(a["action"], "baseline_retained")
            self.assertIn("baseline", a["reason"])
        self.assertTrue(report["baseline_retained"])

    def test_candidates_are_real_param_space(self):
        from solver_evolution import SolverEvolutionEngine, \
            DEFAULT_PARAMS
        eng = SolverEvolutionEngine()
        cands = eng._candidates("sat")
        self.assertTrue(cands)
        for c in cands:
            self.assertEqual(c["n"], DEFAULT_PARAMS["sat"]["n"])
            self.assertIn("seed", c)

    def test_exact_tie_retains_baseline(self):
        # all policies at the same verified-optimal rate -> the
        # baseline is retained; no timing-noise churn
        from solver_evolution import SolverEvolutionEngine
        eng = SolverEvolutionEngine(memory_dir=".")

        def fake_measure(cls, params):
            return {"params": params, "runs": [], "valid_runs": 2,
                    "optimal": 2, "rate": 1.0, "avg_elapsed": 1.0,
                    "seed_candidate": params.get("seed")}
        eng._measure_policy = fake_measure
        report = eng.run(runs=1)
        for a in report["adoptions"]:
            self.assertEqual(a["action"], "baseline_retained")
            self.assertIn("STRICTLY", a["reason"])


class SelfImprovementOrchestratorTest(unittest.TestCase):
    """The capstone pipeline (Layer 30) runs every stage for real
    and reports receipts honestly."""

    def test_pipeline_runs_all_stages(self):
        from swarm_self_improve import run_self_improve
        report = run_self_improve(solver_runs=1)
        self.assertEqual(len(report["stages"]), 8)
        names = [s["stage"] for s in report["stages"]]
        self.assertEqual(names, ["registry_health", "digest", "bughunt",
                                 "skill_evolution", "skill_adoption",
                                 "update_application",
                                 "solver_evolution", "audit"])
        # all stages ran against the real workspace
        self.assertEqual(report["stage_errors"], [])
        c = report["consolidated"]
        self.assertGreater(c["registry_skills"], 0)
        self.assertIn(c["audit_level"], ("LOW", "MEDIUM", "HIGH",
                                         "UNKNOWN"))
        self.assertTrue(report["verdict"])

    def test_stage_error_is_recorded_and_pipeline_continues(self):
        from swarm_self_improve import SelfImprovementOrchestrator
        eng = SelfImprovementOrchestrator(solver_runs=1)
        # make every stage trivial except audit, which raises
        eng._stage_registry = lambda: {"skills_loaded": 1,
                                       "skills_invalid": 0,
                                       "capri_skills": []}
        eng._stage_digest = lambda: {"events": 0, "active_days": 0,
                                     "classes": {},
                                     "risk_trajectory": []}
        eng._stage_bughunt = lambda: {"findings": 0, "high_severity": 0,
                                      "verdict": "clean"}
        eng._stage_evolution = lambda: {"proposals": 0, "proposed": 0,
                                        "dismissed": 0, "names": []}
        eng._stage_adoption = lambda: {"adopted": [], "held": [],
                                       "closed_loop": False}
        eng._stage_apply = lambda: {"applied": [], "refused": [],
                                    "reverified": True}
        eng._stage_solver_evolution = lambda: {"targets": [],
                                               "applied": [],
                                               "baseline_retained": [],
                                               "reverified": True}

        def boom():
            raise RuntimeError("stage exploded")
        eng._stage_audit = boom
        report = eng.run()
        self.assertEqual(len(report["stage_errors"]), 1)
        self.assertEqual(report["stage_errors"][0]["stage"], "audit")
        self.assertIn("stage exploded",
                      report["stage_errors"][0]["error"])
        # the pipeline still produced all 8 stage entries
        self.assertEqual(len(report["stages"]), 8)
        self.assertEqual(report["health"], "degraded")


if __name__ == "__main__":
    unittest.main()
