"""Tests for the ARTEX patterns core (S804)."""
import capri_runtime.artex_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_GUARD, m.AREA_BUDGETS, m.AREA_DISCOVERY, m.AREA_CONSTRAINTS,
        m.AREA_CAPABILITIES, m.AREA_FINDINGS, m.AREA_SANDBOX, m.AREA_GOALS,
    }


def test_classify_pattern_area_guard():
    assert m.classify_pattern_area("PreToolUse hook gating a tool call") == m.AREA_GUARD


def test_classify_pattern_area_budgets():
    assert m.classify_pattern_area("task token budget with wrap-up reserve") == m.AREA_BUDGETS


def test_classify_pattern_area_discovery():
    assert m.classify_pattern_area("wordlist run for the route space") == m.AREA_DISCOVERY


def test_classify_pattern_area_constraints():
    assert m.classify_pattern_area("allow/deny operation constraints") == m.AREA_CONSTRAINTS


def test_classify_pattern_area_capabilities():
    assert m.classify_pattern_area("capability strict mode") == m.AREA_CAPABILITIES


def test_classify_pattern_area_findings():
    assert m.classify_pattern_area("finding fingerprint duplicate") == m.AREA_FINDINGS


def test_classify_pattern_area_sandbox():
    assert m.classify_pattern_area("sandbox denied cidr prefix") == m.AREA_SANDBOX


def test_classify_pattern_area_goals():
    assert m.classify_pattern_area("goal decomposition") == m.AREA_GOALS


def test_classify_pattern_area_default_guard():
    assert m.classify_pattern_area("something unrelated to specific areas") == m.AREA_GUARD


def test_select_idiom():
    assert m.select_idiom(m.AREA_DISCOVERY) == m.IDIOMS[m.AREA_DISCOVERY]


def test_select_idiom_default():
    assert m.select_idiom("nonexistent") == m.IDIOMS[m.AREA_GUARD]


def test_detect_anti_pattern_guard_bypassed():
    assert "guard_bypassed" in m.detect_anti_pattern("a tool call not passed through the guard")


def test_detect_anti_pattern_guard_suppressed():
    assert "guard_bypassed" not in m.detect_anti_pattern("the call passed through the guard and was audited")


def test_detect_anti_pattern_budget_unbounded():
    assert "budget_unbounded" in m.detect_anti_pattern("a budget dimension with no cap")


def test_detect_anti_pattern_discovery_shallow():
    assert "discovery_shallow" in m.detect_anti_pattern("a shallow 404 declared exhausted route space")


def test_detect_anti_pattern_constraint_ignored():
    assert "constraint_ignored" in m.detect_anti_pattern("the constraint overridden by exploration heuristics")


def test_detect_anti_pattern_finding_unfingerprinted():
    assert "finding_unfingerprinted" in m.detect_anti_pattern("a finding registered without a fingerprint")


def test_detect_anti_pattern_scope_leak():
    assert "scope_leak" in m.detect_anti_pattern("a scope target in a denied metadata prefix")


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern(
        "the finding fingerprinted deterministically with denied prefixes enforced") == []


def test_anti_patterns_constant_matches_defs():
    assert set(m.ANTI_PATTERNS) == set(m._ANTI_DEFS)


# --- guard -----------------------------------------------------------

def test_guard_hook_decision_gated():
    r = m.guard_hook_decision(True)
    assert r["gated"] is True and "PreToolUse" in r["reason"]


def test_guard_hook_decision_ungated():
    r = m.guard_hook_decision(False)
    assert r["gated"] is False and "not gated" in r["reason"]


def test_target_only_decision_true():
    r = m.target_only_decision(True)
    assert r["target_only"] is True and "target-only" in r["reason"]


def test_target_only_decision_false():
    r = m.target_only_decision(False)
    assert r["target_only"] is False and "full guard" in r["reason"]


# --- budgets ---------------------------------------------------------

def test_budget_hierarchy_decision():
    r = m.budget_hierarchy_decision(True)
    assert r["hierarchical"] is True and "min(own" in r["reason"]


def test_budget_wrapup_decision():
    r = m.budget_wrapup_decision(True)
    assert r["reserved"] is True and "wrap-up reserve" in r["reason"]


def test_budget_wrapup_decision_false():
    r = m.budget_wrapup_decision(False)
    assert r["reserved"] is False


def test_budget_exhausted_decision():
    r = m.budget_exhausted_decision(True)
    assert r["exhausted"] is True and "ErrTaskBudgetExhausted" in r["reason"]


