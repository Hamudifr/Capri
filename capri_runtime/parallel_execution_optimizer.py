"""Parallel execution optimizer core (S351).

Deterministic, offline, stdlib-only model of ECC's parallel-execution-optimizer
skill: turn urgency into a dependency graph of parallel lanes before acting,
with a lane matrix, write surfaces isolated per file/worktree/branch/service,
and a final verification table.

The skill's buildable core is the **scheduling and state machinery**, not the
agent execution:

* **Lane** describes a unit of work with a write surface, dependencies, a kind
  (parallel / sequential / gated), a risk, and a verification;
* **can_parallel** decides whether two lanes may run together - only when their
  write surfaces do not collide;
* **compute_schedule** places lanes into parallel rounds (waves) respecting
  dependencies and write-surface isolation, with **topological validation**
  (no dangling deps, no cycles);
* **critical_path** computes the longest dependency chain (the minimum time a
  strictly-sequential executor would need);
* **lane_matrix** / **verification_table** render the plan;
* the **bounded-homogeneous planner state** (**planner_state**,
  **apply_outcome**, **reconcile**, **version_conflict**,
  **conditional_write_allowed**) models carry-forward verified/remaining work,
  ambiguous-outcome reconciliation, and the conflict protection required before
  a write.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

__all__ = [
    "Lane",
    "can_parallel",
    "validate_lanes",
    "topological_order",
    "compute_schedule",
    "critical_path",
    "lane_matrix",
    "verification_table",
    "schedule_summary",
    "planner_state",
    "apply_outcome",
    "reconcile",
    "version_conflict",
    "conditional_write_allowed",
]

PARALLEL = "parallel"
SEQUENTIAL = "sequential"
GATED = "gated"


@dataclass
class Lane:
    """A unit of work in a parallel plan."""

    name: str
    write_surface: str = ""
    depends_on: Tuple[str, ...] = ()
    kind: str = PARALLEL
    risk: str = "low"
    verification: str = ""

    @property
    def can_parallel(self) -> bool:
        """A lane is parallelizable when it is not gated or sequential."""
        return self.kind == PARALLEL


def can_parallel(a: Lane, b: Lane) -> bool:
    """Return True when two lanes may run in the same round.

    Only parallelizable lanes may share a round, and their write surfaces must
    not collide: an empty/none surface collides with nothing; otherwise two
    lanes collide when their surfaces are equal.
    """
    if a.kind != PARALLEL or b.kind != PARALLEL:
        return False
    a_surface = a.write_surface
    b_surface = b.write_surface
    if not a_surface or not b_surface:
        return True
    return a_surface != b_surface


def validate_lanes(lanes: List[Lane]) -> List[str]:
    """Return a list of problems (empty when the plan is valid)."""
    problems: List[str] = []
    names = [lane.name for lane in lanes]
    name_set = set(names)
    for lane in lanes:
        for dep in lane.depends_on:
            if dep not in name_set:
                problems.append(f"lane {lane.name} depends on unknown lane {dep}")
    for lane in lanes:
        if lane.kind not in (PARALLEL, SEQUENTIAL, GATED):
            problems.append(f"lane {lane.name} has invalid kind {lane.kind!r}")
    return problems


def topological_order(lanes: List[Lane]) -> List[str]:
    """Return lane names in a topological order (Kahn's algorithm).

    Raises ValueError on a cycle.
    """
    lanes_by_name = {lane.name: lane for lane in lanes}
    in_degree = {lane.name: 0 for lane in lanes}
    dependents: Dict[str, List[str]] = {lane.name: [] for lane in lanes}
    for lane in lanes:
        for dep in lane.depends_on:
            in_degree[lane.name] += 1
            dependents[dep].append(lane.name)
    ready = [name for name, deg in in_degree.items() if deg == 0]
    order: List[str] = []
    while ready:
        name = ready.pop(0)
        order.append(name)
        for dependent in dependents[name]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                ready.append(dependent)
    if len(order) != len(lanes):
        raise ValueError("lane dependency graph contains a cycle")
    return order


def compute_schedule(lanes: List[Lane]) -> Dict[str, int]:
    """Assign each lane to the earliest round it can run.

    A lane enters a round only when every dependency finished in an earlier
    round and the round's write surfaces do not collide with it.
    """
    by_name = {lane.name: lane for lane in lanes}
    problems = validate_lanes(lanes)
    if problems:
        raise ValueError("; ".join(problems))
    rounds: Dict[str, List[str]] = {}
    assigned: Dict[str, int] = {}
    for name in topological_order(lanes):
        lane = by_name[name]
        dep_rounds = [assigned[dep] for dep in lane.depends_on]
        min_round = max(dep_rounds) + 1 if dep_rounds else 0
        # Find the earliest round >= min_round with no write-surface collision.
        round = min_round
        while True:
            blockers = [
                other for other in rounds.get(round, [])
                if not can_parallel(lane, by_name[other])
            ]
            if not blockers:
                break
            round += 1
        rounds.setdefault(round, []).append(name)
        assigned[name] = round
    return assigned


def critical_path(lanes: List[Lane]) -> List[str]:
    """Return the names on the longest dependency chain (the critical path)."""
    by_name = {lane.name: lane for lane in lanes}
    memo: Dict[str, int] = {}

    def chain_len(name: str) -> int:
        if name in memo:
            return memo[name]
        lane = by_name[name]
        memo[name] = 1 + max((chain_len(dep) for dep in lane.depends_on), default=0)
        return memo[name]

    longest = max(chain_len(lane.name) for lane in lanes)
    # Reconstruct a chain of the maximal length.
    end = max(lanes, key=lambda ln: chain_len(ln.name)).name
    chain: List[str] = []
    current: str = end
    while current:
        chain.append(current)
        lane = by_name[current]
        if not lane.depends_on:
            break
        dep = max(lane.depends_on, key=lambda d: chain_len(d))
        if chain_len(dep) != chain_len(current) - 1:
            break
        current = dep
    return list(reversed(chain))


def lane_matrix(lanes: List[Lane]) -> List[Dict[str, str]]:
    """Render the lane matrix as rows of {lane, parallel, write surface, risk, verification}."""
    rows: List[Dict[str, str]] = []
    for lane in lanes:
        rows.append({
            "lane": lane.name,
            "parallel": "yes" if lane.kind == PARALLEL else "no",
            "write_surface": lane.write_surface,
            "risk": lane.risk,
            "verification": lane.verification,
        })
    return rows


def verification_table(lanes: List[Lane], schedule: Dict[str, int]) -> List[Dict[str, object]]:
    """Render a verification table: round, lane, write surface, verification."""
    by_name = {lane.name: lane for lane in lanes}
    rows: List[Dict[str, object]] = []
    for round in sorted(set(schedule.values())):
        for name in sorted(n for n, r in schedule.items() if r == round):
            lane = by_name[name]
            rows.append({
                "round": round,
                "lane": name,
                "write_surface": lane.write_surface,
                "verification": lane.verification,
            })
    return rows


def schedule_summary(lanes: List[Lane]) -> Dict[str, object]:
    """Return rounds, round count, critical path, and the verification table."""
    schedule = compute_schedule(lanes)
    rounds = sorted(set(schedule.values()))
    return {
        "rounds": {name: schedule[name] for name in sorted(schedule)},
        "round_count": len(rounds),
        "critical_path": critical_path(lanes),
        "verification_table": verification_table(lanes, schedule),
    }


# --- bounded homogeneous planner state -------------------------------

SUCCESS = "success"
FAILED = "failed"
UNCERTAIN = "uncertain"


def planner_state(records: List[str], mapping_version: str) -> Dict[str, object]:
    """Create the carry-forward planner state for a bounded record group."""
    return {
        "group": list(records),
        "mapping_version": mapping_version,
        "verified": {},
        "remaining": list(records),
    }


def apply_outcome(state: Dict[str, object], record: str,
                  outcome: str) -> Dict[str, object]:
    """Advance the carry-forward state after one record's attempt.

    success -> recorded as verified and removed from remaining;
    failed / uncertain -> left unresolved: the record stays in ``remaining``
    and is never marked verified. A record leaves ``remaining`` only after its
    success has been verified.
    """
    if outcome == SUCCESS:
        state["verified"][record] = outcome
        state["remaining"] = [r for r in state["remaining"] if r != record]
    elif outcome in (FAILED, UNCERTAIN):
        # Unresolved work: stay in remaining, do not mark verified.
        state["remaining"] = list(state["remaining"])
    else:
        raise ValueError(f"unknown outcome {outcome!r}")
    return state


def reconcile(state: Dict[str, object], record: str,
              resolved_outcome: str) -> Dict[str, object]:
    """Reconcile an ambiguous outcome before retrying.

    Reconciling to success verifies the record and removes it from remaining;
    reconciling to a confirmed failure leaves the unresolved work in remaining
    (it is confirmed, not verified, and still needs authorization to retry).
    """
    if resolved_outcome == SUCCESS:
        state["verified"][record] = resolved_outcome
        state["remaining"] = [r for r in state["remaining"] if r != record]
    elif resolved_outcome == FAILED:
        state["remaining"] = list(state["remaining"])
    else:
        raise ValueError(f"cannot reconcile to {resolved_outcome!r}")
    return state


def version_conflict(expected_version: str, current_version: str) -> bool:
    """Return True when the record version changed since the check."""
    return expected_version != current_version


def conditional_write_allowed(expected_version: str, current_version: str,
                              has_protection: bool) -> bool:
    """Return True only when there is no conflict and conflict protection exists.

    Without a conditional write / transaction / lock that detects intervening
    changes, a write is not permitted even when versions match.
    """
    if not has_protection:
        return False
    return not version_conflict(expected_version, current_version)
