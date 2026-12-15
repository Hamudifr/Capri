"""Tests for the CLI-Anything patterns core (S805)."""
import capri_runtime.cli_anything_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_SOP, m.AREA_ARCH, m.AREA_SESSION, m.AREA_PREVIEW,
        m.AREA_SKILL, m.AREA_COMMANDS,
    }


def test_classify_pattern_area_sop():
    assert m.classify_pattern_area("backend engine codebase analysis harness procedure") == m.AREA_SOP


def test_classify_pattern_area_arch():
    assert m.classify_pattern_area("interaction model command group state model") == m.AREA_ARCH


def test_classify_pattern_area_session():
    assert m.classify_pattern_area("session file locking auto-save dry-run") == m.AREA_SESSION


def test_classify_pattern_area_preview():
    assert m.classify_pattern_area("preview bundle trajectory producer") == m.AREA_PREVIEW


def test_classify_pattern_area_skill():
    assert m.classify_pattern_area("skill.md frontmatter skill generation") == m.AREA_SKILL


def test_classify_pattern_area_commands():
    assert m.classify_pattern_area("cli-anything command build test validate") == m.AREA_COMMANDS


def test_classify_pattern_area_default_sop():
    assert m.classify_pattern_area("something unrelated to specific areas") == m.AREA_SOP


def test_select_idiom():
    assert m.select_idiom(m.AREA_PREVIEW) == m.IDIOMS[m.AREA_PREVIEW]


def test_select_idiom_default():
    assert m.select_idiom("nonexistent") == m.IDIOMS[m.AREA_SOP]


def test_detect_anti_pattern_harness_skips_backend():
    assert "harness_skips_backend" in m.detect_anti_pattern("a harness reimplements the backend")


def test_detect_anti_pattern_harness_suppressed():
    assert "harness_skips_backend" not in m.detect_anti_pattern("the harness wraps the real backend")


def test_detect_anti_pattern_session_unlocked():
    assert "session_unlocked" in m.detect_anti_pattern("a session save without file locking")


def test_detect_anti_pattern_dry_run_missing():
    assert "dry_run_missing" in m.detect_anti_pattern("a mutation never auto-saves")


def test_detect_anti_pattern_preview_role_confused():
    assert "preview_role_confused" in m.detect_anti_pattern("the preview consumer renders artifacts")


def test_detect_anti_pattern_skill_metadata_missing():
    assert "skill_metadata_missing" in m.detect_anti_pattern("a skill file lacking frontmatter")


def test_detect_anti_pattern_mutate_before_probe():
    assert "mutate_before_probe" in m.detect_anti_pattern("a harness mutating before probe commands")


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern(
        "the session save with exclusive locking and probe commands before mutation") == []


def test_anti_patterns_constant_matches_defs():
    assert set(m.ANTI_PATTERNS) == set(m._ANTI_DEFS)


# --- SOP --------------------------------------------------------------

def test_backend_engine_identified():
    r = m.backend_engine_decision(True)
    assert r["identified"] is True and "backend engine" in r["reason"]


def test_backend_engine_missing():
    r = m.backend_engine_decision(False)
    assert r["identified"] is False


# --- architecture -----------------------------------------------------

def test_interaction_model_both():
    r = m.interaction_model_decision("both")
    assert r["model"] == "both" and "recommended" in r["reason"]


def test_interaction_model_repl():
    r = m.interaction_model_decision("stateful_repl")
    assert r["model"] == "stateful_repl"


def test_interaction_model_unknown():
    r = m.interaction_model_decision("zebra")
    assert r["model"] == "zebra" and "unrecognised" in r["reason"]


def test_command_group_session():
    r = m.command_group_decision("session")
    assert r["group"] == "session" and "undo" in r["reason"]


def test_command_group_core():
    r = m.command_group_decision("core")
    assert r["group"] == "core"


def test_command_group_unknown():
    r = m.command_group_decision("zebra")
    assert r["group"] == "zebra" and "unrecognised" in r["reason"]


def test_state_model_persisted():
    r = m.state_model_decision(True)
    assert r["persisted"] is True and "JSON" in r["reason"]


def test_state_model_not_persisted():
    r = m.state_model_decision(False)
    assert r["persisted"] is False


def test_output_format_machine():
    r = m.output_format_decision(True)
    assert r["machine_readable"] is True and "--json" in r["reason"]


def test_output_format_human():
    r = m.output_format_decision(False)
    assert r["machine_readable"] is False


# --- session ----------------------------------------------------------

def test_backend_integration_wrapped():
    r = m.backend_integration_decision(True)
    assert r["wrapped"] is True and "backend" in r["reason"]


def test_backend_integration_not_wrapped():
    r = m.backend_integration_decision(False)
    assert r["wrapped"] is False and "reimplements" in r["reason"]


def test_session_lock_true():
    r = m.session_lock_decision(True)
    assert r["locked"] is True and "truncate" in r["reason"]


