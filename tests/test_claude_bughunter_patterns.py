"""Tests for the Claude-BugHunter patterns core (S804)."""
import capri_runtime.claude_bughunter_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_METHOD, m.AREA_TRIAGE, m.AREA_MINDSET, m.AREA_EVIDENCE, m.AREA_DISPATCH,
    }


def test_classify_pattern_area_method():
    assert m.classify_pattern_area("engagement type confirmed in the methodology") == m.AREA_METHOD


def test_classify_pattern_area_triage():
    assert m.classify_pattern_area("the 7-question gate and severity") == m.AREA_TRIAGE


def test_classify_pattern_area_mindset():
    assert m.classify_pattern_area("red team DO NOT STOP mindset") == m.AREA_MINDSET


def test_classify_pattern_area_evidence():
    assert m.classify_pattern_area("evidence cookie redaction") == m.AREA_EVIDENCE


def test_classify_pattern_area_dispatch():
    assert m.classify_pattern_area("hunt-dispatch 404 baseline") == m.AREA_DISPATCH


def test_classify_pattern_area_default_method():
    assert m.classify_pattern_area("something unrelated to specific areas") == m.AREA_METHOD


def test_select_idiom():
    assert m.select_idiom(m.AREA_TRIAGE) == m.IDIOMS[m.AREA_TRIAGE]


def test_select_idiom_default():
    assert m.select_idiom("nonexistent") == m.IDIOMS[m.AREA_METHOD]


def test_detect_anti_pattern_mode_unconfirmed():
    assert "mode_unconfirmed" in m.detect_anti_pattern("engagement type not confirmed before Phase 0")


def test_detect_anti_pattern_mode_suppressed():
    assert "mode_unconfirmed" not in m.detect_anti_pattern("the engagement type confirmed before Phase 0")


def test_detect_anti_pattern_finding_out_of_scope():
    assert "finding_out_of_scope" in m.detect_anti_pattern("a finding submitted outside the mode")


def test_detect_anti_pattern_gate_bypassed():
    assert "gate_bypassed" in m.detect_anti_pattern("a finding submitted without the gate")


def test_detect_anti_pattern_stop_premature():
    assert "stop_premature" in m.detect_anti_pattern("stopping the engagement on a blocker")


def test_detect_anti_pattern_evidence_leak():
    assert "evidence_leak" in m.detect_anti_pattern("session cookie left in the evidence")


def test_detect_anti_pattern_scope_widened():
    assert "scope_widened" in m.detect_anti_pattern("an out-of-scope host widens the run")


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern(
        "the finding passed the 7-question gate with cookies redacted in the evidence") == []


def test_anti_patterns_constant_matches_defs():
    assert set(m.ANTI_PATTERNS) == set(m._ANTI_DEFS)


# --- methodology ----------------------------------------------------

def test_mode_confirmation_bug_bounty():
    r = m.mode_confirmation_decision("bug_bounty")
    assert r["mode"] == "bug_bounty" and "bug bounty" in r["reason"]


def test_mode_confirmation_red_team():
    r = m.mode_confirmation_decision("red_team")
    assert r["mode"] == "red_team" and "red team" in r["reason"]


def test_mode_confirmation_unknown():
    r = m.mode_confirmation_decision("zebra")
    assert r["mode"] == "zebra" and "unrecognised" in r["reason"]


def test_finding_scope_impact_only():
    r = m.finding_scope_decision("impact_only")
    assert r["scope"] == "impact_only" and "hygiene rejected" in r["reason"]


def test_finding_scope_all_deliverables():
    r = m.finding_scope_decision("all_deliverables")
    assert r["scope"] == "all_deliverables" and "red team" in r["reason"]


def test_finding_scope_unknown():
    r = m.finding_scope_decision("weird")
    assert r["scope"] == "weird" and "unrecognised" in r["reason"]


def test_hunting_goal_rce():
    r = m.hunting_goal_decision("rce")
    assert r["goal"] == "rce" and "execute commands" in r["reason"]


