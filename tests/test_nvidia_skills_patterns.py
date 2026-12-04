"""Tests for the NVIDIA Skills patterns core (S791)."""
import capri_runtime.nvidia_skills_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_SIGNING, m.AREA_SCANNING, m.AREA_EVALUATION,
        m.AREA_PLUGINS, m.AREA_PROVENANCE, m.AREA_CATALOG,
    }


def test_classify_pattern_area_catalog():
    assert m.classify_pattern_area("keep the catalog synced from the repos") == m.AREA_CATALOG


def test_classify_pattern_area_provenance():
    assert m.classify_pattern_area("verified provenance and trust") == m.AREA_PROVENANCE


def test_classify_pattern_area_signing_default():
    assert m.classify_pattern_area("sign the skill before shipping") == m.AREA_SIGNING


def test_select_idiom():
    assert m.select_idiom(m.AREA_PLUGINS) == m.IDIOMS[m.AREA_PLUGINS]


def test_detect_anti_pattern_signing_skipped():
    hits = m.detect_anti_pattern("a skill or plugin that ships unsigned")
    assert "signing_skipped" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a signed skill")
    assert "signing_skipped" not in hits


def test_detect_anti_pattern_scanning_skipped():
    hits = m.detect_anti_pattern("a skill or plugin that ships unscanned")
    assert "scanning_skipped" in hits


def test_detect_anti_pattern_evaluation_skipped():
    hits = m.detect_anti_pattern("a skill or plugin that ships unevaluated")
    assert "evaluation_skipped" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a signed, scanned, evaluated plugin with verified provenance and a synced catalog")
    assert hits == []


def test_verification_step_signing():
    assert m.verification_step_decision("signing")["verification_step"] == "signing"


def test_verification_step_scanning():
    assert m.verification_step_decision("scanning")["verification_step"] == "scanning"


def test_verification_step_evaluation():
    assert m.verification_step_decision("evaluation")["verification_step"] == "evaluation"


def test_signing_decision():
    assert m.signing_decision(True)["signed"] is True


def test_scanning_decision():
    assert m.scanning_decision(False)["scanned"] is False


def test_evaluation_decision():
    assert m.evaluation_decision(True)["evaluated"] is True


def test_plugin_decision():
    assert m.plugin_decision(False)["bundled"] is False


def test_provenance_decision():
    assert m.provenance_decision(True)["verified"] is True


def test_catalog_decision():
    assert m.catalog_decision(False)["synced"] is False


def test_review_and_format():
    review = m.review_nvidia_skills_code("keep the catalog synced from the repos")
    assert review.area == m.AREA_CATALOG
    text = m.format_review(review)
    assert "catalog" in text
    assert "idiom" in text


# --- deepened distillations (S797) ------------------------------------

def test_trust_on():
    assert m.trust_decision(True)["trusted"] is True


def test_trust_off():
    assert m.trust_decision(False)["trusted"] is False


def test_ship_on():
    assert m.ship_decision(True)["shipped"] is True


def test_ship_off():
    assert m.ship_decision(False)["shipped"] is False


def test_verification_gate_on():
    assert m.verification_gate_decision(True)["gated"] is True


def test_verification_gate_off():
    assert m.verification_gate_decision(False)["gated"] is False


# --- deepened-further distillations (S798) --------------------------

def test_verification_complete_on():
    assert m.verification_complete_decision(True)["complete"] is True


def test_verification_complete_off():
    assert m.verification_complete_decision(False)["complete"] is False


def test_portable_skill_on():
    assert m.portable_skill_decision(True)["portable"] is True


def test_portable_skill_off():
    assert m.portable_skill_decision(False)["portable"] is False


def test_product_scope_set():
    result = m.product_scope_decision("cuda-x")
    assert result["scope"] == "cuda-x"


def test_product_scope_unspecified():
    assert m.product_scope_decision("")["scope"] == "unspecified"


# --- deepened-further round 2 distillations (S799) -----------------

def test_plugin_bundle_on():
    assert m.plugin_bundle_decision(True)["bundled"] is True


def test_plugin_bundle_off():
    assert m.plugin_bundle_decision(False)["bundled"] is False


def test_physical_ai_on():
    assert m.physical_ai_decision(True)["physical_ai"] is True


def test_physical_ai_off():
    assert m.physical_ai_decision(False)["physical_ai"] is False


def test_governance_on():
    assert m.governance_decision(True)["governed"] is True


def test_governance_off():
    assert m.governance_decision(False)["governed"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_simulation():
    assert m.simulation_decision(True)["simulated"] is True


def test_cudax():
    assert m.cudax_decision(True)["cudax"] is True


def test_blueprint():
    assert m.blueprint_decision(True)["blueprint"] is True


def test_blueprint_off():
    assert m.blueprint_decision(False)["blueprint"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_catalog_sync_decision():
    assert m.catalog_sync_decision(True)["synced"] is True

def test_catalog_sync_decision_off():
    assert m.catalog_sync_decision(False)["synced"] is False

def test_signature_check_decision():
    assert m.signature_check_decision(True)["checked"] is True

def test_signature_check_decision_off():
    assert m.signature_check_decision(False)["checked"] is False

def test_skill_finder_decision():
    assert m.skill_finder_decision(True)["finder"] is True

def test_skill_finder_decision_off():
    assert m.skill_finder_decision(False)["finder"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_plugin_verification_decision():
    assert m.plugin_verification_decision(True)["verified"] is True

def test_plugin_verification_decision_off():
    assert m.plugin_verification_decision(False)["verified"] is False

def test_catalog_entry_decision():
    assert m.catalog_entry_decision(True)["complete"] is True

def test_catalog_entry_decision_off():
    assert m.catalog_entry_decision(False)["complete"] is False

def test_roadmap_decision():
    assert m.roadmap_decision(True)["planned"] is True

def test_roadmap_decision_off():
    assert m.roadmap_decision(False)["planned"] is False


def test_verification_step_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.verification_step_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_step_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_trust_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.trust_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.trust_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ship_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.ship_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ship_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_gate_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.verification_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_complete_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.verification_complete_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_complete_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_portable_skill_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.portable_skill_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.portable_skill_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_scope_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.product_scope_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_scope_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_plugin_bundle_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.plugin_bundle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plugin_bundle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_physical_ai_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.physical_ai_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.physical_ai_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_governance_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.governance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.governance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_simulation_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.simulation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.simulation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cudax_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.cudax_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cudax_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_decision():
    import capri_runtime.nvidia_skills_patterns as m
    r1 = m.blueprint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
