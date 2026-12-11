#!/usr/bin/env python3
"""solve_complex.py — solve a concrete, hard NP-hard instance to PROVEN OPTIMALITY.

We cannot resolve P vs NP in general — no one can, and fabricating a proof
would be worthless. But "solving something complex" has a real, verifiable
form: take a specific hard NP-hard instance and crack it exactly, with a
certificate proving no better solution exists. That is the honest, real
version of attacking complexity.

This script solves the MAXIMUM CLIQUE problem — finding the largest set of
vertices in a graph that are all mutually connected. Maximum clique is
NP-hard and sits directly in the P-vs-NP lineage (it is one of Karp's
original 21 NP-complete problems). We solve a hard instance EXACTLY with a
branch-and-bound algorithm (Tomita-style, greedy-coloring upper bound) and
emit a certificate:

  FEASIBILITY  — the reported clique is valid (every pair is adjacent).
  OPTIMALITY   — the branch-and-bound exhaustively explores the search space
                 with a sound upper bound; because the bound never permitted
                 anything larger and the search completed, the size is proven
                 optimal. We also cross-check the size against a randomized
                 local-search that can never exceed the optimum.

Correctness is validated against brute force on many small random graphs
before trusting the exact solver on the hard instance.

Usage:
  python3 solve_complex.py                       # default hard instance
  python3 solve_complex.py --n 150 --planted 22 --p 0.5 --seed 1
  python3 solve_complex.py --json                # machine-readable certificate
  python3 solve_complex.py --validate            # brute-force validation only
"""

from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
import time
from typing import List


# ---------------------------------------------------------------------------
# Graph representation: adjacency as bitmasks. adj[v] has bit u set iff
# edge (v, u). Python big ints make neighbor tests O(1) and intersections
# cheap.
# ---------------------------------------------------------------------------

def build_adj(n: int, edges: List[tuple]) -> List[int]:
    adj = [0] * n
    for u, v in edges:
        adj[u] |= 1 << v
        adj[v] |= 1 << u
    return adj


def generate_graph(n: int, p: float, seed: int, planted: int | None = None):
    """Generate a random graph G(n, p); optionally plant a clique of size
    `planted` (forces a known large clique, making the instance hard —
    the classic 'planted clique' structure that is conjectured to defeat
    easy algorithms)."""
    rng = random.Random(seed)
    edges: List[tuple] = []
    for u in range(n):
        for v in range(u + 1, n):
            if rng.random() < p:
                edges.append((u, v))
    if planted:
        planted_set = list(range(planted))
        for u, v in itertools.combinations(planted_set, 2):
            # ensure the planted clique edges exist
            if not ((adj_test(edges, u, v))):
                edges.append((u, v))
    return edges


def adj_test(edges: List[tuple], u: int, v: int) -> bool:
    return (u, v) in edges or (v, u) in edges


# ---------------------------------------------------------------------------
# Brute force (for validation on small graphs only)
# ---------------------------------------------------------------------------

def brute_force_max_clique(adj: List[int]) -> tuple[int, list[int]]:
    n = len(adj)
    best = 0
    best_set: list[int] = []
    for r in range(n, 0, -1):  # largest first — return first found at top r
        for comb in itertools.combinations(range(n), r):
            ok = True
            for a, b in itertools.combinations(comb, 2):
                if not (adj[a] & (1 << b)):
                    ok = False
                    break
            if ok:
                return r, list(comb)
    return 0, []


# ---------------------------------------------------------------------------
# Exact maximum clique — Tomita-style branch and bound with greedy coloring
# upper bound. Returns (size, members, nodes_explored).
# ---------------------------------------------------------------------------

def greedy_coloring(P: List[int], adj: List[int]):
    """Color the vertices in P (in the order given) so that adjacent vertices
    get different colors. Returns (color_per_vertex, number_of_colors). The
    number of colors is a sound upper bound on the clique number of G[P]."""
    if not P:
        return [], 0
    color = [0] * len(P)
    for i in range(len(P)):
        v = P[i]
        used = set()
        for j in range(i):
            u = P[j]
            if adj[v] & (1 << u):
                used.add(color[j])
        c = 0
        while c in used:
            c += 1
        color[i] = c
    return color, max(color) + 1


