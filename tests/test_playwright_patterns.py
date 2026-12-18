"""Tests for the Playwright patterns core (S781)."""
import capri_runtime.playwright_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_INTERFACE, m.AREA_ACTIONS, m.AREA_SNAPSHOTS, m.AREA_HOSTS,
        m.AREA_ORIGINS, m.AREA_SKILLS,
    }


def test_classify_pattern_area_skills():
    assert m.classify_pattern_area("install skills for the coding agent") == m.AREA_SKILLS


def test_classify_pattern_area_hosts():
    assert m.classify_pattern_area("the host allowlist restricts the browser") == m.AREA_HOSTS


def test_classify_pattern_area_actions_default():
    assert m.classify_pattern_area("a click action") == m.AREA_ACTIONS


def test_select_idiom():
    assert m.select_idiom(m.AREA_SNAPSHOTS) == m.IDIOMS[m.AREA_SNAPSHOTS]


def test_detect_anti_pattern_snapshot_bypassed():
    hits = m.detect_anti_pattern("driving the browser from screenshots")
    assert "snapshot_bypassed" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a structured accessibility snapshot")
    assert "snapshot_bypassed" not in hits


def test_detect_anti_pattern_origin_as_boundary():
    hits = m.detect_anti_pattern("treating origins as a security boundary")
    assert "origin_as_boundary" in hits


def test_detect_anti_pattern_host_unrestricted():
    hits = m.detect_anti_pattern("a browser with no host allowlist")
    assert "host_unrestricted" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a deterministic accessibility snapshot with a host allowlist and installed skills")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_interface_coding():
    assert m.interface_decision("high-throughput coding agent")["interface"] == "cli"


def test_interface_introspection():
    assert m.interface_decision("exploratory introspection loop")["interface"] == "mcp"


def test_action_valid():
    result = m.action_decision("click")
    assert result["valid"] is True


def test_action_invalid():
    result = m.action_decision("magic")
    assert result["valid"] is False


def test_snapshot_yes():
    assert m.snapshot_decision(True)["deterministic"] is True


def test_snapshot_no():
    assert m.snapshot_decision(False)["deterministic"] is False


def test_host_allow():
    result = m.host_allow_decision("example.com", ["example.com"])
    assert result["allowed"] is True


def test_host_deny():
    result = m.host_allow_decision("evil.com", ["example.com"])
    assert result["allowed"] is False


def test_host_wildcard():
    result = m.host_allow_decision("any.com", ["*"])
    assert result["allowed"] is True


def test_origin_blocked():
    result = m.origin_boundary_decision("evil.com", True, True)
    assert result["decision"] == "blocked"


def test_origin_allowed():
    result = m.origin_boundary_decision("ok.com", True, False)
    assert result["decision"] == "allowed"


def test_origin_default():
    result = m.origin_boundary_decision("x.com", False, False)
    assert result["decision"] == "default"


def test_origin_not_boundary():
    result = m.origin_boundary_decision("ok.com", True, False)
    assert result["boundary"] is False


def test_skill_ready():
    assert m.skill_decision("claude", True)["ready"] is True


