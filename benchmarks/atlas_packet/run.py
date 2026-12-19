"""Labelled Repo Atlas packet benchmark: recall / precision / MRR / budget.

Run from the repository root:
    python -m benchmarks.atlas_packet.run [--root .] [--json]

Offline, deterministic, stdlib only. Token costs are the atlas chars/4
estimates, never provider actuals. A no-match query must report
savings_ratio=null; returning nothing is not a saving. Thresholds live in
dataset.json as recorded baseline floors and are never lowered to pass.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from capri_runtime.repo_atlas import build_atlas, context_packet

DATASET = Path(__file__).with_name("dataset.json")


def evaluate(root: Path) -> dict:
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    atlas = build_atlas(root)
    budget = int(dataset["default_budget"])
    per_query, recalls, precisions, rrs = [], [], [], []
    budget_ok = 0
    for case in dataset["queries"]:
        packet = context_packet(atlas, case["query"], budget=budget)
        paths = [f["path"] for f in packet["files"]]
        expected = list(case["expected"])
        compliant = packet["packet_tokens_est"] <= budget
        budget_ok += int(compliant)
        if expected:
            hits = [p for p in paths if p in expected]
            recall = len(set(hits)) / len(expected)
            precision = len(hits) / len(paths) if paths else 0.0
            rr = 0.0
            for rank, path in enumerate(paths, 1):
                if path in expected:
                    rr = 1.0 / rank
                    break
            recalls.append(recall); precisions.append(precision); rrs.append(rr)
        else:
            recall = precision = rr = None
            if packet["savings_ratio"] is not None or packet["status"] != "no_match":
                raise AssertionError(f"{case['id']}: no-match must report savings_ratio=null")
        per_query.append({"id": case["id"], "recall": recall, "precision": precision,
                          "rr": rr, "packet_tokens_est": packet["packet_tokens_est"],
                          "budget_compliant": compliant, "status": packet["status"],
                          "savings_ratio": packet["savings_ratio"], "files": paths})
    n = len(dataset["queries"])
    metrics = {
        "queries": n,
        "labelled_queries": len(recalls),
        "recall": round(sum(recalls) / len(recalls), 4) if recalls else 0.0,
        "precision": round(sum(precisions) / len(precisions), 4) if precisions else 0.0,
        "mrr": round(sum(rrs) / len(rrs), 4) if rrs else 0.0,
        "budget_compliance": round(budget_ok / n, 4) if n else 0.0,
        "missing_route_files": atlas["missing_route_files"],
    }
    thresholds = dataset["thresholds"]
    failures = [f"{k} {metrics[k]} < threshold {thresholds[k]}"
                for k in thresholds if metrics[k] < thresholds[k]]
    if atlas["missing_route_files"]:
        failures.append(f"missing route files: {atlas['missing_route_files']}")
    return {"metrics": metrics, "thresholds": thresholds,
            "baseline": dataset.get("baseline"), "failures": failures,
            "per_query": per_query}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="atlas_packet_benchmark")
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    result = evaluate(Path(args.root))
    if args.json:
        print(json.dumps(result, indent=1, sort_keys=True))
    else:
        m = result["metrics"]
        print(f"atlas_packet: queries={m['queries']} recall={m['recall']} "
              f"precision={m['precision']} mrr={m['mrr']} "
              f"budget_compliance={m['budget_compliance']}")
        for failure in result["failures"]:
            print(f"FAIL: {failure}", file=sys.stderr)
    return 1 if result["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