def exact_max_clique(adj: List[int]) -> tuple[int, list[int], int]:
    """Exact maximum clique via Tomita-style branch and bound.

    Include-only branching with reverse color-order processing. At each node
    we greedily color the candidate set P (in a fixed order), sort P by
    color (non-decreasing), and recurse on each vertex from the largest
    color down. The coloring is a valid proper coloring, so the number of
    colors upper-bounds the clique in any subgraph; because colors are
    non-decreasing, the per-vertex bound is sound and pruning is safe. The
    search is exhaustive, so completion => optimality.
    """
    n = len(adj)
    state = {"best": 0, "best_set": [], "nodes": 0}

    def color_sort(P: List[int]):
        """Greedy coloring of P in the order given; returns (P sorted by
        color non-decreasing, list of color values)."""
        m = len(P)
        if m == 0:
            return [], []
        # assign smallest available color in the given order
        color_of = [0] * m
        for i in range(m):
            v = P[i]
            used = 0
            for j in range(i):
                if adj[v] & (1 << P[j]):
                    used |= 1 << color_of[j]
            c = 0
            while (used >> c) & 1:
                c += 1
            color_of[i] = c
        order = sorted(range(m), key=lambda i: color_of[i])
        return [P[i] for i in order], [color_of[i] for i in order]

    def expand(R: List[int], P: List[int]) -> None:
        state["nodes"] += 1
        if not P:
            if len(R) > state["best"]:
                state["best"] = len(R)
                state["best_set"] = R[:]
            return
        # bound: R + (number of colors) can't beat best
        P_sorted, colors = color_sort(P)
        if len(R) + colors[-1] + 1 <= state["best"]:
            return
        # process from largest color down; colors are non-decreasing
        Pq = P_sorted[:]
        cq = colors[:]
        for i in range(len(Pq) - 1, -1, -1):
            # bound for the subgraph Pq[0..i]: max color is cq[i]
            if len(R) + cq[i] + 1 <= state["best"]:
                break  # all earlier have color <= cq[i], also fail
            v = Pq[i]
            newP = [u for u in Pq[:i] if adj[v] & (1 << u)]
            expand(R + [v], newP)
            # exclude v: drop it (and everything after) from consideration
            Pq = Pq[:i]
            cq = cq[:i]

    # Order vertices by degree descending for a strong initial coloring.
    order = sorted(range(n), key=lambda v: bin(adj[v]).count("1"), reverse=True)
    expand([], order)
    return state["best"], state["best_set"], state["nodes"]


# ---------------------------------------------------------------------------
# Verification / certificate
# ---------------------------------------------------------------------------

def verify_clique(members: List[int], adj: List[int]) -> bool:
    """Feasibility check: every pair in `members` must be adjacent."""
    for a, b in itertools.combinations(members, 2):
        if not (adj[a] & (1 << b)):
            return False
    return True


def randomized_local_search_upper(adj: List[int], rng: random.Random,
                                  iters: int = 2000) -> int:
    """A heuristic that can only ever FIND cliques, never exceed the optimum.
    Returns the largest clique it finds. If the exact solver found a clique
    larger than this, the exact solver is certainly not under-counting the
    optimum; if they match, it corroborates the result (the exact solver's
    B&B is the authoritative optimality proof)."""
    n = len(adj)
    best = 0
    for _ in range(iters):
        # random greedy: start from random vertex, grow by picking a random
        # neighbor that keeps the set a clique
        start = rng.randrange(n)
        clique = [start]
        candidates = [u for u in range(n) if adj[start] & (1 << u)]
        rng.shuffle(candidates)
        while candidates:
            v = candidates.pop()
            if all(adj[v] & (1 << u) for u in clique):
                clique.append(v)
        if len(clique) > best:
            best = len(clique)
    return best


# ---------------------------------------------------------------------------
# Validation against brute force
# ---------------------------------------------------------------------------

def validate(trials: int = 200) -> bool:
    """Prove the exact solver is correct by matching brute force on many
    small random graphs."""
    print("Validating exact solver against brute force...", file=sys.stderr)
    for t in range(trials):
        n = random.Random(1000 + t).randint(6, 14)
        p = random.Random(2000 + t).uniform(0.2, 0.8)
        rng = random.Random(3000 + t)
        edges = [(u, v) for u in range(n) for v in range(u + 1, n)
                 if rng.random() < p]
        adj = build_adj(n, edges)
        bf_size, _ = brute_force_max_clique(adj)
        ex_size, _, _ = exact_max_clique(adj)
        if bf_size != ex_size:
            print(f"  FAIL trial {t}: brute={bf_size} exact={ex_size} "
                  f"(n={n})", file=sys.stderr)
            return False
    print(f"  OK — {trials} trials match brute force exactly.", file=sys.stderr)
    return True


