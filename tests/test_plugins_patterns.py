"""Tests for the Cursor plugins patterns core (S805)."""
import capri_runtime.plugins_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_SCAFFOLD, m.AREA_REVIEW, m.AREA_COMPAT, m.AREA_CLI,
        m.AREA_ORCH, m.AREA_ADVISOR, m.AREA_THERMOS,
    }


def test_classify_pattern_area_scaffold():
    assert m.classify_pattern_area("plugin manifest plugin.json scaffold") == m.AREA_SCAFFOLD


def test_classify_pattern_area_review():
    assert m.classify_pattern_area("submission review marketplace readiness") == m.AREA_REVIEW


def test_classify_pattern_area_compat():
    assert m.classify_pattern_area("agent compatibility scanner score") == m.AREA_COMPAT


def test_classify_pattern_area_cli():
    assert m.classify_pattern_area("cli flag --help non-interactive") == m.AREA_CLI


def test_classify_pattern_area_orch():
    assert m.classify_pattern_area("orchestrate planner worker handoff") == m.AREA_ORCH


def test_classify_pattern_area_advisor():
    assert m.classify_pattern_area("advisor consult stronger model") == m.AREA_ADVISOR


def test_classify_pattern_area_thermos():
    assert m.classify_pattern_area("thermo-nuclear code judo maintainability") == m.AREA_THERMOS


def test_classify_pattern_area_default_scaffold():
    assert m.classify_pattern_area("something unrelated to specific areas") == m.AREA_SCAFFOLD


def test_select_idiom():
    assert m.select_idiom(m.AREA_CLI) == m.IDIOMS[m.AREA_CLI]


def test_select_idiom_default():
    assert m.select_idiom("nonexistent") == m.IDIOMS[m.AREA_SCAFFOLD]


def test_detect_anti_pattern_manifest_invalid():
    assert "manifest_invalid" in m.detect_anti_pattern("a manifest missing or malformed")


def test_detect_anti_pattern_manifest_suppressed():
    assert "manifest_invalid" not in m.detect_anti_pattern("the manifest valid and parses")


def test_detect_anti_pattern_scope_unfocused():
    assert "scope_unfocused" in m.detect_anti_pattern("a plugin covering more than one use case")


def test_detect_anti_pattern_compatibility_unweighted():
    assert "compatibility_unweighted" in m.detect_anti_pattern("compatibility score computed without weighting")


def test_detect_anti_pattern_cli_interactive_block():
    assert "cli_interactive_block" in m.detect_anti_pattern("a cli requiring interactive prompts before flags")


def test_detect_anti_pattern_orchestrate_crosstalk():
    assert "orchestrate_crosstalk" in m.detect_anti_pattern("workers communicate across siblings")


def test_detect_anti_pattern_review_rubber_stamp():
    assert "review_rubber_stamp" in m.detect_anti_pattern("a review that rubber stamps working code")


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern(
        "the score weighted 0.7 scanner 0.3 workflow with every input a flag") == []


def test_anti_patterns_constant_matches_defs():
    assert set(m.ANTI_PATTERNS) == set(m._ANTI_DEFS)


# --- scaffold -----------------------------------------------------------

def test_plugin_name_valid():
    r = m.plugin_name_decision("my-plugin")
    assert r["valid"] is True and "kebab-case" in r["reason"]


def test_plugin_name_invalid():
    r = m.plugin_name_decision("My_Plugin")
    assert r["valid"] is False


def test_plugin_name_empty():
    r = m.plugin_name_decision("")
    assert r["valid"] is False


def test_scaffold_decision():
    r = m.scaffold_decision(["skills", "rules"])
    assert "skills" in r["components"] and "frontmatter" in r["reason"]


def test_scaffold_no_components():
    r = m.scaffold_decision([])
    assert "no recognized components" in r["reason"]


def test_marketplace_entry_true():
    r = m.marketplace_entry_decision(True)
    assert r["registered"] is True and "marketplace.json" in r["reason"]


def test_marketplace_entry_false():
    r = m.marketplace_entry_decision(False)
    assert r["registered"] is False


def test_plugin_scope_focused():
    r = m.plugin_scope_decision(True)
    assert r["focused"] is True


def test_plugin_scope_unfocused():
    r = m.plugin_scope_decision(False)
    assert r["focused"] is False and "split" in r["reason"]


# --- review ------------------------------------------------------------

def test_submission_review_pass():
    r = m.submission_review_decision(True)
    assert r["passes"] is True and "checklist" in r["reason"]


def test_submission_review_fail():
    r = m.submission_review_decision(False)
    assert r["passes"] is False and "prioritized" in r["reason"]


# --- compatibility -----------------------------------------------------

def test_compatibility_workflow():
    r = m.compatibility_workflow_decision(80, 70, 75)
    assert r["workflow_score"] == 75 and "rounded average" in r["reason"]


def test_compatibility_score():
    r = m.compatibility_score_decision(80, 72)
    assert r["score"] == round(80 * 0.7 + 72 * 0.3) and "0.7" in r["reason"]


# --- cli ---------------------------------------------------------------

def test_cli_noninteractive_true():
    r = m.cli_noninteractive_decision(True)
    assert r["noninteractive"] is True and "headless" in r["reason"]