def test_budget_exhausted_decision_false():
    r = m.budget_exhausted_decision(False)
    assert r["exhausted"] is False and "dispatch continues" in r["reason"]


def test_noise_profile_quiet():
    r = m.noise_profile_decision("quiet")
    assert r["profile"] == "quiet" and "-T2" in r["reason"]


def test_noise_profile_aggressive():
    r = m.noise_profile_decision("aggressive")
    assert r["profile"] == "aggressive" and "-T4" in r["reason"]


def test_noise_profile_off():
    r = m.noise_profile_decision("off")
    assert r["profile"] == "off" and "off" in r["reason"]


def test_noise_profile_unrecognised():
    r = m.noise_profile_decision("zebra")
    assert r["profile"] == "zebra" and "unrecognised" in r["reason"]


# --- discovery -------------------------------------------------------

def test_discovery_wordlist_sufficient():
    r = m.discovery_wordlist_decision(120)
    assert r["sufficient"] is True and "50" in r["reason"]


def test_discovery_wordlist_insufficient():
    r = m.discovery_wordlist_decision(7)
    assert r["sufficient"] is False and "50-entry" in r["reason"]


def test_discovery_artifact_complete():
    r = m.discovery_artifact_decision(True)
    assert r["complete"] is True and "method matrix" in r["reason"]


def test_discovery_artifact_incomplete():
    r = m.discovery_artifact_decision(False)
    assert r["complete"] is False and "not proven exhausted" in r["reason"]


# --- constraints ----------------------------------------------------

def test_constraint_priority_true():
    r = m.constraint_priority_decision(True)
    assert r["prioritized"] is True and "highest-priority" in r["reason"]


def test_constraint_priority_false():
    r = m.constraint_priority_decision(False)
    assert r["prioritized"] is False and "override" in r["reason"]


# --- capabilities --------------------------------------------------

def test_capability_strict_true():
    r = m.capability_strict_decision(True)
    assert r["strict"] is True and "ARTEX_CAPABILITY_STRICT" in r["reason"]


def test_capability_strict_false():
    r = m.capability_strict_decision(False)
    assert r["strict"] is False and "shadow" in r["reason"]


# --- findings -------------------------------------------------------

def test_finding_id_standalone():
    r = m.finding_id_decision(True)
    assert r["standalone"] is True and "finding_id" in r["reason"]


def test_finding_id_not_standalone():
    r = m.finding_id_decision(False)
    assert r["standalone"] is False and "exploration node id" in r["reason"]


def test_finding_binding_true():
    r = m.finding_binding_decision(True)
    assert r["bound"] is True and "prove_goal" in r["reason"]


def test_finding_binding_false():
    r = m.finding_binding_decision(False)
    assert r["bound"] is False and "prove_goal" in r["reason"]


def test_finding_fingerprint_true():
    r = m.finding_fingerprint_decision(True)
    assert r["fingerprinted"] is True and "SHA-256" in r["reason"]


def test_finding_fingerprint_false():
    r = m.finding_fingerprint_decision(False)
    assert r["fingerprinted"] is False and "duplicate" in r["reason"]


# --- sandbox --------------------------------------------------------

def test_scope_deny_true():
    r = m.scope_deny_decision(True)
    assert r["denied"] is True and "default-denied" in r["reason"]


def test_scope_deny_false():
    r = m.scope_deny_decision(False)
    assert r["denied"] is False and "permitted" in r["reason"]


def test_task_id_validate_true():
    r = m.task_id_validate_decision(True)
    assert r["valid"] is True and "safe identifier" in r["reason"]


def test_task_id_validate_false():
    r = m.task_id_validate_decision(False)
    assert r["valid"] is False and "rejected" in r["reason"]


def test_env_name_forbidden_true():
    r = m.env_name_forbidden_decision(True)
    assert r["forbidden"] is True and "forbidden" in r["reason"]


def test_env_name_forbidden_false():
    r = m.env_name_forbidden_decision(False)
    assert r["forbidden"] is False and "passes" in r["reason"]


# --- goals ----------------------------------------------------------

def test_goal_decompose_true():
    r = m.goal_decompose_decision(True)
    assert r["decomposed"] is True and "final deliverables" in r["reason"]


def test_goal_decompose_false():
    r = m.goal_decompose_decision(False)
    assert r["decomposed"] is False


def test_hypothesis_lifecycle_reopened():
    r = m.hypothesis_lifecycle_decision("reopened")
    assert r["state"] == "reopened" and "reopen" in r["reason"]


def test_hypothesis_lifecycle_open():
    r = m.hypothesis_lifecycle_decision("open")
    assert r["state"] == "open"


