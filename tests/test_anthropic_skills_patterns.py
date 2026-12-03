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
    assert m.skill_kind_decision("creative art design") == "creative"


def test_skill_kind_document():
    assert m.skill_kind_decision("document pdf") == "document"


def test_skill_kind_technical():
    assert m.skill_kind_decision("technical mcp builder") == "technical"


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
