"""Meta-invention distill tests verified against brute force."""

from __future__ import annotations

import unittest

import meta_invention as mi


class MetaInventionDistillTests(unittest.TestCase):
    def test_bnb_matches_brute_force(self):
        for seed in range(4):
            adj = mi.gen_graph(12, 0.5, seed)
            optimum = mi.brute_clique(adj)
            for bound in mi.seed_bounds():
                size = mi.bnb_clique(adj, bound.fn())
                self.assertEqual(size, optimum)

    def test_solve_meta_reports_optimal(self):
        result = mi.solve_meta(n=14, p=0.5, seed=3, generations=1)
        self.assertTrue(result["certificate"]["optimal"])
        self.assertEqual(
            result["engine"]["clique_size"],
            mi.brute_clique(mi.gen_graph(14, 0.5, 3)),
        )


if __name__ == "__main__":
    unittest.main()