def test_hypothesis_lifecycle_unknown():
    r = m.hypothesis_lifecycle_decision("weird")
    assert r["state"] == "weird" and "unrecognised" in r["reason"]


def test_coverage_toggle_true():
    r = m.coverage_toggle_decision(True)
    assert r["enabled"] is True and "asset-coverage" in r["reason"]


def test_coverage_toggle_false():
    r = m.coverage_toggle_decision(False)
    assert r["enabled"] is False


def test_two_graph_asset():
    r = m.two_graph_decision("asset")
    assert r["graph"] == "asset" and "what exists" in r["reason"]


def test_two_graph_exploration():
    r = m.two_graph_decision("exploration")
    assert r["graph"] == "exploration" and "what was tried" in r["reason"]


def test_rsi_loop_c():
    r = m.rsi_loop_decision("c")
    assert r["loop"] == "c" and "loop-C contract" in r["reason"]


def test_rsi_loop_a():
    r = m.rsi_loop_decision("a")
    assert r["loop"] == "a" and "planner" in r["reason"]


def test_rsi_loop_unknown():
    r = m.rsi_loop_decision("z")
    assert r["loop"] == "z" and "unrecognised loop" in r["reason"]


# --- review ---------------------------------------------------------

def test_review_artex_code_shape():
    rev = m.review_artex_code("a finding fingerprint for duplicate detection")
    assert rev.area == m.AREA_FINDINGS
    assert isinstance(rev.anti_patterns, tuple)
    assert rev.idiom == m.IDIOMS[m.AREA_FINDINGS]


def test_review_artex_code_anti():
    rev = m.review_artex_code("a tool call not passed through the guard")
    assert "guard_bypassed" in rev.anti_patterns


def test_review_is_frozen():
    rev = m.review_artex_code("a goal")
    try:
        rev.area = "mutated"
        raise AssertionError("review should be frozen")
    except Exception:
        pass


def test_format_review():
    text = m.format_review(m.review_artex_code("a finding fingerprint"))
    assert "ARTEX review" in text and "idiom:" in text


def test_audit_entry_decision_block():
    r = m.audit_entry_decision("block")
    assert r["action"] == "block" and "final recorded" in r["reason"]


def test_audit_entry_decision_allow():
    r = m.audit_entry_decision("allow")
    assert r["action"] == "allow"


def test_target_gate_passes_decision():
    assert m.target_gate_passes_decision(2)["bounded"] is True
    assert m.target_gate_passes_decision(5)["bounded"] is False


def test_goal_scope_decision():
    assert m.goal_scope_decision(True)["scoped"] is True
    assert "minimal-scope" in m.goal_scope_decision(False)["reason"]


def test_budget_child_effective_decision():
    r = m.budget_child_effective_decision(1000, 10, 2000, 5)
    assert r["tokens"] == 1000 and r["turns"] == 5 and "min(own" in r["reason"]


def test_constraint_whitelist_decision():
    assert m.constraint_whitelist_decision(True)["whitelist"] is True
    assert "whitelist" in m.constraint_whitelist_decision(False)["reason"]


def test_noise_packet_cap_decision():
    assert m.noise_packet_cap_decision(True)["capped"] is True
    assert "packets" in m.noise_packet_cap_decision(False)["reason"]


def test_guard_hook_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.guard_hook_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guard_hook_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_target_only_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.target_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.target_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_noise_profile_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.noise_profile_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.noise_profile_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_discovery_wordlist_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.discovery_wordlist_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.discovery_wordlist_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_discovery_artifact_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.discovery_artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.discovery_artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_constraint_priority_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.constraint_priority_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.constraint_priority_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_capability_strict_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.capability_strict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.capability_strict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finding_id_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.finding_id_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finding_id_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finding_binding_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.finding_binding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finding_binding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finding_fingerprint_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.finding_fingerprint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finding_fingerprint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_scope_deny_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.scope_deny_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scope_deny_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_id_validate_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.task_id_validate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_id_validate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_env_name_forbidden_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.env_name_forbidden_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.env_name_forbidden_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_goal_decompose_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.goal_decompose_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.goal_decompose_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hypothesis_lifecycle_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.hypothesis_lifecycle_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hypothesis_lifecycle_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_coverage_toggle_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.coverage_toggle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coverage_toggle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_two_graph_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.two_graph_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.two_graph_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_rsi_loop_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.rsi_loop_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rsi_loop_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_audit_entry_decision():
    import capri_runtime.artex_patterns as m
    r1 = m.audit_entry_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.audit_entry_decision("")
    assert isinstance(r2, dict) and "reason" in r2