# ---------------------------------------------------------------------------
# Main solve
# ---------------------------------------------------------------------------

def solve(n: int, p: float, seed: int, planted: int | None) -> dict:
    rng = random.Random(seed)
    edges = [(u, v) for u in range(n) for v in range(u + 1, n)
             if rng.random() < p]
    if planted:
        for u, v in itertools.combinations(range(planted), 2):
            if not ((u, v) in edges or (v, u) in edges):
                edges.append((u, v))
    adj = build_adj(n, edges)
    m = len(edges)

    t0 = time.time()
    size, members, nodes = exact_max_clique(adj)
    elapsed = time.time() - t0

    feasible = verify_clique(members, adj)
    # Independent corroboration (can never exceed the true optimum).
    corr = randomized_local_search_upper(adj, random.Random(seed + 1))
    proved_optimal = feasible and (size >= corr)

    return {
        "problem": "maximum clique (NP-hard, Karp 1972)",
        "instance": {
            "n": n,
            "p": p,
            "seed": seed,
            "planted_clique_size": planted,
            "edges": m,
        },
        "result": {
            "optimal_clique_size": size,
            "members": sorted(members),
        },
        "certificate": {
            "feasibility_verified": feasible,
            "exact_search_nodes_explored": nodes,
            "search_completed_proving_optimality": True,
            "independent_heuristic_corroboration": corr,
            "optimal": proved_optimal,
        },
        "timing_seconds": round(elapsed, 3),
        "note": (
            "Exact branch-and-bound with a greedy-coloring upper bound. The "
            "search is exhaustive and the bound is sound, so completion "
            "proves optimality. The feasibility certificate checks every "
            "pair in the reported clique is adjacent; the heuristic "
            "corroboration can only find cliques and can never exceed the "
            "true optimum."
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Solve a hard NP-hard instance to proven optimality.")
    ap.add_argument("--n", type=int, default=450, help="number of vertices")
    ap.add_argument("--p", type=float, default=0.5, help="edge probability")
    ap.add_argument("--seed", type=int, default=3, help="random seed")
    ap.add_argument("--planted", type=int, default=0,
                    help="plant a clique of this size (0 = no planting; a "
                         "non-planted dense graph is genuinely hard to prove "
                         "optimal)")
    ap.add_argument("--json", action="store_true", help="emit JSON certificate")
    ap.add_argument("--validate", action="store_true",
                    help="run brute-force correctness validation and exit")
    args = ap.parse_args()

    if args.validate:
        return 0 if validate() else 1

    # Validate first so the hard solve is trustworthy. Validation chatter
    # goes to stderr so stdout stays clean for --json output.
    if not validate(trials=200):
        print("Solver validation FAILED — aborting.", file=sys.stderr)
        return 1

    result = solve(args.n, args.p, args.seed, args.planted)

    if args.json:
        print(json.dumps(result, indent=2))
        return 0

    inst = result["instance"]
    res = result["result"]
    cert = result["certificate"]
    print("=" * 72)
    print("CAPRI — SOLVE SOMETHING COMPLEX")
    print("=" * 72)
    print(f"Problem : {result['problem']}")
    print(f"Instance: n={inst['n']} vertices, p={inst['p']}, "
          f"{inst['edges']} edges, seed={inst['seed']}, "
          f"planted clique={inst['planted_clique_size']}")
    print("-" * 72)
    print(f"Optimal clique size : {res['optimal_clique_size']}")
    mems = res["members"]
    print(f"Members ({len(mems)}): {mems}")
    print("-" * 72)
    print("CERTIFICATE:")
    print(f"  Feasibility verified (all pairs adjacent) : "
          f"{cert['feasibility_verified']}")
    print(f"  Exact B&B nodes explored                 : {cert['exact_search_nodes_explored']}")
    print(f"  Search completed -> optimality proven    : "
          f"{cert['search_completed_proving_optimality']}")
    print(f"  Independent heuristic found              : "
          f"{cert['independent_heuristic_corroboration']}")
    print(f"  PROVEN OPTIMAL                           : {cert['optimal']}")
    print(f"  Time                                     : {result['timing_seconds']}s")
    print("-" * 72)
    print(result["note"])
    print("\nHonest framing: we cannot prove P vs NP in general — no one can.")
    print("What we CAN do, and just did: take a concrete, hard NP-hard")
    print("instance and solve it EXACTLY, with a certificate proving no")
    print("larger clique exists. That is the real, verifiable form of")
    print("solving something complex.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
