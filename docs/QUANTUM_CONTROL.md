# Hybrid Quantum-Adaptive Capri — control plane design
Quantum-inspired, classical, honest: no quantum hardware, no speedup, not smarter — more control.
Superposition = candidate amplitudes; interference = overlap/conflict penalty + dependency reward; entanglement = dependency closure co-selection; decoherence = staleness decay; measurement = budget/permission/conflict-constrained collapse with trace; adaptation = bounded feedback from real eval outcomes only.
Layers: registry (provenance/license gate) -> router (state-vector scoring) -> policy (budget, permissions, max skills) -> observability (trace/rejections) -> feedback (eval outcomes).
Not proven better than flat at equal relevance: one lead per overlap cluster, stubs discounted, stale decay, explainable rejection, token budget enforced before loading context.
Limits: lexical relevance, needs labelled benchmark + real outcomes; improvement unproven until measured vs baseline routing.

Benchmark gate: labelled routing queries vs flat-list baseline before improvement claims.

## v2 (2026-12-19)
Fixes v1 benchmark causes: stemming+synonym richer triggers, interference only vs selected (not all candidates), cluster cap by relevance margin, gentler depth/prior, quality|balanced|token Pareto modes. Held-out 30 paraphrases budget 1000: v2-balanced recall 0.900 = flat, precision 0.356 > 0.349, avg cost 777 < 829. Dev recall 0.944 vs flat 0.917. Confound: richer triggers also lift flat baseline; v1 dev recall was 0.700. Selection improvement modest, Pareto/control real; lexical limits remain.


## v6/v7 desaturation
HELD4 frozen: recall +.122 @600, +.067 @1000, +.045 @1500 vs old; MRR .872->.983. Flat with same relevance ties/beats quantum; interference/cap machinery unproven. Benchmark local evidence RESULTS_V7.md.
