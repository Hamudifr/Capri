"""Distill slice tests: arena solvers verified against brute force."""

from __future__ import annotations

import unittest

import solve_knapsack as knapsack
import solve_sat as sat
import solve_coloring as coloring
import solve_complex as complex_solver
import solve_engine as engine
import solve_setcover as setcover
import solve_tsp as tsp


class SolverDistillTests(unittest.TestCase):
    def test_sat_dpll_matches_brute_force(self):
        for seed in range(5):
            clauses = sat.generate_clauses(10, 35, seed=seed)
            brute = sat.brute_force_sat(clauses, 10)
            for var_order in sat.VAR_ORDERS:
                result = sat.dpll_sat(clauses, 10, var_order, "true_first")
                self.assertEqual(brute is None, result is None)
                if result is not None:
                    self.assertTrue(sat.verify_assignment(clauses, result))

    def test_sat_pigeonhole_unsat(self):
        clauses, n = sat.generate_php_clauses(3)
        self.assertIsNone(sat.brute_force_sat(clauses, n))
        self.assertIsNone(sat.dpll_sat(clauses, n, "vs_degree", "true_first"))

    def test_knapsack_bnb_matches_brute_force(self):
        for seed in range(4):
            weights, values = knapsack.generate_knapsack(14, 40, seed=seed)
            optimum = knapsack.brute_force_knapsack(weights, values, 40)
            for order in knapsack.ITEM_ORDERS:
                for bound in knapsack.BOUNDS:
                    self.assertEqual(
                        knapsack.knapsack_bnb(weights, values, 40, order, bound),
                        optimum,
                    )

    def test_setcover_bnb_matches_brute_force(self):
        for seed in range(4):
            sets = setcover.generate_setcover(9, 12, seed=seed)
            optimum = setcover.brute_force_setcover(sets, 9)
            for elem in setcover.ELEM_ORDERS:
                for order in setcover.SET_ORDERS:
                    for bound in setcover.BOUNDS:
                        self.assertEqual(
                            setcover.setcover_bnb(sets, 9, elem, order, bound),
                            optimum,
                        )

    def test_coloring_matches_brute_force(self):
        for seed in range(4):
            adj = coloring.build_adj(9, coloring.generate_edges(9, 0.5, seed))
            self.assertEqual(coloring.min_coloring(adj), coloring.brute_force_min_coloring(adj))

    def test_tsp_bnb_matches_brute_force(self):
        for seed in range(3):
            d = tsp.generate_distances(7, seed=seed)
            optimum = tsp.brute_force_tsp(d)
            for order in ("input", "nearest", "farthest"):
                for bound in ("mst", "min_edge_half", "zero"):
                    length, tour = tsp.tsp_bnb(d, order, bound)
                    self.assertEqual(length, optimum)
                    self.assertTrue(tsp.verify_tour(d, tour))

    def test_complex_clique_matches_brute_force(self):
        for seed in range(4):
            edges = complex_solver.generate_graph(10, 0.5, seed)
            if isinstance(edges, tuple):
                edges = edges[0]
            adj = complex_solver.build_adj(10, edges)
            size, members, _nodes = complex_solver.exact_max_clique(adj)
            self.assertEqual(size, complex_solver.brute_force_max_clique(adj)[0])
            self.assertTrue(complex_solver.verify_clique(members, adj))

    def test_engine_clique_matches_brute_force(self):
        for seed in range(4):
            adj = engine.build_adj(10, engine.generate_edges(10, 0.5, seed))
            size, members, _nodes = engine.tomita_solve(adj)
            self.assertEqual(size, engine.brute_force_max_clique(adj)[0])
            self.assertTrue(engine.verify_clique(members, adj) if hasattr(engine, "verify_clique") else len(members) == size)


if __name__ == "__main__":
    unittest.main()
