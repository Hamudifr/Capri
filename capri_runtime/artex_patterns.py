"""ARTEX patterns core (S804).

Deterministic, stdlib-only model of BaaRai/ARTEX — the self-hosted,
LLM-driven autonomous penetration-testing platform: a planner decomposes a
goal into intents, workers execute them with real tools, and every finding
is bound to the assets and HTTP traffic that prove it, all behind scope
rules, approval gates, budgets and a recording MITM proxy. The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (guard_bypassed, budget_unbounded, discovery_shallow,
  constraint_ignored, finding_unfingerprinted, scope_leak);
* the guard, budget, discovery, constraint, capability, finding, sandbox,
  goal and graph distillations below;
* ``ARTEXReview`` / ``review_artex_code(text)`` -> a deterministic review;
  ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/artex/``): guard/guard.go,
agent/budget.go, agent/noise_profile.go, agent/discovery_gate.go,
agent/constraints.go, agent/capability.go, agent/finding_workflow.go,
agent/finding_fingerprint.go, agent/goals.go, agent/hypothesis.go,
agent/coverage.go, sandbox/policy.go, sandbox/validate.go, README.md,
RSI.md, docs/ARCHITECTURE.md.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GUARD", "AREA_BUDGETS", "AREA_DISCOVERY", "AREA_CONSTRAINTS",
    "AREA_CAPABILITIES", "AREA_FINDINGS", "AREA_SANDBOX", "AREA_GOALS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "NOISE_PROFILES", "GOAL_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "guard_hook_decision", "target_only_decision",
    "budget_hierarchy_decision", "budget_wrapup_decision", "budget_exhausted_decision",
    "noise_profile_decision",
    "discovery_wordlist_decision", "discovery_artifact_decision",
    "constraint_priority_decision",
    "capability_strict_decision",
    "finding_id_decision", "finding_binding_decision", "finding_fingerprint_decision",
    "scope_deny_decision", "task_id_validate_decision", "env_name_forbidden_decision",
    "goal_decompose_decision", "hypothesis_lifecycle_decision", "coverage_toggle_decision",
    "two_graph_decision", "rsi_loop_decision",
    "ARTEXReview", "review_artex_code", "format_review",
]

AREA_GUARD = "guard"
AREA_BUDGETS = "budgets"
AREA_DISCOVERY = "discovery"
AREA_CONSTRAINTS = "constraints"
AREA_CAPABILITIES = "capabilities"
AREA_FINDINGS = "findings"
AREA_SANDBOX = "sandbox"
AREA_GOALS = "goals"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GUARD: "Guard: the safety boundary layer that gates every tool call via a PreToolUse hook, audits it, and enforces scope/deny rules",
    AREA_BUDGETS: "Budgets: hierarchical token/turn budgets (task -> intent -> planner) with a wrap-up reserve and an exhaustion endgame",
    AREA_DISCOVERY: "Discovery: the mandatory quality gate before a route space may be declared exhausted (wordlist run, nested paths, parameters, method matrix, static review)",
    AREA_CONSTRAINTS: "Constraints: the operator's allow/deny operation rules injected as the highest-priority block above exploration heuristics",
    AREA_CAPABILITIES: "Capabilities: shadow vs strict enforcement of the tool/agent capability surface",
    AREA_FINDINGS: "Findings: finding-ID conventions, traffic binding, and deterministic fingerprint-based duplicate detection",
    AREA_SANDBOX: "Sandbox: scope/deny network policy, task-ID validation and forbidden environment-name checks",
    AREA_GOALS: "Goals: goal decomposition into final deliverables, hypothesis lifecycle, coverage toggling, the two linked graphs and the RSI loop contract",
}

IDIOMS: Dict[str, str] = {
    AREA_GUARD: "Route every tool call through the PreToolUse guard so allow/block decisions and the audit trail are recorded.",
    AREA_BUDGETS: "Cap tokens and turns hierarchically and reserve a wrap-up reserve so a run settles cleanly when the budget runs out.",
    AREA_DISCOVERY: "Prove a route space is exhausted with a real wordlist run and the five mandatory discovery checks, never a shallow 404.",
    AREA_CONSTRAINTS: "Inject allow/deny operation constraints as the highest-priority block so a declared boundary wins over exploration.",
    AREA_CAPABILITIES: "Enforce the capability surface in shadow or strict mode, gated by the capability-strict setting.",
    AREA_FINDINGS: "Bind findings to traffic and fingerprint them deterministically so duplicates are caught before triage.",
    AREA_SANDBOX: "Deny metadata/private prefixes by default and validate task IDs and environment names before any execution.",
    AREA_GOALS: "Decompose goals into final deliverables and keep the asset and exploration graphs linked by anchors.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "guard_bypassed": {
        "description": "A tool call that does not pass through the PreToolUse guard, so it is neither allowed/blocked nor audited",
        "affirm": r"tool call not passed through the guard|call bypasses the pretooluse hook|unaudited tool call|call not gated",
        "guard": r"call passed through the guard|pretooluse hook applied|call gated and audited",
    },
    "budget_unbounded": {
        "description": "A budget dimension left uncapped where a cap is required, so a run can spend without a wrap-up endgame",
        "affirm": r"budget dimension with no cap|unbounded budget|budget left unlimited where a cap is required",
        "guard": r"budget dimension capped|hierarchical budget with a wrap-up reserve|budget bounded",
    },
    "discovery_shallow": {
        "description": "A shallow 404 or trivial wordlist run declared as exhausted discovery, so the route space is not actually proven",
        "affirm": r"shallow 404 declared exhausted|trivial wordlist run as discovery|discovery declared on a shallow run",
        "guard": r"real wordlist run with the mandatory checks|discovery artifact complete|route space proven exhausted",
    },
    "constraint_ignored": {
        "description": "An operation constraint not enforced as the highest-priority block, so exploration heuristics override a declared boundary",
        "affirm": r"constraint not enforced as highest priority|constraint overridden by exploration|allow/deny rule not injected",
        "guard": r"constraint enforced as highest priority|operation constraints injected above heuristics|constraint self-check",
    },
    "finding_unfingerprinted": {
        "description": "A finding registered without a deterministic fingerprint, so duplicate findings are not caught before triage",
        "affirm": r"finding registered without a fingerprint|no deterministic fingerprint on the finding|duplicate finding not detected",
        "guard": r"finding fingerprinted deterministically|sha-256 fingerprint computed|duplicate detected by fingerprint",
    },
    "scope_leak": {
        "description": "A scope target placed in a denied metadata/private prefix, so execution can reach link-local or cloud metadata",
        "affirm": r"scope target in a denied|metadata range in scope|private/link-local range allowed in scope",
        "guard": r"denied prefixes enforced|scope target outside denied ranges|metadata ranges blocked",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

NOISE_PROFILES = ("quiet", "balanced", "aggressive")
GOAL_KINDS = ("confidentiality", "integrity", "availability", "account_takeover", "rce")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_SANDBOX, ("sandbox", "scope", "denied", "deny list", "deny rules", "cidr", "task id", "environment", "metadata prefix")),
    (AREA_FINDINGS, ("finding", "findings", "fingerprint", "duplicate", "traffic binding", "finding id")),
    (AREA_CAPABILITIES, ("capability", "capabilities", "strict mode", "shadow mode")),
    (AREA_CONSTRAINTS, ("constraint", "constraints", "allow", "deny", "operation rules", "forbidden operations")),
    (AREA_DISCOVERY, ("discovery", "wordlist", "route space", "exhausted", "nested paths", "method matrix")),
    (AREA_BUDGETS, ("budget", "budgets", "tokens", "turns", "wrap-up", "exhausted budget")),
    (AREA_GUARD, ("guard", "pretooluse", "tool call", "audit", "approval", "intercept rule")),
    (AREA_GOALS, ("goal", "goals", "hypothesis", "coverage", "graph", "asset graph", "exploration graph", "rsi", "lesson")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into an ARTEX pattern area, most-specific first.

    Defaults to ``guard`` — the safety boundary everything passes through —
    when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_GUARD


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_GUARD])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def guard_hook_decision(gated: bool) -> Dict[str, object]:
    """Decide the ARTEX guard-hook decision.

    Mirrors ARTEX's guard: every tool call passes through the PreToolUse
    hook before executing, producing an allow/block decision and an audit
    entry.

    Args:
        gated: whether the tool call is gated by the PreToolUse hook.

    Returns:
        A dict: ``{"gated", "reason"}``.
    """
    if gated:
        return {"gated": True,
                "reason": "tool call gated by the PreToolUse hook with an allow/block decision and audit entry"}
    return {"gated": False,
            "reason": "tool call not gated; no allow/block decision or audit entry"}


def target_only_decision(target_only: bool) -> Dict[str, object]:
    """Decide the ARTEX target-only guard decision.

    Mirrors ARTEX's guard: the planner and main agent run in target-only
    mode — their calls pass the built-in deny rules and the target gate
    only, with no user intercept rules, judge, or audit ring.

    Args:
        target_only: whether the guard is in target-only mode.

    Returns:
        A dict: ``{"target_only", "reason"}``.
    """
    if target_only:
        return {"target_only": True,
                "reason": "planner/main agent target-only mode: built-in deny rules and target gate only"}
    return {"target_only": False,
            "reason": "full guard with user intercept rules, judge and audit ring"}


def budget_hierarchy_decision(hierarchical: bool) -> Dict[str, object]:
    """Decide the ARTEX budget-hierarchy decision.

    Mirrors ARTEX's budgets: tokens and turns are capped hierarchically
    (task -> intent -> planner), where a child's effective budget is the
    minimum of its own and the parent's remaining above the wrap-up reserve.

    Args:
        hierarchical: whether the budget is hierarchical.

    Returns:
        A dict: ``{"hierarchical", "reason"}``.
    """
    if hierarchical:
        return {"hierarchical": True,
                "reason": "hierarchical token/turn budget: task -> intent -> planner with child = min(own, parent remaining)"}
    return {"hierarchical": False,
            "reason": "flat budget; no task -> intent -> planner hierarchy"}


def budget_wrapup_decision(reserved: bool) -> Dict[str, object]:
    """Decide the ARTEX budget-wrap-up decision.

    Mirrors ARTEX's budgets: a wrap-up reserve (5% of the task budget, with
    a 20k-token and 2-turn floor) is held so a run settles through one
    forced wrap-up planner round when the budget runs low.

    Args:
        reserved: whether the wrap-up reserve is held.

    Returns:
        A dict: ``{"reserved", "reason"}``.
    """
    if reserved:
        return {"reserved": True,
                "reason": "wrap-up reserve held (5% of task budget, 20k-token and 2-turn floor) for a forced wrap-up round"}
    return {"reserved": False,
            "reason": "no wrap-up reserve; the run may not settle cleanly when the budget runs low"}


def budget_exhausted_decision(exhausted: bool) -> Dict[str, object]:
    """Decide the ARTEX budget-exhausted decision.

    Mirrors ARTEX's budgets: ``ErrTaskBudgetExhausted`` is raised when the
    task's lifetime spend exceeds its configured budget plus the wrap-up
    reserve, stopping dispatch.

    Args:
        exhausted: whether the task budget is exhausted.

    Returns:
        A dict: ``{"exhausted", "reason"}``.
    """
    if exhausted:
        return {"exhausted": True,
                "reason": "ErrTaskBudgetExhausted: lifetime spend exceeded the budget plus wrap-up reserve"}
    return {"exhausted": False,
            "reason": "task budget not exhausted; dispatch continues"}


def noise_profile_decision(profile: str) -> Dict[str, object]:
    """Decide the ARTEX noise-profile decision.

    Mirrors ARTEX's noise profile: a low-and-slow guidance block is
    rendered for the quiet, balanced or aggressive profile (RPS, per-host
    concurrency, scanner timing -T2/-T3/-T4, retries).

    Args:
        profile: the noise profile name.

    Returns:
        A dict: ``{"profile", "reason"}``.
    """
    choices = {
        "quiet": "quiet profile: low RPS, -T2 scanner timing, conservative pacing",
        "balanced": "balanced profile: mid RPS, -T3 scanner timing",
        "aggressive": "aggressive profile: higher RPS, -T4 scanner timing",
    }
    key = str(profile or "").strip().lower()
    if key in ("", "off"):
        return {"profile": key or "off",
                "reason": "noise profile off; no low-and-slow guidance block appended"}
    return {"profile": key,
            "reason": choices.get(key, "unrecognised noise profile; no guidance block rendered")}


def discovery_wordlist_decision(entries: int) -> Dict[str, object]:
    """Decide the ARTEX discovery-wordlist decision.

    Mirrors ARTEX's discovery gate: a real wordlist run requires at least
    ``MinDiscoveryWordlistEntries`` (50) entries so a trivial run cannot
    satisfy the wordlist criterion.

    Args:
        entries: the number of wordlist entries tested.

    Returns:
        A dict: ``{"sufficient", "reason"}``.
    """
    if entries >= 50:
        return {"sufficient": True,
                "reason": "wordlist run with >= 50 entries satisfies the real-wordlist discovery criterion"}
    return {"sufficient": False,
            "reason": "wordlist run below the 50-entry minimum; trivial run cannot satisfy discovery"}


def discovery_artifact_decision(complete: bool) -> Dict[str, object]:
    """Decide the ARTEX discovery-artifact decision.

    Mirrors ARTEX's discovery gate: a ``DiscoveryArtifact`` carries the five
    mandatory quality checks (wordlist run, nested paths, parameters,
    method matrix, static docs/JS review) before a route space may be
    declared exhausted.

    Args:
        complete: whether all five mandatory checks are present.

    Returns:
        A dict: ``{"complete", "reason"}``.
    """
    if complete:
        return {"complete": True,
                "reason": "DiscoveryArtifact complete: wordlist, nested paths, parameters, method matrix and static review"}
    return {"complete": False,
            "reason": "DiscoveryArtifact missing mandatory checks; route space not proven exhausted"}


def constraint_priority_decision(prioritized: bool) -> Dict[str, object]:
    """Decide the ARTEX constraint-priority decision.

    Mirrors ARTEX's constraints: the operation constraints (allow/deny) are
    injected as the highest-priority block, above every exploration or
    expansion heuristic, with a self-check before any intent or action.

    Args:
        prioritized: whether the constraints are injected as highest priority.

    Returns:
        A dict: ``{"prioritized", "reason"}``.
    """
    if prioritized:
        return {"prioritized": True,
                "reason": "operation constraints injected as the highest-priority block above exploration heuristics"}
    return {"prioritized": False,
            "reason": "constraints not highest-priority; exploration heuristics may override a declared boundary"}


def capability_strict_decision(strict: bool) -> Dict[str, object]:
    """Decide the ARTEX capability-strict decision.

    Mirrors ARTEX's capabilities: the capability surface is enforced in
    shadow mode (default) or strict mode, gated by ``ARTEX_CAPABILITY_STRICT``.

    Args:
        strict: whether strict capability enforcement is enabled.

    Returns:
        A dict: ``{"strict", "reason"}``.
    """
    if strict:
        return {"strict": True,
                "reason": "strict capability enforcement enabled via ARTEX_CAPABILITY_STRICT"}
    return {"strict": False,
            "reason": "shadow capability enforcement (default); violations reported but not blocked"}


def finding_id_decision(standalone: bool) -> Dict[str, object]:
    """Decide the ARTEX finding-ID decision.

    Mirrors ARTEX's finding workflow: ``finding_id`` is the standalone
    vulnerability record ID while ``finding_node_id`` is the exploration
    node ID; the two must not be confused when binding traffic.

    Args:
        standalone: whether the standalone finding_id is used for binding.

    Returns:
        A dict: ``{"standalone", "reason"}``.
    """
    if standalone:
        return {"standalone": True,
                "reason": "standalone finding_id used for traffic binding, distinct from the exploration node id"}
    return {"standalone": False,
            "reason": "exploration node id used where the standalone finding_id is required; binding may fail"}


def finding_binding_decision(bound: bool) -> Dict[str, object]:
    """Decide the ARTEX finding-binding decision.

    Mirrors ARTEX's finding workflow: finding-traffic binding can be
    enabled or disabled; when disabled, findings stay saved but cannot close
    a goal via prove_goal unless traffic is bound manually.

    Args:
        bound: whether finding traffic binding is enabled.

    Returns:
        A dict: ``{"bound", "reason"}``.
    """
    if bound:
        return {"bound": True,
                "reason": "finding traffic binding enabled; findings can close goals via prove_goal"}
    return {"bound": False,
            "reason": "finding traffic binding disabled; findings saved but cannot close a goal via prove_goal"}


def finding_fingerprint_decision(fingerprinted: bool) -> Dict[str, object]:
    """Decide the ARTEX finding-fingerprint decision.

    Mirrors ARTEX's finding fingerprint: a deterministic SHA-256 fingerprint
    is computed from three axes (normalized vuln class/CWE, canonical asset
    IDs or URL host, normalized endpoint path/parameter) for duplicate
    detection.

    Args:
        fingerprinted: whether the finding carries a deterministic fingerprint.

    Returns:
        A dict: ``{"fingerprinted", "reason"}``.
    """
    if fingerprinted:
        return {"fingerprinted": True,
                "reason": "deterministic SHA-256 fingerprint from vuln class, asset ids and endpoint path for duplicate detection"}
    return {"fingerprinted": False,
            "reason": "no deterministic fingerprint; duplicate findings not caught before triage"}


def scope_deny_decision(denied: bool) -> Dict[str, object]:
    """Decide the ARTEX scope-deny decision.

    Mirrors ARTEX's sandbox policy: metadata and private prefixes
    (link-local, loopback, RFC1918, cloud metadata) are denied by default
    unless explicitly listed in ``ARTEX_SCOPE_CIDRS``.

    Args:
        denied: whether the target falls in a denied prefix.

    Returns:
        A dict: ``{"denied", "reason"}``.
    """
    if denied:
        return {"denied": True,
                "reason": "target in a default-denied metadata/private prefix; execution blocked unless explicitly scoped"}
    return {"denied": False,
            "reason": "target outside the denied prefixes; execution permitted within scope"}


def task_id_validate_decision(valid: bool) -> Dict[str, object]:
    """Decide the ARTEX task-ID validation decision.

    Mirrors ARTEX's sandbox validation: a task ID must match the safe
    identifier regex (and contain no ``..``) before it is used for Docker
    names, labels and workspace paths.

    Args:
        valid: whether the task ID is valid.

    Returns:
        A dict: ``{"valid", "reason"}``.
    """
    if valid:
        return {"valid": True,
                "reason": "task ID matches the safe identifier regex; safe for Docker names, labels and paths"}
    return {"valid": False,
            "reason": "task ID fails the safe identifier regex; rejected before use"}


def env_name_forbidden_decision(forbidden: bool) -> Dict[str, object]:
    """Decide the ARTEX forbidden-environment-name decision.

    Mirrors ARTEX's sandbox validation: environment names matching secret,
    cloud or DB patterns (ARTEX_*, *_KEY, *_TOKEN, *_PASSWORD, PG*, AWS_*,
    GCP_*, AZURE_*) are forbidden.

    Args:
        forbidden: whether the environment name is forbidden.

    Returns:
        A dict: ``{"forbidden", "reason"}``.
    """
    if forbidden:
        return {"forbidden": True,
                "reason": "environment name matches a forbidden secret/cloud/DB pattern; rejected"}
    return {"forbidden": False,
            "reason": "environment name passes the forbidden-pattern check"}


def goal_decompose_decision(decomposed: bool) -> Dict[str, object]:
    """Decide the ARTEX goal-decompose decision.

    Mirrors ARTEX's goals: a goal is a final deliverable / verifiable result
    (not recon, not an attack step), and operation constraints are extracted
    and registered before decomposition.

    Args:
        decomposed: whether the goal is decomposed into final deliverables.

    Returns:
        A dict: ``{"decomposed", "reason"}``.
    """
    if decomposed:
        return {"decomposed": True,
                "reason": "goal decomposed into final deliverables after extracting operation constraints"}
    return {"decomposed": False,
            "reason": "goal not decomposed into final deliverables; treated as a step or left raw"}


def hypothesis_lifecycle_decision(state: str) -> Dict[str, object]:
    """Decide the ARTEX hypothesis-lifecycle decision.

    Mirrors ARTEX's hypothesis: a hypothesis node carries a subtype and
    status (open, closed, reopened) with close/reopen reasons and new
    evidence.

    Args:
        state: the hypothesis state.

    Returns:
        A dict: ``{"state", "reason"}``.
    """
    choices = {
        "open": "hypothesis open and actively being tested",
        "closed": "hypothesis closed with a close reason",
        "reopened": "hypothesis reopened with a reopen reason and new evidence",
    }
    key = str(state or "").strip().lower()
    return {"state": key,
            "reason": choices.get(key, "unrecognised hypothesis state; treated as open")}


def coverage_toggle_decision(enabled: bool) -> Dict[str, object]:
    """Decide the ARTEX coverage-toggle decision.

    Mirrors ARTEX's coverage: asset-coverage tools stay available when the
    per-task coverage flag is on; a nil store or a transient read error
    leaves coverage on so tools are not dropped mid-run.

    Args:
        enabled: whether coverage tools are available.

    Returns:
        A dict: ``{"enabled", "reason"}``.
    """
    if enabled:
        return {"enabled": True,
                "reason": "asset-coverage tools available for this task (nil store or flag on)"}
    return {"enabled": False,
            "reason": "asset-coverage tools disabled for this task by the coverage flag"}


def two_graph_decision(graph: str) -> Dict[str, object]:
    """Decide the ARTEX two-graph decision.

    Mirrors ARTEX's architecture: two linked graphs live in PostgreSQL — the
    asset graph (what exists) and the exploration graph (what was tried,
    with what result and why), linked by anchors.

    Args:
        graph: which graph the concern belongs to.

    Returns:
        A dict: ``{"graph", "reason"}``.
    """
    choices = {
        "asset": "asset graph records what exists (companies, scope, assets, task scope)",
        "exploration": "exploration graph records what was tried, with what result and why (nodes, intents, coverage)",
    }
    key = str(graph or "").strip().lower()
    return {"graph": key,
            "reason": choices.get(key, "unrecognised graph; both graphs linked by anchors")}


def rsi_loop_decision(loop: str) -> Dict[str, object]:
    """Decide the ARTEX RSI-loop decision.

    Mirrors ARTEX's RSI contract: three loops — within a task (planner,
    worker, retester, adversarial gate), across tasks (evidence-gated
    lessons), and on the harness (prompts, skills, tool guidance) — where
    only the harness loop can produce improver gain and is governed by the
    loop-C contract (benchmarks adopt, owner approval, immutable surfaces).

    Args:
        loop: the loop letter (a, b, c).

    Returns:
        A dict: ``{"loop", "reason"}``.
    """
    choices = {
        "a": "loop A: within a task (planner, worker, retester, adversarial gate)",
        "b": "loop B: across tasks (evidence-gated lessons from closed tasks)",
        "c": "loop C: on the harness (prompts, skills, tool guidance) governed by the loop-C contract",
    }
    key = str(loop or "").strip().lower()
    return {"loop": key,
            "reason": choices.get(key, "unrecognised loop; the three loops are a, b and c")}


def audit_entry_decision(decision: str) -> Dict[str, object]:
    """Decide the ARTEX audit-entry decision.

    Mirrors ARTEX's guard: an AuditEntry records one gated tool call with
    an allow/block action, and only the FINAL decision is recorded — an
    allow written before a later block is not shown as allowed in Audit().

    Args:
        decision: the final allow/block decision.

    Returns:
        A dict: ``{"action", "reason"}``.
    """
    key = str(decision or "").strip().lower()
    if key == "block":
        return {"action": "block",
                "reason": "the gated call was blocked; the block is the final recorded audit entry"}
    return {"action": "allow",
            "reason": "the gated call was allowed; the allow is the final recorded audit entry"}

def target_gate_passes_decision(passes: int) -> Dict[str, object]:
    """Decide the ARTEX target-gate recheck-loop decision.

    Mirrors ARTEX's guard: ``targetPasses`` (3) bounds the request-and-
    recheck loop of one tool call, so the target gate cannot loop
    indefinitely.

    Args:
        passes: the number of target-gate passes used.

    Returns:
        A dict: ``{"bounded", "reason"}``.
    """
    if passes > 3:
        return {"bounded": False,
                "reason": f"target-gate recheck loop used {passes} passes, over the targetPasses=3 bound"}
    return {"bounded": True,
            "reason": f"target-gate recheck loop used {passes} passes, within the targetPasses=3 bound"}

def goal_scope_decision(scoped: bool) -> Dict[str, object]:
    """Decide the ARTEX goal-scope decision.

    Mirrors ARTEX's goals: the minimal-scope principle — register only the
    one target the user explicitly named, never enlarge it; scope is the
    denominator of asset test coverage.

    Args:
        scoped: whether the scope was registered minimally from explicit targets.

    Returns:
        A dict: ``{"scoped", "reason"}``.
    """
    if scoped:
        return {"scoped": True,
                "reason": "scope registered minimally from the explicitly named target, never enlarged"}
    return {"scoped": False,
            "reason": "scope enlarged beyond the explicitly named target; violates the minimal-scope principle"}

def budget_child_effective_decision(own_tokens: int, own_turns: int, parent_tokens: int, parent_turns: int) -> Dict[str, object]:
    """Decide the ARTEX budget-child-effective decision.

    Mirrors ARTEX's ``EffectiveBudget``: per dimension, a child never gets
    more than its parent has left — the child's effective budget is
    ``min(own, parentRemaining)`` across both tokens and turns.

    Args:
        own_tokens: the child's own token budget.
        own_turns: the child's own turn budget.
        parent_tokens: the parent's remaining token budget.
        parent_turns: the parent's remaining turn budget.

    Returns:
        A dict: ``{"tokens", "turns", "reason"}``.
    """
    tokens = min(own_tokens, parent_tokens)
    turns = min(own_turns, parent_turns)
    return {"tokens": tokens, "turns": turns,
            "reason": "child effective budget is min(own, parent remaining) per dimension, so a child never exceeds the parent's remaining"}

def constraint_whitelist_decision(whitelist: bool) -> Dict[str, object]:
    """Decide the ARTEX constraint-whitelist decision.

    Mirrors ARTEX's constraints: an allow entry naming a target, host,
    domain, URL, IP address, CIDR or port is itself a binding
    target-scope boundary (a whitelist), even without an "Authorized
    target scope:" prefix or the word "only".

    Args:
        whitelist: whether the allow entry names a concrete target boundary.

    Returns:
        A dict: ``{"whitelist", "reason"}``.
    """
    if whitelist:
        return {"whitelist": True,
                "reason": "an allow entry naming a concrete target/host/domain/CIDR/port is itself a binding whitelist boundary"}
    return {"whitelist": False,
            "reason": "the allow entry does not name a concrete target boundary; it is not a whitelist"}

def noise_packet_cap_decision(capped: bool) -> Dict[str, object]:
    """Decide the ARTEX noise-packet-cap decision.

    Mirrors ARTEX's noise profile: nmap and masscan count packets, not
    requests, so the profile's RPS is used as a deliberately conservative
    packet cap for scanner traffic.

    Args:
        capped: whether the scanner packet rate is capped by the profile RPS.

    Returns:
        A dict: ``{"capped", "reason"}``.
    """
    if capped:
        return {"capped": True,
                "reason": "scanner packet rate capped by the profile RPS, since nmap/masscan count packets not requests"}
    return {"capped": False,
            "reason": "scanner packet rate uncapped; a scanner can send packets far beyond the profile RPS"}

# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class ARTEXReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_artex_code(text: str) -> ARTEXReview:
    """Review an ARTEX concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return ARTEXReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: ARTEXReview) -> str:
    """Render an ARTEXReview as a short deterministic report."""
    lines = [f"ARTEX review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