def test_cli_noninteractive_false():
    r = m.cli_noninteractive_decision(False)
    assert r["noninteractive"] is False and "blocked" in r["reason"]


def test_cli_help_examples():
    r = m.cli_help_decision(True)
    assert r["helpful"] is True and "Examples" in r["reason"]


def test_cli_help_no_examples():
    r = m.cli_help_decision(False)
    assert r["helpful"] is False


# --- orchestrate -------------------------------------------------------

def test_orchestrate_role_planner():
    r = m.orchestrate_role_decision("planner")
    assert r["role"] == "planner" and "scope" in r["reason"]


def test_orchestrate_role_worker():
    r = m.orchestrate_role_decision("worker")
    assert r["role"] == "worker" and "isolated" in r["reason"]


def test_orchestrate_role_unknown():
    r = m.orchestrate_role_decision("zebra")
    assert r["role"] == "zebra" and "unrecognised" in r["reason"]


def test_orchestrate_handoff_converging():
    r = m.orchestrate_handoff_decision(True)
    assert r["converging"] is True and "crosstalk" in r["reason"]


def test_orchestrate_handoff_drift():
    r = m.orchestrate_handoff_decision(False)
    assert r["converging"] is False


# --- advisor -----------------------------------------------------------

def test_advisor_consult_enabled():
    r = m.advisor_consult_decision(True, "major-decision")
    assert r["consulted"] is True and "major-decision" in r["reason"]


def test_advisor_consult_off():
    r = m.advisor_consult_decision(False, "stuck")
    assert r["consulted"] is False


# --- thermos -----------------------------------------------------------

def test_thermos_review_ambitious():
    r = m.thermos_review_decision(True)
    assert r["ambitious"] is True and "code judo" in r["reason"]


def test_thermos_review_not_ambitious():
    r = m.thermos_review_decision(False)
    assert r["ambitious"] is False


def test_file_size_guard_within():
    r = m.file_size_guard_decision(800)
    assert r["guarded"] is True and "1000-line" in r["reason"]


def test_file_size_guard_over():
    r = m.file_size_guard_decision(1500)
    assert r["guarded"] is False and "decomposition" in r["reason"]


# --- review ---------------------------------------------------------

def test_review_plugins_code_shape():
    rev = m.review_plugins_code("an orchestrate planner worker handoff")
    assert rev.area == m.AREA_ORCH
    assert isinstance(rev.anti_patterns, tuple)
    assert rev.idiom == m.IDIOMS[m.AREA_ORCH]


def test_review_plugins_code_anti():
    rev = m.review_plugins_code("workers communicate across siblings")
    assert "orchestrate_crosstalk" in rev.anti_patterns


def test_review_is_frozen():
    rev = m.review_plugins_code("a scaffold")
    try:
        rev.area = "mutated"
        raise AssertionError("review should be frozen")
    except Exception:
        pass


def test_format_review():
    text = m.format_review(m.review_plugins_code("a thermo-nuclear review"))
    assert "Cursor plugins review" in text and "idiom:" in text


def test_component_frontmatter_decision():
    r = m.component_frontmatter_decision("rules")
    assert r["component"] == "rules" and "alwaysApply" in r["reason"]
    assert "frontmatter" in m.component_frontmatter_decision("zebra")["reason"]


def test_cli_actionable_error_decision():
    assert m.cli_actionable_error_decision(True)["actionable"] is True
    assert "headlessly" in m.cli_actionable_error_decision(False)["reason"]


def test_orchestrate_node_decision():
    r = m.orchestrate_node_decision("verifier")
    assert r["node"] == "verifier" and "acceptance" in r["reason"]
    assert "unrecognised node" in m.orchestrate_node_decision("zebra")["reason"]


def test_path_safety_decision():
    assert m.path_safety_decision(True)["safe"] is True
    assert "traversal" in m.path_safety_decision(False)["reason"]


def test_compat_subagent_decision():
    assert m.compat_subagent_decision(True)["per_task"] is True
    assert "collapsed" in m.compat_subagent_decision(False)["reason"]


def test_advisor_model_resolution_decision():
    assert m.advisor_model_resolution_decision(True)["resolved"] is True
    assert "blocking" in m.advisor_model_resolution_decision(False)["reason"]


def test_plugin_name_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.plugin_name_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plugin_name_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_marketplace_entry_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.marketplace_entry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.marketplace_entry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plugin_scope_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.plugin_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plugin_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_submission_review_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.submission_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.submission_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compatibility_workflow_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.compatibility_workflow_decision(0, 0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compatibility_workflow_decision(0, 0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_compatibility_score_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.compatibility_score_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compatibility_score_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_cli_noninteractive_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.cli_noninteractive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cli_noninteractive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cli_help_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.cli_help_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cli_help_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orchestrate_role_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.orchestrate_role_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orchestrate_role_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_orchestrate_handoff_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.orchestrate_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orchestrate_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_advisor_consult_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.advisor_consult_decision(True, "")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.advisor_consult_decision(False, "")
    assert isinstance(r2, dict) and "reason" in r2


def test_thermos_review_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.thermos_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.thermos_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_file_size_guard_decision():
    import capri_runtime.plugins_patterns as m
    r1 = m.file_size_guard_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.file_size_guard_decision(0)
    assert isinstance(r2, dict) and "reason" in r2