def test_skill_missing():
    assert m.skill_decision("claude", False)["ready"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_playwright_code("install skills for the coding agent")
    assert review.area == m.AREA_SKILLS
    text = m.format_review(review)
    assert "skills" in text
    assert "idiom" in text


# --- deepened distillations (S795) ------------------------------------

def test_headless_on():
    assert m.headless_decision(True)["headless"] is True


def test_headless_off():
    assert m.headless_decision(False)["headless"] is False


def test_isolation_on():
    assert m.isolation_decision(True)["isolated"] is True


def test_isolation_off():
    assert m.isolation_decision(False)["isolated"] is False


def test_permission_granted():
    assert m.permission_decision(True)["granted"] is True


def test_permission_denied():
    assert m.permission_decision(False)["granted"] is False


# --- deepened-further distillations (S798) --------------------------

def test_file_access_restricted():
    assert m.file_access_decision(True)["restricted"] is True


def test_file_access_unrestricted():
    assert m.file_access_decision(False)["restricted"] is False


def test_timeout_bounded():
    result = m.timeout_decision(60000)
    assert result["bounded"] is True and result["timeout"] == 60000


def test_timeout_default():
    result = m.timeout_decision(0)
    assert result["bounded"] is True and result["timeout"] == 30000


def test_storage_seeded():
    assert m.storage_decision(True)["seeded"] is True


def test_storage_unseeded():
    assert m.storage_decision(False)["seeded"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_cli_output_json():
    assert m.cli_output_decision(True)["json"] is True


def test_cli_output_text():
    assert m.cli_output_decision(False)["json"] is False


def test_skill_check_on():
    assert m.skill_check_decision(True)["checked"] is True


def test_skill_check_off():
    assert m.skill_check_decision(False)["checked"] is False


def test_update_check_on():
    assert m.update_check_decision(True)["checked"] is True


def test_update_check_off():
    assert m.update_check_decision(False)["checked"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_interface_mode_mcp():
    assert m.interface_mode_decision("mcp")["interface_mode"] == "mcp"


def test_interface_mode_cli():
    assert m.interface_mode_decision("cli")["interface_mode"] == "cli"


def test_skill_install():
    assert m.skill_install_decision(True)["installed"] is True


def test_install_target():
    assert m.install_target_decision("agents")["install_target"] == "agents"


def test_install_target_default():
    assert m.install_target_decision("")["install_target"] == "default"


# --- Anvil standard round 5 (S802) -------------------

def test_update_gate_decision():
    assert m.update_gate_decision(True)["gated"] is True

def test_update_gate_decision_off():
    assert m.update_gate_decision(False)["gated"] is False

def test_json_output_decision():
    assert m.json_output_decision(True)["json_mode"] is True

def test_json_output_decision_off():
    assert m.json_output_decision(False)["json_mode"] is False

def test_parse_failure_decision():
    assert m.parse_failure_decision(True)["failed"] is True

def test_parse_failure_decision_off():
    assert m.parse_failure_decision(False)["failed"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_mcp_vs_cli_decision():
    result = m.mcp_vs_cli_decision("sample")
    assert result["interface"] == "sample"
    assert "reason" in result

def test_mcp_vs_cli_decision_default():
    result = m.mcp_vs_cli_decision("unknown_xyz")
    assert result["interface"] == "unknown_xyz"
    assert "reason" in result

def test_browser_install_decision():
    assert m.browser_install_decision(True)["installed"] is True

def test_browser_install_decision_off():
    assert m.browser_install_decision(False)["installed"] is False

def test_mcp_config_decision():
    assert m.mcp_config_decision(True)["configured"] is True

def test_mcp_config_decision_off():
    assert m.mcp_config_decision(False)["configured"] is False


def test_interface_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.interface_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.interface_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_action_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.action_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.action_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_snapshot_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.snapshot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.snapshot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_host_allow_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.host_allow_decision("", None)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.host_allow_decision("", None)
    assert isinstance(r2, dict) and "reason" in r2


def test_origin_boundary_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.origin_boundary_decision("", True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.origin_boundary_decision("", True, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.skill_decision("", True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_decision("", True)
    assert isinstance(r2, dict) and "reason" in r2


def test_headless_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.headless_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.headless_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_isolation_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_permission_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.permission_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.permission_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_file_access_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.file_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.file_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_timeout_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.timeout_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.timeout_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_storage_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cli_output_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.cli_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cli_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_check_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.skill_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_update_check_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.update_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.update_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_interface_mode_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.interface_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.interface_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_install_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.skill_install_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_install_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_install_target_decision():
    import capri_runtime.playwright_patterns as m
    r1 = m.install_target_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.install_target_decision("")
    assert isinstance(r2, dict) and "reason" in r2
