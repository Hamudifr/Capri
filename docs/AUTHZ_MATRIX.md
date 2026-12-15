# Role-by-Operation Authorization Matrix

`capri_runtime/authz_matrix.py` — implements **Notion skill S03** ("Role-by-
operation authorization test matrix", Security, source-backed).

The skill prescribes: model every role against every operation, test
allow/deny for each cell, and fail closed. This module turns that playbook
into a runnable, offline checker for the agent/swarm authorization layer.

## What it does

Given a set of roles and operations plus an `AuthzPolicy` that decides whether
a `(role, operation)` pair is permitted, `AuthzMatrixChecker`:

1. builds the **full role×operation grid**, evaluating every cell;
2. verifies it against an optional **expected** grid, reporting every cell
   where the policy's verdict disagrees with the expectation;
3. returns an `AuthzAuditReport` with per-cell verdicts, the mismatches, and an
   overall `passed` flag.

## Fail-closed by construction

- The default `AuthzPolicy` denies everything unless a rule explicitly allows
  it.
- `RuleBasedAuthzPolicy` grants only the operations listed per role; anything
  else — including unknown roles — is denied.
- A policy that **raises** or returns a **non-boolean** is treated as a
  mismatch, never as an implicit allow.
- An expected cell missing from the grid is a mismatch.

It **verifies** a policy; it does not grant authority. Authority stays with the
host, consistent with the rest of the runtime.

## Usage

```python
from capri_runtime import AuthzMatrixChecker, RuleBasedAuthzPolicy, summarize

policy = RuleBasedAuthzPolicy({
    "admin": frozenset({"propose", "vote", "ratify", "register"}),
    "agent": frozenset({"propose", "vote"}),
    "guest": frozenset(),
})
report = AuthzMatrixChecker(policy).check(
    ("admin", "agent", "guest"),
    ("propose", "vote", "ratify", "register"),
)
print(summarize(report))   # {'total_cells': 12, 'allowed': 6, ..., 'passed': True}
```

Pass `expected={(role, op): bool}` to `check` to assert an authorization
contract and catch a role that claims an operation it should not hold.

## Testing

`tests/test_authz_matrix.py` — 23 offline tests covering cell validation,
fail-closed default and rule-based policies, full-grid construction, expected-
grid matching, mismatch detection (over-grant, missing cell, policy error,
non-boolean policy), and summarization.

Run: `python -m unittest tests.test_authz_matrix`
