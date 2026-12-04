"""Tests for the Agent Skills Standard patterns core (S787)."""
import capri_runtime.agentskills_standard_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_METADATA, m.AREA_DISCLOSURE, m.AREA_STRUCTURE,
        m.AREA_FRONTMATTER, m.AREA_RESOURCES, m.AREA_PORTABILITY,
    }


def test_classify_pattern_area_disclosure():
    assert m.classify_pattern_area("progressive disclosure stages") == m.AREA_DISCLOSURE


def test_classify_pattern_area_metadata_default():
    assert m.classify_pattern_area("what metadata a skill needs") == m.AREA_METADATA


def test_select_idiom():
    assert m.select_idiom(m.AREA_PORTABILITY) == m.IDIOMS[m.AREA_PORTABILITY]


def test_detect_anti_pattern_metadata_missing():
    hits = m.detect_anti_pattern("a skill with no metadata")
    assert "metadata_missing" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a skill with name and description")
    assert "metadata_missing" not in hits


def test_detect_anti_pattern_disclosure_violated():
    hits = m.detect_anti_pattern("a skill that loads full instructions at discovery")
    assert "disclosure_violated" in hits


def test_detect_anti_pattern_frontmatter_invalid():
    hits = m.detect_anti_pattern("skill.md with invalid frontmatter")
    assert "frontmatter_invalid" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a skill with name and description, progressive disclosure, and valid frontmatter")
    assert hits == []


def test_skill_structure_valid():
    assert m.skill_structure_decision(True, True)["valid"] is True


def test_skill_structure_no_skill_md():
    assert m.skill_structure_decision(False, True)["valid"] is False


def test_skill_structure_no_metadata():
    assert m.skill_structure_decision(True, False)["valid"] is False


def test_disclosure_stage_discovery():
    assert m.disclosure_stage_decision("discovery")["stage"] == "discovery"


def test_disclosure_stage_activation():
    assert m.disclosure_stage_decision("full instructions")["stage"] == "activation"


def test_disclosure_stage_application():
    assert m.disclosure_stage_decision("resource in use")["stage"] == "application"


def test_metadata_decision_incomplete():
    assert m.metadata_decision("x", "")["complete"] is False


def test_metadata_decision_complete():
    assert m.metadata_decision("my-skill", "does things")["complete"] is True


def test_description_quality_short():
    assert m.description_quality_decision("short")["triggers"] is False


def test_description_quality_detailed():
    assert m.description_quality_decision("a detailed description that explains when to use this skill for tasks")["triggers"] is True


def test_frontmatter_valid():
    assert m.frontmatter_decision("---\nname: x\n---\nbody")["valid"] is True


def test_frontmatter_invalid():
    assert m.frontmatter_decision("no frontmatter")["valid"] is False


def test_portability_decision():
    assert m.portability_decision(True)["portable"] is True


def test_review_and_format():
    review = m.review_agentskills_standard_code("progressive disclosure stages")
    assert review.area == m.AREA_DISCLOSURE
    text = m.format_review(review)
    assert "disclosure" in text
    assert "idiom" in text


# --- deepened distillations (S797) ------------------------------------

def test_bundled_resource_on():
    assert m.bundled_resource_decision(True)["bundled"] is True


def test_bundled_resource_off():
    assert m.bundled_resource_decision(False)["bundled"] is False


def test_instruction_on():
    assert m.instruction_decision(True)["instructed"] is True


def test_instruction_off():
    assert m.instruction_decision(False)["instructed"] is False


def test_name_present():
    assert m.name_decision("my-skill")["named"] is True


def test_name_missing():
    assert m.name_decision("")["named"] is False


# --- deepened-further distillations (S798) --------------------------

def test_disclosure_progression_on():
    assert m.disclosure_progression_decision(True)["progressed"] is True


def test_disclosure_progression_off():
    assert m.disclosure_progression_decision(False)["progressed"] is False


def test_version_control_on():
    assert m.version_control_decision(True)["versioned"] is True


def test_version_control_off():
    assert m.version_control_decision(False)["versioned"] is False


def test_activation_on():
    assert m.activation_decision(True)["activated"] is True


def test_activation_off():
    assert m.activation_decision(False)["activated"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_folder_layout_complete():
    assert m.folder_layout_decision(True, True)["layout"] == "complete"


def test_folder_layout_minimal():
    assert m.folder_layout_decision(True, False)["layout"] == "minimal"


def test_folder_layout_invalid():
    assert m.folder_layout_decision(False, False)["layout"] == "invalid"


def test_metadata_fields_complete():
    assert m.metadata_fields_decision("x", "y")["fields"] == "complete"


def test_metadata_fields_incomplete():
    assert m.metadata_fields_decision("", "")["fields"] == "incomplete"


def test_portable_expertise():
    assert m.portable_expertise_decision(True)["portable"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_discovery_stage():
    assert m.discovery_stage_decision(True)["discovered"] is True


def test_execution_stage():
    assert m.execution_stage_decision(True)["executed"] is True


def test_context_footprint():
    assert m.context_footprint_decision(True)["small_footprint"] is True


def test_context_footprint_off():
    assert m.context_footprint_decision(False)["small_footprint"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_client_support_decision():
    assert m.client_support_decision(True)["supported"] is True

def test_client_support_decision_off():
    assert m.client_support_decision(False)["supported"] is False

def test_spec_conformance_decision():
    assert m.spec_conformance_decision(True)["conformant"] is True

def test_spec_conformance_decision_off():
    assert m.spec_conformance_decision(False)["conformant"] is False

def test_progressive_budget_decision():
    result = m.progressive_budget_decision("sample")
    assert result["budget"] == "sample"
    assert "reason" in result

def test_progressive_budget_decision_default():
    result = m.progressive_budget_decision("unknown_xyz")
    assert result["budget"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_skill_adoption_decision():
    assert m.skill_adoption_decision(True)["adopted"] is True

def test_skill_adoption_decision_off():
    assert m.skill_adoption_decision(False)["adopted"] is False

def test_open_contribution_decision():
    assert m.open_contribution_decision(True)["open"] is True

def test_open_contribution_decision_off():
    assert m.open_contribution_decision(False)["open"] is False

def test_client_showcase_decision():
    assert m.client_showcase_decision(True)["showcased"] is True

def test_client_showcase_decision_off():
    assert m.client_showcase_decision(False)["showcased"] is False


def test_skill_structure_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.skill_structure_decision(True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_structure_decision(False, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_disclosure_stage_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.disclosure_stage_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.disclosure_stage_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_metadata_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.metadata_decision("", "")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metadata_decision("", "")
    assert isinstance(r2, dict) and "reason" in r2


def test_description_quality_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.description_quality_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.description_quality_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_frontmatter_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.frontmatter_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.frontmatter_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_bundled_resource_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.bundled_resource_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bundled_resource_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_instruction_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.instruction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.instruction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_name_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.name_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.name_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_disclosure_progression_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.disclosure_progression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.disclosure_progression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_version_control_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.version_control_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.version_control_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_activation_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.activation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.activation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_folder_layout_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.folder_layout_decision(True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.folder_layout_decision(False, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_metadata_fields_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.metadata_fields_decision("", "")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metadata_fields_decision("", "")
    assert isinstance(r2, dict) and "reason" in r2


def test_portable_expertise_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.portable_expertise_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.portable_expertise_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_discovery_stage_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.discovery_stage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.discovery_stage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_execution_stage_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.execution_stage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.execution_stage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_context_footprint_decision():
    import capri_runtime.agentskills_standard_patterns as m
    r1 = m.context_footprint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_footprint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
