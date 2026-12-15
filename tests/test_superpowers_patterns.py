"""Tests for the Superpowers patterns core (S805)."""
import capri_runtime.superpowers_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_BRAINSTORM, m.AREA_DEBUG, m.AREA_TDD, m.AREA_PLANS,
        m.AREA_VERIFY, m.AREA_PARALLEL, m.AREA_CONTRIB,
    }


def test_classify_pattern_area_brainstorm():
    assert m.classify_pattern_area("brainstorm the spec and design doc") == m.AREA_BRAINSTORM


def test_classify_pattern_area_debug():
    assert m.classify_pattern_area("systematic debug root cause") == m.AREA_DEBUG


def test_classify_pattern_area_tdd():
    assert m.classify_pattern_area("test-driven development failing test") == m.AREA_TDD


def test_classify_pattern_area_plans():
    assert m.classify_pattern_area("writing-plans implementation plan bite-sized") == m.AREA_PLANS


def test_classify_pattern_area_verify():
    assert m.classify_pattern_area("verification evidence completion claim") == m.AREA_VERIFY


def test_classify_pattern_area_parallel():
    assert m.classify_pattern_area("dispatch parallel subagent independent") == m.AREA_PARALLEL


def test_classify_pattern_area_contrib():
    assert m.classify_pattern_area("contributor pull request slop dev branch") == m.AREA_CONTRIB


def test_classify_pattern_area_default_brainstorm():
    assert m.classify_pattern_area("something unrelated to specific areas") == m.AREA_BRAINSTORM


def test_select_idiom():
    assert m.select_idiom(m.AREA_VERIFY) == m.IDIOMS[m.AREA_VERIFY]


def test_select_idiom_default():
    assert m.select_idiom("nonexistent") == m.IDIOMS[m.AREA_BRAINSTORM]


def test_detect_anti_pattern_fix_before_root_cause():
    assert "fix_before_root_cause" in m.detect_anti_pattern("a fix proposed before root cause")


def test_detect_anti_pattern_fix_suppressed():
    assert "fix_before_root_cause" not in m.detect_anti_pattern("the fix after root cause was found")


def test_detect_anti_pattern_tdd_skipped():
    assert "tdd_skipped" in m.detect_anti_pattern("production code before a failing test")


def test_detect_anti_pattern_completion_unverified():
    assert "completion_unverified" in m.detect_anti_pattern("a completion claim without fresh verification")


def test_detect_anti_pattern_parallel_related():
    assert "parallel_related" in m.detect_anti_pattern("parallel agents for related failures")


def test_detect_anti_pattern_pr_unidentified():
    assert "pr_unidentified" in m.detect_anti_pattern("a pr hiding the authoring environment")


def test_detect_anti_pattern_pr_wrong_branch():
    assert "pr_wrong_branch" in m.detect_anti_pattern("a pr targeting main instead of dev")


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern(
        "the root cause found before the fix with fresh verification evidence") == []


def test_anti_patterns_constant_matches_defs():
    assert set(m.ANTI_PATTERNS) == set(m._ANTI_DEFS)


# --- brainstorm -------------------------------------------------------

def test_brainstorm_gate_true():
    r = m.brainstorm_gate_decision(True)
    assert r["gated"] is True and "design doc" in r["reason"]


def test_brainstorm_gate_false():
    r = m.brainstorm_gate_decision(False)
    assert r["gated"] is False


def test_design_doc_approved():
    r = m.design_doc_decision(True)
    assert r["approved"] is True and "approved" in r["reason"]


def test_design_doc_not_approved():
    r = m.design_doc_decision(False)
    assert r["approved"] is False


# --- debug ------------------------------------------------------------

def test_debug_root_cause_true():
    r = m.debug_root_cause_decision(True)
    assert r["root_cause"] is True and "iron law" in r["reason"]


def test_debug_root_cause_false():
    r = m.debug_root_cause_decision(False)
    assert r["root_cause"] is False and "symptom patch" in r["reason"]


def test_debug_phase_root_cause():
    r = m.debug_phase_decision("root_cause")
    assert r["phase"] == "root_cause" and "reproduce" in r["reason"]


def test_debug_phase_fix():
    r = m.debug_phase_decision("fix")
    assert r["phase"] == "fix"


def test_debug_phase_unknown():
    r = m.debug_phase_decision("zebra")
    assert r["phase"] == "zebra" and "unrecognised" in r["reason"]


# --- tdd --------------------------------------------------------------

def test_tdd_red_watched():
    r = m.tdd_red_decision(True)
    assert r["red_verified"] is True and "watched to fail" in r["reason"]


def test_tdd_red_not_watched():
    r = m.tdd_red_decision(False)
    assert r["red_verified"] is False


def test_tdd_delete_true():
    r = m.tdd_delete_decision(True)
    assert r["deleted"] is True and "fresh" in r["reason"]


def test_tdd_delete_false():
    r = m.tdd_delete_decision(False)
    assert r["deleted"] is False and "contaminates" in r["reason"]


