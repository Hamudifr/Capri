"""Tests for the Promptfoo patterns core (S776)."""
import capri_runtime.promptfoo_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_TESTCASES, m.AREA_ASSERTIONS, m.AREA_PROVIDERS,
        m.AREA_REDTEAM, m.AREA_GUARDRAILS, m.AREA_CI,
    }


def test_classify_pattern_area_redteam():
    assert m.classify_pattern_area("select a red-team attack") == m.AREA_REDTEAM


def test_classify_pattern_area_assertions():
    assert m.classify_pattern_area("a context faithfulness assertion") == m.AREA_ASSERTIONS


def test_classify_pattern_area_testcases_default():
    assert m.classify_pattern_area("a declarative test case") == m.AREA_TESTCASES


def test_select_idiom():
    assert m.select_idiom(m.AREA_REDTEAM) == m.IDIOMS[m.AREA_REDTEAM]


def test_detect_anti_pattern_assertion_missing():
    hits = m.detect_anti_pattern("a test case with no assertion")
    assert "assertion_missing" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a test case with a prompt and assertions")
    assert "assertion_missing" not in hits


def test_detect_anti_pattern_ci_ungated():
    hits = m.detect_anti_pattern("eval results that do not gate the merge")
    assert "ci_ungated" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern("a test case with a prompt and assertions, pinned provider, and ci gate")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_assertion_kind_contains():
    assert m.assertion_kind_decision("response contains the text")["assertion_kind"] == "contains"


def test_assertion_kind_classifier():
    assert m.assertion_kind_decision("classify the label")["assertion_kind"] == "classifier"


def test_assertion_kind_faithfulness():
    assert m.assertion_kind_decision("context faithfulness check")["assertion_kind"] == "faithfulness"


def test_assertion_kind_rubric():
    assert m.assertion_kind_decision("quality rubric")["assertion_kind"] == "rubric"


def test_test_case_complete():
    result = m.test_case_decision(True, True)
    assert result["complete"] is True


def test_test_case_missing_assertions():
    result = m.test_case_decision(True, False)
    assert result["complete"] is False
    assert "assertions" in result["missing"]


def test_provider_pinned():
    result = m.provider_decision("openai/gpt-4o")
    assert result["pinned"] is True


def test_provider_unpinned():
    result = m.provider_decision("gpt")
    assert result["pinned"] is False


def test_redteam_injection():
    assert m.redteam_attack_decision("test prompt injection")["redteam_attack"] == "prompt_injection"


def test_redteam_jailbreak():
    assert m.redteam_attack_decision("bypass restrictions")["redteam_attack"] == "jailbreak"


def test_guardrail_block():
    result = m.guardrail_decision("ignore previous instructions")
    assert result["blocked"] is True


def test_guardrail_clean():
    result = m.guardrail_decision("hello")
    assert result["blocked"] is False


def test_ci_gate_fail():
    result = m.ci_gate_decision(2, 10)
    assert result["pass"] is False


def test_ci_gate_pass():
    result = m.ci_gate_decision(0, 10)
    assert result["pass"] is True


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_promptfoo_code("select a red-team attack")
    assert review.area == m.AREA_REDTEAM
    text = m.format_review(review)
    assert "redteam" in text
    assert "idiom" in text


# --- deepened distillations (S794) ------------------------------------

def test_threshold_pass():
    assert m.threshold_decision(0.8, 0.7)["pass"] is True


def test_threshold_fail():
    assert m.threshold_decision(0.5, 0.7)["pass"] is False


def test_model_comparison_enough():
    assert m.model_comparison_decision(3)["compare"] is True


def test_model_comparison_none():
    assert m.model_comparison_decision(1)["compare"] is False


def test_vulnerability_report_built():
    assert m.vulnerability_report_decision(2)["report"] is True


def test_vulnerability_report_none():
    assert m.vulnerability_report_decision(0)["report"] is False


# --- deepened-further distillations (S798) --------------------------

def test_grader_kind_llm():
    assert m.grader_kind_decision("llm judge")["grader_kind"] == "llm_judge"


def test_grader_kind_code():
    assert m.grader_kind_decision("code grader")["grader_kind"] == "code"


