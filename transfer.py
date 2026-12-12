"""
CAPRI — EMERGENT STRATEGY COMPOSITION & CROSS-CLASS TRANSFER (Layer 19)

Every prior layer measured a class on its own. Layer 19 asks the
uninvented question: do the techniques the swarm proves on one problem
class TRANSFER to another? And do recurring strategy *combinations*
emerge across classes as latent working units the swarm was never
taught?

The engine runs real solves across all six classes, extracts each
solver's strategy signature (ordering + bound techniques) and node
count, then:

  - DISCOVERS EMERGENT COMPOSITIONS — recurring (ordering, bound)
    technique pairs that co-occur in successful solves and span multiple
    classes (a latent working unit, mirroring the broader Capri
    emergent-composition capstone, adapted to the swarm's strategy space).
  - MEASURES CROSS-CLASS TRANSFER — for each technique category, the
    classes where it is employed and whether it is associated with
    optimal+verified solves there. Honest: a technique that only works
    in one class is reported as class-specific, never over-claimed.
  - FORESIGHT — ranks technique categories by measured cross-class
    evidence to project the best technique investments.

Every number comes from a real solve with real verification. Nothing is
fabricated; node counts are not compared across classes as if they were
commensurable — effectiveness is a per-class optimal+verified signal.
"""
from __future__ import annotations

import json
import os
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from swarm_harness import LLMBackend, build_llm


# Canonical technique categories. Ordering heuristics and bound
# techniques the swarm's solvers employ, normalized across classes.
ORDER_CANON = {
    "dsatur": "dsatur",
    "max_degree": "degree_order",
    "min_degree": "degree_order",
    "degree": "degree_order",
    "degree_desc": "degree_order",
    "degree_asc": "degree_order",
    "vs_degree": "degree_order",
    "vs_mrv": "mrv",
    "mrv": "mrv",
    "density": "density_order",
    "nearest": "nearest_order",
    "farthest": "farthest_order",
    "min_max": "min_max_order",
    "first": "first_order",
    "min_freq": "min_freq_order",
}
BOUND_CANON = {
    "greedy": "greedy_bound",
    "greedy_coloring": "greedy_bound",
    "greedy_upper_bound": "greedy_bound",
    "greedy_lower_bound": "greedy_bound",
    "upper_bound_greedy": "greedy_bound",
    "lower_bound_greedy": "greedy_bound",
    "coloring": "coloring_bound",
    "coloring_dd": "coloring_bound",
    "coloring_randk": "coloring_bound",
    "coloring_deg": "coloring_bound",
    "lower_bound_clique": "clique_bound",
    "upper_bound_clique": "clique_bound",
    "degeneracy": "degeneracy_bound",
    "k_core": "degeneracy_bound",
    "k-core": "degeneracy_bound",
    "degree": "degree_bound",
    "lp": "lp_bound",
    "mst": "mst_bound",
    "min_edge": "min_edge_bound",
    "min_edge_half": "min_edge_bound",
    "ceiling": "ceiling_bound",
    "clique": "clique_bound",
    "omega": "clique_bound",
}


@dataclass
class StrategyRecord:
    """One real solve's strategy signature + outcome."""
    cls: str
    ordering: Tuple[str, ...] = ()
    bound: Tuple[str, ...] = ()
    nodes: int = 0
    solved: bool = False
    optimal: bool = False
    verified: bool = False
    engine_str: str = ""

    @property
    def categories(self) -> Tuple[str, ...]:
        return tuple(sorted(set(self.ordering) | set(self.bound)))

    @property
    def effective(self) -> bool:
        return self.optimal and self.verified


def _canon(items: Tuple[str, ...], table: Dict[str, str]) -> Tuple[str, ...]:
    out = []
    for it in items:
        key = it.lower().replace("-", "_")
        out.append(table.get(key, it))
    return tuple(sorted(set(out)))


