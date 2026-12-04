"""Tests for the Addy Osmani Agent Skills patterns core (S790)."""
import capri_runtime.addyosmani_skills_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_PHASES, m.AREA_GATES, m.AREA_ACTIVATION,
        m.AREA_PRACTICES, m.AREA_REVIEW, m.AREA_TDD,
    }


def test_classify_pattern_area_tdd():
    assert m.classify_pattern_area("enforce red-green-refactor tdd") == m.AREA_TDD


def test_classify_pattern_area_review():
    assert m.classify_pattern_area("a multi-axis code review before merge") == m.AREA_REVIEW


def test_classify_pattern_area_phases_default():
    assert m.classify_pattern_area("map the skill to a lifecycle phase") == m.AREA_PHASES


def test_select_idiom():
    assert m.select_idiom(m.AREA_GATES) == m.IDIOMS[m.AREA_GATES]


def test_detect_anti_pattern_review_single_axis():
    hits = m.detect_anti_pattern("a review that checks only one axis")
    assert "review_single_axis" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a multi-axis review")
    assert "review_single_axis" not in hits


def test_detect_anti_pattern_gate_skipped():
    hits = m.detect_anti_pattern("a phase advances without a quality gate")
    assert "gate_skipped" in hits


def test_detect_anti_pattern_tdd_not_enforced():
    hits = m.detect_anti_pattern("development that does not enforce tdd")
    assert "tdd_not_enforced" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a multi-axis review with an enforced quality gate, auto-activation, and enforced tdd")
    assert hits == []


def test_skill_phase_design():
    assert m.skill_phase_decision("design and requirements")["skill_phase"] == "design"


def test_skill_phase_build():
    assert m.skill_phase_decision("build code")["skill_phase"] == "build"


def test_skill_phase_ship():
    assert m.skill_phase_decision("ship release")["skill_phase"] == "ship"


def test_quality_gate_decision():
    assert m.quality_gate_decision(True)["gated"] is True


def test_activation_decision():
    assert m.activation_decision(False)["auto"] is False


def test_practice_decision():
    assert m.practice_decision(True)["encoded"] is True


def test_review_axis_multi():
    assert m.review_axis_decision(5)["multi_axis"] is True


def test_review_axis_single():
    assert m.review_axis_decision(1)["multi_axis"] is False


def test_tdd_decision():
    assert m.tdd_decision(False)["enforced"] is False


def test_review_and_format():
    review = m.review_addyosmani_skills_code("enforce red-green-refactor tdd")
    assert review.area == m.AREA_TDD
    text = m.format_review(review)
    assert "tdd" in text
    assert "idiom" in text


# --- deepened distillations (S797) ------------------------------------

def test_lifecycle_build():
    assert m.lifecycle_decision("build phase")["phase"] == "build"


def test_lifecycle_unmapped():
    assert m.lifecycle_decision("unknown")["phase"] == "unmapped"


def test_consistency_on():
    assert m.consistency_decision(True)["consistent"] is True


def test_consistency_off():
    assert m.consistency_decision(False)["consistent"] is False


def test_senior_practice_on():
    assert m.senior_practice_decision(True)["senior"] is True


def test_senior_practice_off():
    assert m.senior_practice_decision(False)["senior"] is False


# --- deepened-further distillations (S798) --------------------------

def test_phase_gate_on():
    assert m.phase_gate_decision(True)["gated"] is True


def test_phase_gate_off():
    assert m.phase_gate_decision(False)["gated"] is False


def test_workflow_encoded_on():
    assert m.workflow_encoded_decision(True)["encoded"] is True


def test_workflow_encoded_off():
    assert m.workflow_encoded_decision(False)["encoded"] is False


def test_quality_signal_set():
    result = m.quality_signal_decision("tests")
    assert result["signal"] == "tests"


def test_quality_signal_none():
    assert m.quality_signal_decision("")["signal"] == "none"


# --- deepened-further round 2 distillations (S799) -----------------

def test_spec_first_on():
    assert m.spec_first_decision(True)["spec_first"] is True


def test_spec_first_off():
    assert m.spec_first_decision(False)["spec_first"] is False


def test_slash_command_on():
    assert m.slash_command_decision(True)["commands"] is True


def test_slash_command_off():
    assert m.slash_command_decision(False)["commands"] is False


def test_gate_check_on():
    assert m.gate_check_decision(True)["checked"] is True


def test_gate_check_off():
    assert m.gate_check_decision(False)["checked"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_plan_atomicity():
    assert m.plan_atomicity_decision(True)["atomic"] is True


def test_build_incremental():
    assert m.build_incremental_decision(True)["incremental"] is True


def test_review_merge():
    assert m.review_merge_decision(True)["reviewed"] is True


def test_review_merge_off():
    assert m.review_merge_decision(False)["reviewed"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_agent_target_decision():
    result = m.agent_target_decision("sample")
    assert result["target"] == "sample"
    assert "reason" in result

def test_agent_target_decision_default():
    result = m.agent_target_decision("unknown_xyz")
    assert result["target"] == "unknown_xyz"
    assert "reason" in result

def test_install_scope_decision():
    result = m.install_scope_decision("sample")
    assert result["scope"] == "sample"
    assert "reason" in result

def test_install_scope_decision_default():
    result = m.install_scope_decision("unknown_xyz")
    assert result["scope"] == "unknown_xyz"
    assert "reason" in result

def test_marketplace_decision():
    assert m.marketplace_decision(True)["marketplace"] is True

def test_marketplace_decision_off():
    assert m.marketplace_decision(False)["marketplace"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_skill_collection_decision():
    assert m.skill_collection_decision(True)["bundled"] is True

def test_skill_collection_decision_off():
    assert m.skill_collection_decision(False)["bundled"] is False

def test_cursor_rules_decision():
    assert m.cursor_rules_decision(True)["ruled"] is True

def test_cursor_rules_decision_off():
    assert m.cursor_rules_decision(False)["ruled"] is False

def test_antigravity_decision():
    assert m.antigravity_decision(True)["native"] is True

def test_antigravity_decision_off():
    assert m.antigravity_decision(False)["native"] is False


def test_skill_phase_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.skill_phase_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_phase_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_review_axis_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.review_axis_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.review_axis_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_lifecycle_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.lifecycle_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lifecycle_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_consistency_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.consistency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.consistency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_senior_practice_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.senior_practice_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.senior_practice_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_phase_gate_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.phase_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.phase_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workflow_encoded_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.workflow_encoded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workflow_encoded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_signal_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.quality_signal_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_signal_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_spec_first_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.spec_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.spec_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_slash_command_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.slash_command_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.slash_command_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gate_check_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.gate_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gate_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_atomicity_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.plan_atomicity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plan_atomicity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_build_incremental_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.build_incremental_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.build_incremental_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_review_merge_decision():
    import capri_runtime.addyosmani_skills_patterns as m
    r1 = m.review_merge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.review_merge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