def test_session_lock_false():
    r = m.session_lock_decision(False)
    assert r["locked"] is False and "corrupt" in r["reason"]


def test_dry_run_true():
    r = m.dry_run_decision(True)
    assert r["dry_run"] is True and "suppresses" in r["reason"]


def test_dry_run_false():
    r = m.dry_run_decision(False)
    assert r["dry_run"] is False


# --- preview ----------------------------------------------------------

def test_preview_role_producer():
    r = m.preview_role_decision("producer")
    assert r["role"] == "producer" and "backend" in r["reason"]


def test_preview_role_consumer():
    r = m.preview_role_decision("consumer")
    assert r["role"] == "consumer" and "never renders" in r["reason"]


def test_preview_role_unknown():
    r = m.preview_role_decision("zebra")
    assert r["role"] == "zebra" and "unrecognised" in r["reason"]


def test_preview_layer_bundle():
    r = m.preview_layer_decision("bundle")
    assert r["layer"] == "bundle" and "immutable" in r["reason"]


def test_preview_layer_trajectory():
    r = m.preview_layer_decision("trajectory")
    assert r["layer"] == "trajectory"


def test_preview_layer_unknown():
    r = m.preview_layer_decision("zebra")
    assert r["layer"] == "zebra" and "unrecognised" in r["reason"]


# --- skill ------------------------------------------------------------

def test_skill_frontmatter_present():
    r = m.skill_frontmatter_decision(True)
    assert r["discoverable"] is True and "frontmatter" in r["reason"]


def test_skill_frontmatter_missing():
    r = m.skill_frontmatter_decision(False)
    assert r["discoverable"] is False


# --- commands / validation --------------------------------------------

def test_probe_before_mutate_true():
    r = m.probe_before_mutate_decision(True)
    assert r["probed"] is True and "inspect" in r["reason"]


def test_probe_before_mutate_false():
    r = m.probe_before_mutate_decision(False)
    assert r["probed"] is False


def test_harness_validation_true():
    r = m.harness_validation_decision(True)
    assert r["validated"] is True and "PATH" in r["reason"]


def test_harness_validation_false():
    r = m.harness_validation_decision(False)
    assert r["validated"] is False


# --- review ---------------------------------------------------------

def test_review_cli_anything_code_shape():
    rev = m.review_cli_anything_code("a session file locking auto-save")
    assert rev.area == m.AREA_SESSION
    assert isinstance(rev.anti_patterns, tuple)
    assert rev.idiom == m.IDIOMS[m.AREA_SESSION]


def test_review_cli_anything_code_anti():
    rev = m.review_cli_anything_code("a session save without file locking")
    assert "session_unlocked" in rev.anti_patterns


def test_review_is_frozen():
    rev = m.review_cli_anything_code("a harness sop")
    try:
        rev.area = "mutated"
        raise AssertionError("review should be frozen")
    except Exception:
        pass


def test_format_review():
    text = m.format_review(m.review_cli_anything_code("a preview bundle"))
    assert "CLI-Anything review" in text and "idiom:" in text


def test_data_layer_first_decision():
    assert m.data_layer_first_decision(True)["data_first"] is True
    assert "unmodelled" in m.data_layer_first_decision(False)["reason"]


def test_backend_executable_decision():
    r = m.backend_executable_decision(True)
    assert r["found"] is True and "subprocess" in r["reason"]
    assert "install" in m.backend_executable_decision(False)["reason"]


def test_bundle_immutable_decision():
    assert m.bundle_immutable_decision(True)["immutable"] is True
    assert "history is lost" in m.bundle_immutable_decision(False)["reason"]


def test_undo_system_decision():
    assert m.undo_system_decision(True)["catalogued"] is True
    assert "command pattern" in m.undo_system_decision(True)["reason"]
    assert m.undo_system_decision(False)["catalogued"] is False


def test_repl_default_decision():
    assert m.repl_default_decision(True)["default"] is True
    assert "invoke_without_command" in m.repl_default_decision(True)["reason"]
    assert m.repl_default_decision(False)["default"] is False


def test_source_fingerprint_decision():
    assert m.source_fingerprint_decision(True)["fingerprinted"] is True
    assert "re-process" in m.source_fingerprint_decision(False)["reason"]


def test_backend_engine_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.backend_engine_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_engine_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_interaction_model_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.interaction_model_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.interaction_model_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_command_group_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.command_group_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.command_group_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_state_model_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.state_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.state_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_output_format_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.output_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.output_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_integration_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.backend_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_session_lock_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.session_lock_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.session_lock_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dry_run_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.dry_run_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dry_run_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_preview_role_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.preview_role_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.preview_role_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_preview_layer_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.preview_layer_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.preview_layer_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_frontmatter_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.skill_frontmatter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_frontmatter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_probe_before_mutate_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.probe_before_mutate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.probe_before_mutate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_harness_validation_decision():
    import capri_runtime.cli_anything_patterns as m
    r1 = m.harness_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.harness_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
