"""Tests for the Anthropic Skills patterns core (S788)."""
import capri_runtime.anthropic_skills_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_KINDS, m.AREA_SELF_CONTAINED, m.AREA_COMPOSITION,
        m.AREA_INSTRUCTIONS, m.AREA_RESOURCES, m.AREA_PURPOSE,
    }


def test_classify_pattern_area_composition():
    assert m.classify_pattern_area("how skills compose with other skills") == m.AREA_COMPOSITION


def test_classify_pattern_area_kinds_default():
    assert m.classify_pattern_area("the skill kind and category") == m.AREA_KINDS


def test_select_idiom():
    assert m.select_idiom(m.AREA_PURPOSE) == m.IDIOMS[m.AREA_PURPOSE]


def test_detect_anti_pattern_instructions_vague():
    hits = m.detect_anti_pattern("a skill with vague instructions")
    assert "instructions_vague" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("repeatable step-by-step instructions")
    assert "instructions_vague" not in hits


def test_detect_anti_pattern_skill_not_self_contained():
    hits = m.detect_anti_pattern("a skill that depends on external state")
    assert "skill_not_self_contained" in hits


def test_detect_anti_pattern_purpose_unclear():
    hits = m.detect_anti_pattern("a skill with unclear purpose")
    assert "purpose_unclear" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a self-contained skill with repeatable instructions, bundled resources and a clear purpose")
    assert hits == []


def test_skill_kind_creative():
    assert m.skill_kind_decision("creative art design")["skill_kind"] == "creative"


def test_skill_kind_document():
    assert m.skill_kind_decision("document pdf")["skill_kind"] == "document"


def test_skill_kind_technical():
    assert m.skill_kind_decision("technical mcp builder")["skill_kind"] == "technical"


def test_self_contained_decision():
    assert m.self_contained_decision(True)["self_contained"] is True


def test_composition_decision():
    assert m.composition_decision(True)["composes"] is True


def test_instruction_decision():
    assert m.instruction_decision(False)["repeatable"] is False


def test_resource_decision():
    assert m.resource_decision(False)["bundled"] is False


def test_purpose_decision_empty():
    assert m.purpose_decision("")["clear"] is False


def test_purpose_decision_stated():
    assert m.purpose_decision("create branded documents")["clear"] is True


def test_review_and_format():
    review = m.review_anthropic_skills_code("how skills compose with other skills")
    assert review.area == m.AREA_COMPOSITION
    text = m.format_review(review)
    assert "composition" in text
    assert "idiom" in text


# --- deepened distillations (S797) ------------------------------------

def test_trigger_on():
    assert m.trigger_decision(True)["triggered"] is True


def test_trigger_off():
    assert m.trigger_decision(False)["triggered"] is False


def test_loading_dynamic():
    assert m.loading_decision(True)["loaded"] is True


def test_loading_static():
    assert m.loading_decision(False)["loaded"] is False


def test_repeatable_steps_present():
    assert m.repeatable_step_decision(3)["reproducible"] is True


def test_repeatable_steps_none():
    assert m.repeatable_step_decision(0)["reproducible"] is False


# --- deepened-further distillations (S798) --------------------------

def test_task_alignment_on():
    assert m.task_alignment_decision(True)["aligned"] is True


def test_task_alignment_off():
    assert m.task_alignment_decision(False)["aligned"] is False


def test_guidance_on():
    assert m.guidance_decision(True)["guided"] is True


def test_guidance_off():
    assert m.guidance_decision(False)["guided"] is False


def test_asset_on():
    assert m.asset_decision(True)["assets"] is True


def test_asset_off():
    assert m.asset_decision(False)["assets"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_stop_check_on():
    assert m.stop_check_decision(True)["checked"] is True


def test_stop_check_off():
    assert m.stop_check_decision(False)["checked"] is False


def test_trigger_phrase_on():
    assert m.trigger_phrase_decision(True)["triggers"] is True


def test_trigger_phrase_off():
    assert m.trigger_phrase_decision(False)["triggers"] is False


def test_when_not_use_scoped():
    assert m.when_not_use_decision(True)["scoped"] is True


def test_when_not_use_unscoped():
    assert m.when_not_use_decision(False)["scoped"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_frontmatter_metadata():
    assert m.frontmatter_metadata_decision(True)["frontmatter"] is True


def test_dynamic_discovery():
    assert m.dynamic_discovery_decision(True)["dynamic"] is True


def test_procedural_knowledge():
    assert m.procedural_knowledge_decision(True)["procedural"] is True


def test_procedural_knowledge_off():
    assert m.procedural_knowledge_decision(False)["procedural"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_content_kind_decision():
    result = m.content_kind_decision("sample")
    assert result["kind"] == "sample"
    assert "reason" in result

def test_content_kind_decision_default():
    result = m.content_kind_decision("unknown_xyz")
    assert result["kind"] == "unknown_xyz"
    assert "reason" in result

def test_strong_match_decision():
    assert m.strong_match_decision(True)["strong"] is True

def test_strong_match_decision_off():
    assert m.strong_match_decision(False)["strong"] is False

def test_silence_decision():
    assert m.silence_decision(True)["silent"] is True

def test_silence_decision_off():
    assert m.silence_decision(False)["silent"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_answer_first_decision():
    assert m.answer_first_decision(True)["answered"] is True

def test_answer_first_decision_off():
    assert m.answer_first_decision(False)["answered"] is False

def test_brief_suggestion_decision():
    assert m.brief_suggestion_decision(True)["brief"] is True

def test_brief_suggestion_decision_off():
    assert m.brief_suggestion_decision(False)["brief"] is False

def test_resource_library_decision():
    assert m.resource_library_decision(True)["grounded"] is True

def test_resource_library_decision_off():
    assert m.resource_library_decision(False)["grounded"] is False


def test_skill_kind_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.skill_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_purpose_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.purpose_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.purpose_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_trigger_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.trigger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.trigger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_loading_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.loading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_repeatable_step_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.repeatable_step_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.repeatable_step_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_alignment_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.task_alignment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_alignment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_guidance_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.guidance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guidance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_asset_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.asset_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.asset_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_stop_check_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.stop_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.stop_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_trigger_phrase_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.trigger_phrase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.trigger_phrase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_when_not_use_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.when_not_use_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.when_not_use_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_frontmatter_metadata_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.frontmatter_metadata_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontmatter_metadata_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dynamic_discovery_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.dynamic_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dynamic_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_procedural_knowledge_decision():
    import capri_runtime.anthropic_skills_patterns as m
    r1 = m.procedural_knowledge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.procedural_knowledge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
