"""Tests for the Vercel Agent Skills patterns core (S789)."""
import capri_runtime.vercel_skills_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_DOMAINS, m.AREA_AUDIT, m.AREA_INVESTIGATION,
        m.AREA_RULES, m.AREA_FORMAT, m.AREA_SCRIPT,
    }


def test_classify_pattern_area_rules():
    assert m.classify_pattern_area("apply a prioritized rule set ordered by impact") == m.AREA_RULES


def test_classify_pattern_area_audit():
    assert m.classify_pattern_area("collect metrics first before investigating") == m.AREA_AUDIT


def test_classify_pattern_area_domains_default():
    assert m.classify_pattern_area("the skill domain for optimization") == m.AREA_DOMAINS


def test_select_idiom():
    assert m.select_idiom(m.AREA_INVESTIGATION) == m.IDIOMS[m.AREA_INVESTIGATION]


def test_detect_anti_pattern_metrics_skipped():
    hits = m.detect_anti_pattern("an audit that investigates before collecting metrics")
    assert "metrics_skipped" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("metrics collected first")
    assert "metrics_skipped" not in hits


def test_detect_anti_pattern_investigation_unscoped():
    hits = m.detect_anti_pattern("investigation that scans everything")
    assert "investigation_unscoped" in hits


def test_detect_anti_pattern_rules_unprioritized():
    hits = m.detect_anti_pattern("a rule set not prioritized")
    assert "rules_unprioritized" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "metrics collected first, scoped investigation, prioritized rules, format-compliant")
    assert hits == []


def test_skill_domain_react():
    assert m.skill_domain_decision("react next.js")["skill_domain"] == "react"


def test_skill_domain_optimization():
    assert m.skill_domain_decision("cost optimization")["skill_domain"] == "optimization"


def test_skill_domain_design():
    assert m.skill_domain_decision("design ui")["skill_domain"] == "design"


def test_audit_approach_decision():
    assert m.audit_approach_decision(True)["metrics_first"] is True


def test_investigation_scope_decision():
    assert m.investigation_scope_decision(False)["scoped"] is False


def test_rule_priority_decision():
    assert m.rule_priority_decision(True)["prioritized"] is True


def test_format_compliance_decision():
    assert m.format_compliance_decision(False)["compliant"] is False


def test_review_and_format():
    review = m.review_vercel_skills_code("apply a prioritized rule set ordered by impact")
    assert review.area == m.AREA_RULES
    text = m.format_review(review)
    assert "rules" in text
    assert "idiom" in text


# --- deepened distillations (S797) ------------------------------------

def test_script_bundled():
    assert m.script_decision(True)["scripted"] is True


def test_script_missing():
    assert m.script_decision(False)["scripted"] is False


def test_route_pointed():
    assert m.route_decision(True)["pointed"] is True


def test_route_unpointed():
    assert m.route_decision(False)["pointed"] is False


def test_actionable_on():
    assert m.actionable_decision(True)["actionable"] is True


def test_actionable_off():
    assert m.actionable_decision(False)["actionable"] is False


# --- deepened-further distillations (S798) --------------------------

def test_metrics_driven_on():
    assert m.metrics_decision(True)["metrics_driven"] is True


def test_metrics_driven_off():
    assert m.metrics_decision(False)["metrics_driven"] is False


def test_optimization_on():
    assert m.optimization_decision(True)["optimization"] is True


def test_optimization_off():
    assert m.optimization_decision(False)["optimization"] is False


def test_deployment_on():
    assert m.deployment_decision(True)["deployment"] is True


def test_deployment_off():
    assert m.deployment_decision(False)["deployment"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_packaged_format_on():
    assert m.packaged_format_decision(True)["packaged"] is True


def test_packaged_format_off():
    assert m.packaged_format_decision(False)["packaged"] is False


def test_optimization_focus():
    assert m.optimization_focus_decision(True)["focus"] == "optimization"


def test_optimization_general():
    assert m.optimization_focus_decision(False)["focus"] == "general"


def test_audit_focus():
    assert m.audit_focus_decision(True)["focus"] == "audit"


def test_audit_general():
    assert m.audit_focus_decision(False)["focus"] == "general"


# --- Anvil standard round 4 (S801) -----------------

def test_cost_audit():
    assert m.cost_audit_decision(True)["cost_focused"] is True


def test_route_investigation():
    assert m.route_investigation_decision(True)["route_focused"] is True


def test_reliability_audit():
    assert m.reliability_audit_decision(True)["reliability_focused"] is True


def test_reliability_audit_off():
    assert m.reliability_audit_decision(False)["reliability_focused"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_rule_category_decision():
    result = m.rule_category_decision("sample")
    assert result["category"] == "sample"
    assert "reason" in result

def test_rule_category_decision_default():
    result = m.rule_category_decision("unknown_xyz")
    assert result["category"] == "unknown_xyz"
    assert "reason" in result

def test_audit_sequence_decision():
    assert m.audit_sequence_decision(True)["sequenced"] is True

def test_audit_sequence_decision_off():
    assert m.audit_sequence_decision(False)["sequenced"] is False

def test_content_type_decision():
    result = m.content_type_decision("sample")
    assert result["content_type"] == "sample"
    assert "reason" in result

def test_content_type_decision_default():
    result = m.content_type_decision("unknown_xyz")
    assert result["content_type"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_react_native_category_decision():
    assert m.react_native_category_decision(True)["grouped"] is True

def test_react_native_category_decision_off():
    assert m.react_native_category_decision(False)["grouped"] is False

def test_web_design_category_decision():
    assert m.web_design_category_decision(True)["covered"] is True

def test_web_design_category_decision_off():
    assert m.web_design_category_decision(False)["covered"] is False

def test_writing_handbook_decision():
    assert m.writing_handbook_decision(True)["audited"] is True

def test_writing_handbook_decision_off():
    assert m.writing_handbook_decision(False)["audited"] is False


def test_skill_domain_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.skill_domain_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_domain_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_script_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.script_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.script_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_route_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.route_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.route_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_actionable_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.actionable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.actionable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_metrics_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.metrics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metrics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_optimization_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deployment_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.deployment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deployment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_packaged_format_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.packaged_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.packaged_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_optimization_focus_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.optimization_focus_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.optimization_focus_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_audit_focus_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.audit_focus_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.audit_focus_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_audit_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.cost_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_route_investigation_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.route_investigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.route_investigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_reliability_audit_decision():
    import capri_runtime.vercel_skills_patterns as m
    r1 = m.reliability_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.reliability_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