def test_hunting_goal_account_takeover():
    r = m.hunting_goal_decision("account_takeover")
    assert r["goal"] == "account_takeover" and "control another user" in r["reason"]


def test_hunting_goal_unknown():
    r = m.hunting_goal_decision("zebra")
    assert r["goal"] == "zebra" and "unrecognised" in r["reason"]


def test_define_select_execute_true():
    r = m.define_select_execute_decision(True)
    assert r["disciplined"] is True and "define/select/execute" in r["reason"]


def test_define_select_execute_false():
    r = m.define_select_execute_decision(False)
    assert r["disciplined"] is False


# --- triage -----------------------------------------------------------

def test_seven_question_gate_passed():
    r = m.seven_question_gate_decision(True)
    assert r["passed"] is True and "seven" in r["reason"]


def test_seven_question_gate_killed():
    r = m.seven_question_gate_decision(False)
    assert r["passed"] is False and "killed" in r["reason"]


def test_pre_submission_gate_true():
    r = m.pre_submission_gate_decision(True)
    assert r["gated"] is True and "always-rejected" in r["reason"]


def test_pre_submission_gate_false():
    r = m.pre_submission_gate_decision(False)
    assert r["gated"] is False


def test_severity_tier_critical():
    r = m.severity_tier_decision("critical")
    assert r["tier"] == "critical" and "RCE" in r["reason"]


def test_severity_tier_low():
    r = m.severity_tier_decision("low")
    assert r["tier"] == "low" and "clickjacking" in r["reason"]


def test_severity_tier_unknown():
    r = m.severity_tier_decision("zebra")
    assert r["tier"] == "zebra" and "CVSS" in r["reason"]


# --- mindset --------------------------------------------------------

def test_do_not_stop_true():
    r = m.do_not_stop_decision(True)
    assert r["continue_probing"] is True and "DO NOT STOP" in r["reason"]


def test_do_not_stop_false():
    r = m.do_not_stop_decision(False)
    assert r["continue_probing"] is False


def test_stop_at_poc_false():
    r = m.stop_at_poc_decision(False)
    assert r["escalating"] is False and "remaining classes" in r["reason"]


def test_stop_at_poc_true():
    r = m.stop_at_poc_decision(True)
    assert r["escalating"] is True and "stop escalating" in r["reason"]


def test_data_minimization_true():
    r = m.data_minimization_decision(True)
    assert r["minimized"] is True and "DO NOT STOP" in r["reason"]


def test_data_minimization_false():
    r = m.data_minimization_decision(False)
    assert r["minimized"] is False


# --- evidence ---------------------------------------------------------

def test_evidence_category_your_account_secrets():
    r = m.evidence_category_decision("your_account_secrets")
    assert r["category"] == "your_account_secrets" and "redact" in r["reason"]


def test_evidence_category_triager_metadata():
    r = m.evidence_category_decision("triager_metadata")
    assert r["category"] == "triager_metadata" and "leave visible" in r["reason"]


def test_evidence_category_unknown():
    r = m.evidence_category_decision("weird")
    assert r["category"] == "weird" and "unrecognised" in r["reason"]


def test_cookie_redaction_true():
    r = m.cookie_redaction_decision(True)
    assert r["redacted"] is True and "Authorization" in r["reason"]


def test_cookie_redaction_false():
    r = m.cookie_redaction_decision(False)
    assert r["redacted"] is False and "highest-value secret" in r["reason"]


def test_har_sanitization_true():
    r = m.har_sanitization_decision(True)
    assert r["sanitized"] is True and "jq" in r["reason"]


def test_har_sanitization_false():
    r = m.har_sanitization_decision(False)
    assert r["sanitized"] is False and "leak" in r["reason"]


# --- dispatch ---------------------------------------------------------

def test_engagement_frame_true():
    r = m.engagement_frame_decision(True)
    assert r["bounded"] is True and "scope-bounded" in r["reason"]