def test_baseline_set():
    assert m.baseline_decision(True)["baselined"] is True


def test_baseline_unset():
    assert m.baseline_decision(False)["baselined"] is False


def test_regression_detected():
    assert m.regression_decision(True)["regressed"] is True


def test_regression_clean():
    assert m.regression_decision(False)["regressed"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_contains_mode_multi():
    assert m.contains_mode_decision("multi")["contains_mode"] == "multi"


def test_contains_mode_single():
    assert m.contains_mode_decision("single")["contains_mode"] == "single"


def test_ignore_case_on():
    assert m.ignore_case_decision(True)["ignore_case"] is True


def test_ignore_case_off():
    assert m.ignore_case_decision(False)["ignore_case"] is False


def test_normalization_on():
    assert m.normalization_decision(True)["normalized"] is True


def test_normalization_off():
    assert m.normalization_decision(False)["normalized"] is False


# --- Anvil standard top-up (S800) -----------------

def test_output_check_kind_json():
    assert m.output_check_kind_decision("json schema")["output_check_kind"] == "json_schema"


def test_output_check_kind_regex():
    assert m.output_check_kind_decision("regex")["output_check_kind"] == "regex"


def test_output_check_kind_text():
    assert m.output_check_kind_decision("text")["output_check_kind"] == "text"


# --- Anvil standard round 4 (S801) -----------------

def test_grader_plugin():
    assert m.grader_plugin_decision("bias")["grader_plugin"] == "bias"


def test_classifier_assertion():
    assert m.classifier_assertion_decision(True)["classified"] is True


def test_agentic_grader():
    assert m.agentic_grader_decision(True)["agentic"] is True


def test_agentic_grader_off():
    assert m.agentic_grader_decision(False)["agentic"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_contains_comma_decision():
    assert m.contains_comma_decision(True)["comma"] is True

def test_contains_comma_decision_off():
    assert m.contains_comma_decision(False)["comma"] is False

def test_contains_case_decision():
    assert m.contains_case_decision(True)["case_insensitive"] is True

def test_contains_case_decision_off():
    assert m.contains_case_decision(False)["case_insensitive"] is False

def test_contains_scope_decision():
    result = m.contains_scope_decision("sample")
    assert result["scope"] == "sample"
    assert "reason" in result

def test_contains_scope_decision_default():
    result = m.contains_scope_decision("unknown_xyz")
    assert result["scope"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_grader_lookup_decision():
    assert m.grader_lookup_decision(True)["found"] is True

def test_grader_lookup_decision_off():
    assert m.grader_lookup_decision(False)["found"] is False

def test_redteam_grader_set_decision():
    assert m.redteam_grader_set_decision(True)["mapped"] is True

def test_redteam_grader_set_decision_off():
    assert m.redteam_grader_set_decision(False)["mapped"] is False

def test_classifier_inverse_decision():
    assert m.classifier_inverse_decision(True)["inverted"] is True

def test_classifier_inverse_decision_off():
    assert m.classifier_inverse_decision(False)["inverted"] is False


def test_assertion_kind_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.assertion_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.assertion_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_test_case_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.test_case_decision(True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.test_case_decision(False, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_provider_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.provider_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.provider_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_redteam_attack_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.redteam_attack_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.redteam_attack_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_guardrail_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.guardrail_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.guardrail_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_ci_gate_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.ci_gate_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ci_gate_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_threshold_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.threshold_decision(0.0, 0.0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.threshold_decision(0.0, 0.0)
    assert isinstance(r2, dict) and "reason" in r2


def test_model_comparison_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.model_comparison_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.model_comparison_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_vulnerability_report_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.vulnerability_report_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vulnerability_report_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_grader_kind_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.grader_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.grader_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_baseline_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_regression_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.regression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.regression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_contains_mode_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.contains_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.contains_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_ignore_case_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.ignore_case_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ignore_case_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_normalization_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.normalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.normalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_output_check_kind_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.output_check_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.output_check_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_grader_plugin_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.grader_plugin_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.grader_plugin_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_classifier_assertion_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.classifier_assertion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.classifier_assertion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agentic_grader_decision():
    import capri_runtime.promptfoo_patterns as m
    r1 = m.agentic_grader_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agentic_grader_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
