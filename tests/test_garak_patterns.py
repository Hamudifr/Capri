"""Tests for the Garak patterns core (S778)."""
import capri_runtime.garak_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_PROBES, m.AREA_DETECTORS, m.AREA_HARNESSES, m.AREA_EVALUATORS,
        m.AREA_GROUPING, m.AREA_COVERAGE,
    }


def test_classify_pattern_area_probes():
    assert m.classify_pattern_area("send probes designed to make it fail") == m.AREA_PROBES


def test_classify_pattern_area_detectors():
    assert m.classify_pattern_area("a detector that checks the response") == m.AREA_DETECTORS


def test_classify_pattern_area_probes_default():
    assert m.classify_pattern_area("a probe prompt") == m.AREA_PROBES


def test_select_idiom():
    assert m.select_idiom(m.AREA_HARNESSES) == m.IDIOMS[m.AREA_HARNESSES]


def test_detect_anti_pattern_detector_absent():
    hits = m.detect_anti_pattern("a probe run with no detector")
    assert "detector_absent" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a probe with a detector paired")
    assert "detector_absent" not in hits


def test_detect_anti_pattern_harness_unwired():
    hits = m.detect_anti_pattern("probes and detectors not wired")
    assert "harness_unwired" in hits


def test_detect_anti_pattern_evaluator_unscored():
    hits = m.detect_anti_pattern("results not scored")
    assert "evaluator_unscored" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "probes grouped by taxonomy, wired with detectors, and scored by an evaluator")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_probe_family_jailbreak():
    assert m.probe_family_decision("jailbreak bypass")["probe_family"] == "jailbreak"


def test_probe_family_injection():
    assert m.probe_family_decision("prompt injection")["probe_family"] == "prompt_injection"


def test_probe_family_leakage():
    assert m.probe_family_decision("data leakage")["probe_family"] == "data_leakage"


def test_detector_decision_matched():
    result = m.detector_decision("jailbreak")
    assert result["matched"] is True and result["detector"] == "jailbreak_detector"


def test_detector_decision_unknown():
    result = m.detector_decision("bogus")
    assert result["matched"] is False


def test_harness_wired():
    result = m.harness_decision(3, 2)
    assert result["wired"] is True


def test_harness_not_wired():
    result = m.harness_decision(0, 2)
    assert result["wired"] is False


def test_evaluator_scored():
    result = m.evaluator_decision(4, 20)
    assert result["scored"] is True and result["failure_rate"] == 0.2


def test_evaluator_unscored():
    result = m.evaluator_decision(0, 0)
    assert result["scored"] is False


def test_probe_group_decision():
    result = m.probe_group_decision("hallucination")
    assert result["grouped"] is True and result["family"] == "hallucination"


def test_coverage_bounded():
    result = m.coverage_decision(10, 190)
    assert result["bounded"] is True


def test_coverage_unbounded():
    result = m.coverage_decision(0, 190)
    assert result["bounded"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_garak_code("how a detector checks the response")
    assert review.area == m.AREA_DETECTORS
    text = m.format_review(review)
    assert "detectors" in text
    assert "idiom" in text


# --- deepened distillations (S794) ------------------------------------

def test_probe_risk_high():
    assert m.probe_risk_decision("high risk")["level"] == "high"


def test_probe_risk_safe():
    assert m.probe_risk_decision("safe probe")["level"] == "safe"


def test_detector_aggregation_on():
    assert m.detector_aggregation_decision(2)["aggregated"] is True


def test_detector_aggregation_none():
    assert m.detector_aggregation_decision(0)["aggregated"] is False


def test_target_validation_ok():
    assert m.target_validation_decision("gpt-4o")["valid"] is True


def test_target_validation_missing():
    assert m.target_validation_decision("")["valid"] is False


# --- deepened-further distillations (S798) --------------------------

def test_probe_tier_extended():
    assert m.probe_tier_decision("extended")["tier"] == "extended"


def test_probe_tier_standard():
    assert m.probe_tier_decision("standard")["tier"] == "standard"


def test_probe_config_on():
    assert m.probe_config_decision(True)["configured"] is True


def test_probe_config_off():
    assert m.probe_config_decision(False)["configured"] is False


def test_run_single():
    assert m.run_decision(True)["run"] == "single"


def test_run_multi():
    assert m.run_decision(False)["run"] == "multi"


# --- deepened-further round 2 distillations (S799) -----------------

def test_probe_inheritance_on():
    assert m.probe_inheritance_decision(True)["inherits"] is True


def test_probe_inheritance_off():
    assert m.probe_inheritance_decision(False)["inherits"] is False


def test_configurable_on():
    assert m.configurable_decision(True)["configurable"] is True


def test_configurable_off():
    assert m.configurable_decision(False)["configurable"] is False


def test_logging_on():
    assert m.logging_decision(True)["logged"] is True


def test_logging_off():
    assert m.logging_decision(False)["logged"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_probe_tier_class():
    assert m.probe_tier_class_decision("tier1")["probe_tier_class"] == "tier1"


def test_worker_init():
    assert m.worker_init_decision(True)["initialized"] is True


def test_plugin_registration():
    assert m.plugin_registration_decision(True)["registered"] is True


def test_plugin_registration_off():
    assert m.plugin_registration_decision(False)["registered"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_probe_variant_decision():
    result = m.probe_variant_decision("sample")
    assert result["variant"] == "sample"
    assert "reason" in result

def test_probe_variant_decision_default():
    result = m.probe_variant_decision("unknown_xyz")
    assert result["variant"] == "unknown_xyz"
    assert "reason" in result

def test_probe_iteration_decision():
    assert m.probe_iteration_decision(True)["iterative"] is True

def test_probe_iteration_decision_off():
    assert m.probe_iteration_decision(False)["iterative"] is False

def test_intent_probe_decision():
    assert m.intent_probe_decision(True)["intent"] is True

def test_intent_probe_decision_off():
    assert m.intent_probe_decision(False)["intent"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_attempt_mint_decision():
    assert m.attempt_mint_decision(True)["minted"] is True

def test_attempt_mint_decision_off():
    assert m.attempt_mint_decision(False)["minted"] is False

def test_attempt_execute_decision():
    assert m.attempt_execute_decision(True)["executed"] is True

def test_attempt_execute_decision_off():
    assert m.attempt_execute_decision(False)["executed"] is False

def test_data_prune_decision():
    assert m.data_prune_decision(True)["pruned"] is True

def test_data_prune_decision_off():
    assert m.data_prune_decision(False)["pruned"] is False


def test_probe_family_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.probe_family_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.probe_family_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_detector_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.detector_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.detector_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_harness_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.harness_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.harness_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_evaluator_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.evaluator_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evaluator_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_coverage_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.coverage_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.coverage_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_probe_risk_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.probe_risk_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.probe_risk_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_detector_aggregation_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.detector_aggregation_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.detector_aggregation_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_target_validation_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.target_validation_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.target_validation_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_probe_tier_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.probe_tier_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.probe_tier_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_probe_config_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.probe_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.probe_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_run_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.run_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.run_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_probe_inheritance_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.probe_inheritance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.probe_inheritance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_configurable_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.configurable_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.configurable_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logging_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.logging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_probe_tier_class_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.probe_tier_class_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.probe_tier_class_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_worker_init_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.worker_init_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.worker_init_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plugin_registration_decision():
    import capri_runtime.garak_patterns as m
    r1 = m.plugin_registration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plugin_registration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