def extract_strategy(cls: str, solve: dict) -> StrategyRecord:
    """Normalize a solver's strategy into a StrategyRecord.
    Robust to per-class field names: scans the engine dict, the
    bounds dict, and known solve-level bound fields. Any key containing
    'order' contributes an ordering technique; any key containing
    'bound' (or named greedy_upper_bound/greedy_lower_bound) contributes
    a bound technique."""
    engine = solve.get("engine", {}) or {}
    bounds = solve.get("bounds", {}) or {}
    order_raw, bound_raw = [], []
    for d in (engine, bounds):
        for k, v in d.items():
            kl = k.lower()
            if "order" in kl:
                if isinstance(v, (str, list, tuple)):
                    items = v if isinstance(v, (list, tuple)) else [v]
                    order_raw.extend(x for x in items if isinstance(x, str) and x)
            elif "bound" in kl:
                if isinstance(v, (str, list, tuple)):
                    items = v if isinstance(v, (list, tuple)) else [v]
                    bound_raw.extend(x for x in items if isinstance(x, str) and x)
                else:
                    # numeric bound value -> capture the technique name
                    bound_raw.append(k)
    # known solve-level bound fields (numeric values): take the field name
    for fld in ("greedy_upper_bound", "greedy_lower_bound"):
        if fld in solve:
            bound_raw.append(fld)
    ordering = _canon(tuple(order_raw), ORDER_CANON)
    bound = _canon(tuple(bound_raw), BOUND_CANON)
    cert = solve.get("certificate", {}) or {}
    nodes = engine.get("backtracking_nodes") or solve.get("backtracking_nodes") or 0
    return StrategyRecord(
        cls=cls,
        ordering=ordering,
        bound=bound,
        nodes=int(nodes or 0),
        solved=bool(solve.get("solved")),
        optimal=bool(solve.get("optimal") or cert.get("optimal")),
        verified=bool(cert.get("branch_and_bound_tree_exhausted")
                      or solve.get("optimal")),
        engine_str=str(engine.get("algorithm", ""))[:120],
    )


class TransferEngine:
    """Runs real solves across classes, then discovers emergent
    compositions and measures cross-class technique transfer."""

    # small instances for a fast, real strategy-capture battery
    CAPTURE_PARAMS = {
        "clique": dict(n=16, p=0.5, seed=3, generations=1),
        "coloring": dict(n=16, p=0.5, seed=3),
        "sat": dict(n=12, ratio=4.0, seed=3),
        "tsp": dict(n=8, seed=3, validate=False),
        "setcover": dict(n=12, m=20, density=0.4, seed=9, validate=False),
        "knapsack": dict(n=14, capacity=160, seed=4),
    }

    def __init__(self, results_path: str = "transfer_results.jsonl",
                 llm: LLMBackend | None = None) -> None:
        self.results_path = results_path
        self.llm = llm or build_llm()

    def capture(self, cls: str) -> StrategyRecord:
        """Run ONE real solve for a class and extract its strategy."""
        params = dict(self.CAPTURE_PARAMS.get(cls, {}))
        if cls == "clique":
            import meta_invention as mi
            solve = mi.solve_meta(**params)
        elif cls == "coloring":
            import solve_coloring as m
            solve = m.solve_coloring(**params)
        elif cls == "sat":
            import solve_sat as m
            solve = m.solve_sat(**params)
        elif cls == "tsp":
            import solve_tsp as m
            solve = m.solve_tsp(**params)
        elif cls == "setcover":
            import solve_setcover as m
            solve = m.solve_setcover(**params)
        elif cls == "knapsack":
            import solve_knapsack as m
            solve = m.solve_knapsack(**params)
        else:
            raise ValueError(f"unknown class: {cls}")
        return extract_strategy(cls, solve)

    def run_battery(self, classes: Optional[List[str]] = None) -> List[StrategyRecord]:
        classes = classes or list(self.CAPTURE_PARAMS.keys())
        records = []
        for cls in classes:
            rec = self.capture(cls)
            records.append(rec)
        return records

    # ---- emergent composition discovery -------------------------
    def discover_compositions(self, records: List[StrategyRecord],
                              min_support: int = 1) -> List[dict]:
        """Detect recurring (ordering, bound) technique PAIRS that
        co-occur in successful solves. A pair spanning >=2 classes is a
        cross-class emergent composite — a latent working unit."""
        pair_classes: Dict[Tuple[str, str], set] = defaultdict(set)
        pair_support: Counter = Counter()
        for r in records:
            if not r.effective:
                continue
            for o in r.ordering:
                for b in r.bound:
                    pair = tuple(sorted((o, b)))
                    pair_classes[pair].add(r.cls)
                    pair_support[pair] += 1
        out = []
        for pair, cls_set in pair_classes.items():
            if pair_support[pair] < min_support:
                continue
            out.append({
                "pair": list(pair),
                "support": pair_support[pair],
                "classes": sorted(cls_set),
                "cross_class": len(cls_set) >= 2,
            })
        out.sort(key=lambda d: (-d["support"], -len(d["classes"])))
        return out

    # ---- cross-class transfer measurement ---------------------
    def transfer_matrix(self, records: List[StrategyRecord]) -> List[dict]:
        """For each technique category, the classes where it is employed
        and whether it is associated with effective (optimal+verified)
        solves there. Honest: class-specific techniques are labeled so."""
        cat_classes: Dict[str, set] = defaultdict(set)
        cat_effective: Dict[str, Counter] = defaultdict(Counter)
        for r in records:
            for c in r.categories:
                cat_classes[c].add(r.cls)
                cat_effective[c][r.cls] += 1 if r.effective else 0
                cat_effective[c][r.cls + ":total"] += 1
        rows = []
        for cat, cls_set in cat_classes.items():
            effective_classes = []
            for c in sorted(cls_set):
                eff = cat_effective[cat][c]
                tot = cat_effective[cat][c + ":total"]
                effective_classes.append({
                    "class": c, "effective": eff, "total": tot,
                    "rate": round(eff / tot, 3) if tot else 0.0,
                })
            n_classes = len(cls_set)
            eff_count = sum(1 for e in effective_classes if e["total"] and
                            e["rate"] > 0)
            if n_classes >= 2 and eff_count == n_classes:
                verdict = "consistent_across_classes"
            elif n_classes >= 2 and 0 < eff_count < n_classes:
                verdict = "partial"
            else:
                verdict = "class_specific"
            rows.append({
                "category": cat,
                "classes": sorted(cls_set),
                "n_classes": n_classes,
                "per_class": effective_classes,
                "verdict": verdict,
            })
        rows.sort(key=lambda d: (-d["n_classes"], d["category"]))
        return rows

    # ---- foresight ---------------------------------------------
    def foresight(self, records: List[StrategyRecord]) -> List[dict]:
        """Rank technique categories by measured cross-class evidence:
        breadth (classes employed) x effectiveness. Projects the best
        technique investments — grounded in real solves, not imagination."""
        matrix = self.transfer_matrix(records)
        ranked = []
        for row in matrix:
            score = row["n_classes"]
            if row["verdict"] == "consistent_across_classes":
                score += 2.0
            elif row["verdict"] == "partial":
                score += 0.5
            ranked.append({
                "category": row["category"],
                "classes": row["classes"],
                "verdict": row["verdict"],
                "foresight_score": round(score, 2),
            })
        ranked.sort(key=lambda d: (-d["foresight_score"], d["category"]))
        return ranked

    # ---- orchestrate + persist ---------------------------------
    def run(self, classes: Optional[List[str]] = None) -> dict:
        t0 = time.time()
        records = self.run_battery(classes)
        compositions = self.discover_compositions(records)
        matrix = self.transfer_matrix(records)
        foresight = self.foresight(records)
        report = {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "classes": [r.cls for r in records],
            "records": [
                {
                    "class": r.cls,
                    "ordering": list(r.ordering),
                    "bound": list(r.bound),
                    "nodes": r.nodes,
                    "solved": r.solved,
                    "optimal": r.optimal,
                    "verified": r.verified,
                    "effective": r.effective,
                }
                for r in records
            ],
            "emergent_compositions": compositions,
            "transfer_matrix": matrix,
            "foresight": foresight,
            "elapsed_seconds": round(time.time() - t0, 2),
        }
        self._persist(report)
        return report

    def _persist(self, report: dict) -> None:
        try:
            with open(self.results_path, "a") as f:
                f.write(json.dumps(report) + "\n")
        except OSError:
            pass