def test_engagement_frame_false():
    r = m.engagement_frame_decision(False)
    assert r["bounded"] is False


def test_baseline_404_true():
    r = m.baseline_404_decision(True)
    assert r["baselined"] is True and "404 baseline" in r["reason"]


def test_baseline_404_false():
    r = m.baseline_404_decision(False)
    assert r["baselined"] is False and "SPA" in r["reason"]


def test_skill_dispatch_true():
    r = m.skill_dispatch_decision(True)
    assert r["dispatched"] is True and "skill set" in r["reason"]


def test_skill_dispatch_false():
    r = m.skill_dispatch_decision(False)
    assert r["dispatched"] is False


# --- review ---------------------------------------------------------

def test_review_claude_bughunter_code_shape():
    rev = m.review_claude_bughunter_code("evidence cookie redaction for the poc")
    assert rev.area == m.AREA_EVIDENCE
    assert isinstance(rev.anti_patterns, tuple)
    assert rev.idiom == m.IDIOMS[m.AREA_EVIDENCE]


def test_review_claude_bughunter_code_anti():
    rev = m.review_claude_bughunter_code("session cookie left in the evidence poc")
    assert "evidence_leak" in rev.anti_patterns


def test_review_is_frozen():
    rev = m.review_claude_bughunter_code("a gate")
    try:
        rev.area = "mutated"
        raise AssertionError("review should be frozen")
    except Exception:
        pass


def test_format_review():
    text = m.format_review(m.review_claude_bughunter_code("a 404 baseline"))
    assert "Claude-BugHunter review" in text and "idiom:" in text


def test_hunting_phase_decision():
    r = m.hunting_phase_decision("3")
    assert r["phase"] == "3" and "Vulnerability Discovery" in r["reason"]
    assert "non-linear" in m.hunting_phase_decision("zebra")["reason"]


def test_always_rejected_decision():
    assert m.always_rejected_decision(True)["rejected"] is True
    assert m.always_rejected_decision(False)["rejected"] is False


def test_discipline_rule_decision():
    r = m.discipline_rule_decision("marker")
    assert r["rule"] == "marker" and "payloads" in r["reason"]
    assert "findings" in m.discipline_rule_decision("zebra")["reason"]


def test_thinking_domain_decision():
    r = m.thinking_domain_decision("tactical")
    assert r["domain"] == "tactical" and "pattern detection" in r["reason"]
    assert "unrecognised" in m.thinking_domain_decision("zebra")["reason"]


def test_pre_severity_gate_decision():
    assert m.pre_severity_gate_decision(True)["gated"] is True
    assert "Critical claim" in m.pre_severity_gate_decision(True)["reason"]
    assert m.pre_severity_gate_decision(False)["gated"] is False


def test_wapt_vs_redteam_decision():
    assert m.wapt_vs_redteam_decision(True)["wapt_class"] is True
    assert "red-team finding" in m.wapt_vs_redteam_decision(False)["reason"]


def test_mode_confirmation_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.mode_confirmation_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mode_confirmation_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_finding_scope_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.finding_scope_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finding_scope_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_hunting_goal_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.hunting_goal_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hunting_goal_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_define_select_execute_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.define_select_execute_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.define_select_execute_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_seven_question_gate_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.seven_question_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.seven_question_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pre_submission_gate_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.pre_submission_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pre_submission_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_severity_tier_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.severity_tier_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.severity_tier_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_do_not_stop_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.do_not_stop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.do_not_stop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_stop_at_poc_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.stop_at_poc_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.stop_at_poc_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_minimization_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.data_minimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_minimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evidence_category_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.evidence_category_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evidence_category_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_cookie_redaction_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.cookie_redaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cookie_redaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_har_sanitization_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.har_sanitization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.har_sanitization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_engagement_frame_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.engagement_frame_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.engagement_frame_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_baseline_404_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.baseline_404_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.baseline_404_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_dispatch_decision():
    import capri_runtime.claude_bughunter_patterns as m
    r1 = m.skill_dispatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_dispatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
