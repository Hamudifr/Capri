"""Distill slice tests: arena solvers verified against brute force."""

from __future__ import annotations

import unittest

import solve_knapsack as knapsack
import solve_sat as sat
import solve_setcover as setcover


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


if __name__ == "__main__":
    unittest.main()