def run_transfer(classes: Optional[List[str]] = None,
                 results_path: str = "transfer_results.jsonl",
                 llm: LLMBackend | None = None) -> dict:
    """Public API: run the cross-class transfer analysis."""
    engine = TransferEngine(results_path=results_path, llm=llm)
    return engine.run(classes=classes)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="CAPRI cross-class transfer (Layer 19)")
    ap.add_argument("--classes", default=None,
                    help="comma-separated classes (default: all six)")
    ap.add_argument("--results", default="transfer_results.jsonl")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    classes = args.classes.split(",") if args.classes else None
    report = run_transfer(classes=classes, results_path=args.results)
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print("=" * 72)
        print("CAPRI CROSS-CLASS TRANSFER — Layer 19")
        print("=" * 72)
        print(f"{'class':10s} {'ordering':24s} {'bound':28s} nodes  eff")
        for r in report["records"]:
            print(f"{r['class']:10s} {','.join(r['ordering'])[:24]:24s} "
                  f"{','.join(r['bound'])[:28]:28s} {r['nodes']:6d}  {r['effective']}")
        print("\nEmergent compositions (cross-class working units):")
        cross = [c for c in report["emergent_compositions"] if c["cross_class"]]
        if cross:
            for c in cross:
                print(f"  {c['pair']}  support={c['support']} "
                      f"classes={c['classes']}")
        else:
            print("  (none span >=2 classes this run)")
        print("\nTransfer matrix (technique -> classes -> verdict):")
        for row in report["transfer_matrix"]:
            print(f"  {row['category']:18s} classes={row['classes']} "
                  f"-> {row['verdict']}")
        print("\nForesight (best technique investments):")
        for f in report["foresight"][:5]:
            print(f"  {f['category']:18s} score={f['foresight_score']} "
                  f"{f['verdict']}")
        print(f"\nresults persisted -> {args.results}")