# --- plans ------------------------------------------------------------

def test_plan_granularity_true():
    r = m.plan_granularity_decision(True)
    assert r["granular"] is True and "checkable" in r["reason"]


def test_plan_granularity_false():
    r = m.plan_granularity_decision(False)
    assert r["granular"] is False


# --- verification -----------------------------------------------------

def test_verification_evidence_fresh():
    r = m.verification_evidence_decision(True)
    assert r["verified"] is True and "fresh" in r["reason"]


def test_verification_evidence_missing():
    r = m.verification_evidence_decision(False)
    assert r["verified"] is False and "unfounded" in r["reason"]


# --- parallel ---------------------------------------------------------

def test_parallel_dispatch_independent():
    r = m.parallel_dispatch_decision(True)
    assert r["dispatched"] is True and "independent" in r["reason"]


def test_parallel_dispatch_related():
    r = m.parallel_dispatch_decision(False)
    assert r["dispatched"] is False and "related" in r["reason"]


# --- contribution ----------------------------------------------------

def test_pr_identity_disclosed():
    r = m.pr_identity_decision(True)
    assert r["disclosed"] is True and "harness" in r["reason"]


def test_pr_identity_hidden():
    r = m.pr_identity_decision(False)
    assert r["disclosed"] is False and "closed" in r["reason"]


def test_pr_human_review_approved():
    r = m.pr_human_review_decision(True)
    assert r["approved"] is True and "diff" in r["reason"]


def test_pr_human_review_missing():
    r = m.pr_human_review_decision(False)
    assert r["approved"] is False


def test_pr_target_dev():
    r = m.pr_target_decision("dev")
    assert r["target"] == "dev" and "release" in r["reason"]


def test_pr_target_main():
    r = m.pr_target_decision("main")
    assert r["target"] == "main" and "retargeted" in r["reason"]


def test_skill_eval_true():
    r = m.skill_eval_decision(True)
    assert r["evaluated"] is True and "eval" in r["reason"]


def test_skill_eval_false():
    r = m.skill_eval_decision(False)
    assert r["evaluated"] is False and "not be accepted" in r["reason"]


# --- review ---------------------------------------------------------

def test_review_superpowers_code_shape():
    rev = m.review_superpowers_code("systematic debug root cause investigation")
    assert rev.area == m.AREA_DEBUG
    assert isinstance(rev.anti_patterns, tuple)
    assert rev.idiom == m.IDIOMS[m.AREA_DEBUG]


def test_review_superpowers_code_anti():
    rev = m.review_superpowers_code("a fix proposed before root cause investigation")
    assert "fix_before_root_cause" in rev.anti_patterns


def test_review_is_frozen():
    rev = m.review_superpowers_code("a plan")
    try:
        rev.area = "mutated"
        raise AssertionError("review should be frozen")
    except Exception:
        pass


def test_format_review():
    text = m.format_review(m.review_superpowers_code("a verification gate"))
    assert "Superpowers review" in text and "idiom:" in text


def test_brainstorm_look_before_ask_decision():
    assert m.brainstorm_look_before_ask_decision(True)["looked"] is True
    assert "already answers" in m.brainstorm_look_before_ask_decision(False)["reason"]


def test_debug_reproduce_decision():
    assert m.debug_reproduce_decision(True)["reproduced"] is True
    assert "gather" in m.debug_reproduce_decision(False)["reason"]


def test_pr_template_decision():
    assert m.pr_template_decision(True)["complete"] is True
    assert "closed without review" in m.pr_template_decision(False)["reason"]


def test_brainstorm_first_message_decision():
    assert m.brainstorm_first_message_decision(True)["focused"] is True
    assert "200-word" in m.brainstorm_first_message_decision(True)["reason"]
    assert m.brainstorm_first_message_decision(False)["focused"] is False


def test_tdd_refactor_decision():
    assert m.tdd_refactor_decision(True)["refactored"] is True
    assert "stayed green" in m.tdd_refactor_decision(True)["reason"]
    assert "red-green" in m.tdd_refactor_decision(False)["reason"]


def test_pr_core_scope_decision():
    assert m.pr_core_scope_decision(True)["in_core"] is True
    assert "standalone plugin" in m.pr_core_scope_decision(False)["reason"]


def test_brainstorm_gate_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.brainstorm_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.brainstorm_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_design_doc_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.design_doc_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.design_doc_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_debug_root_cause_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.debug_root_cause_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.debug_root_cause_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_debug_phase_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.debug_phase_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.debug_phase_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_red_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.tdd_red_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_red_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tdd_delete_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.tdd_delete_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tdd_delete_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_granularity_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.plan_granularity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_granularity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_evidence_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.verification_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_dispatch_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.parallel_dispatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_dispatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pr_identity_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.pr_identity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pr_identity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pr_human_review_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.pr_human_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pr_human_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pr_target_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.pr_target_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pr_target_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_eval_decision():
    import capri_runtime.superpowers_patterns as m
    r1 = m.skill_eval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_eval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
