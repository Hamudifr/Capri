# Search Optimization — WARM, current principle
Compiled from knowledge-code during the 2026-12-20 repo revamp; general rule canonical, module specifics in git history.

Formulate before solving: variables, constraints, objective, bounds.
Solver choice follows problem structure, not habit.
Verify any solution independently of the solver that produced it.
Exact methods for small/structured cases; heuristics with stated gap otherwise.

## Compose, validate, certify
Compose small exact primitives before inventing a new solver; structure decides the method.
Validate against brute force on small instances before trusting scale.
A solution carries a certificate (optimal flag, bound/gap, independent check); dual engines cross-check where cheap.
Never relabel a non-optimal result as optimal.
