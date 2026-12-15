"""Tests for the A2A patterns core (S780)."""
import capri_runtime.a2a_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_TASKS, m.AREA_MESSAGES, m.AREA_CARDS, m.AREA_CAPABILITIES,
        m.AREA_SECURITY, m.AREA_TRUST,
    }


def test_classify_pattern_area_capabilities():
    assert m.classify_pattern_area("advertise capabilities in the agent card") == m.AREA_CAPABILITIES


def test_classify_pattern_area_trust():
    assert m.classify_pattern_area("host-enforced trust and authorization") == m.AREA_TRUST


def test_classify_pattern_area_tasks_default():
    assert m.classify_pattern_area("a task lifecycle") == m.AREA_TASKS


def test_select_idiom():
    assert m.select_idiom(m.AREA_SECURITY) == m.IDIOMS[m.AREA_SECURITY]


def test_detect_anti_pattern_card_unadvertised():
    hits = m.detect_anti_pattern("an agent with no card")
    assert "card_unadvertised" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("an agent card present and advertised")
    assert "card_unadvertised" not in hits


def test_detect_anti_pattern_security_unhosted():
    hits = m.detect_anti_pattern("a connection with no security scheme")
    assert "security_unhosted" in hits


def test_detect_anti_pattern_trust_unbounded():
    hits = m.detect_anti_pattern("trusting a2a to authorize the agent")
    assert "trust_unbounded" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "an agent card present with declared capabilities and a security scheme")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_task_state_working():
    result = m.task_state_decision("working")
    assert result["state"] == "working" and result["terminal"] is False


def test_task_state_completed():
    result = m.task_state_decision("completed")
    assert result["state"] == "completed" and result["terminal"] is True


def test_task_state_unknown():
    result = m.task_state_decision("weird")
    assert result["state"] == "submitted"


def test_message_role_agent():
    assert m.message_role_decision("the agent")["message_role"] == "agent"


def test_message_role_user():
    assert m.message_role_decision("the user")["message_role"] == "user"


def test_agent_card_ok():
    assert m.agent_card_decision(True, True)["advertised"] is True


def test_agent_card_missing():
    assert m.agent_card_decision(False, True)["advertised"] is False


def test_agent_card_no_capabilities():
    assert m.agent_card_decision(True, False)["advertised"] is False


def test_capability_skill():
    result = m.capability_decision("write code")
    assert result["declared"] is True and result["kind"] == "skill"


def test_capability_streaming():
    result = m.capability_decision("streaming responses")
    assert result["kind"] == "streaming"


def test_security_scheme_ok():
    result = m.security_scheme_decision(True, "oauth2")
    assert result["secured"] is True and result["scheme"] == "oauth2"


def test_security_scheme_missing():
    assert m.security_scheme_decision(False)["secured"] is False


def test_trust_host_enforced():
    assert m.trust_decision(True)["host_enforced"] is True


def test_trust_not_enforced():
    assert m.trust_decision(False)["host_enforced"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_a2a_code("host-enforced trust and authorization")
    assert review.area == m.AREA_TRUST
    text = m.format_review(review)
    assert "trust" in text
    assert "idiom" in text


# --- deepened distillations (S795) ------------------------------------

def test_artifact_present():
    assert m.artifact_decision(True)["artifact"] is True


def test_artifact_absent():
    assert m.artifact_decision(False)["artifact"] is False


def test_streaming_mode_streaming():
    assert m.streaming_mode_decision("sse streaming")["mode"] == "streaming"


def test_streaming_mode_push():
    assert m.streaming_mode_decision("push notifications")["mode"] == "push"


def test_opacity_opaque():
    assert m.opacity_decision(False)["opaque"] is True


def test_opacity_shared():
    assert m.opacity_decision(True)["opaque"] is False


# --- deepened-further distillations (S798) --------------------------

def test_input_required_on():
    assert m.input_required_decision(True)["input_required"] is True


def test_input_required_off():
    assert m.input_required_decision(False)["input_required"] is False


def test_discovery_on():
    assert m.discovery_decision(True)["discoverable"] is True


def test_discovery_off():
    assert m.discovery_decision(False)["discoverable"] is False


def test_auth_required_on():
    assert m.auth_required_decision(True)["auth_required"] is True


def test_auth_required_off():
    assert m.auth_required_decision(False)["auth_required"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_auth_user_authenticated():
    assert m.auth_user_decision(True)["authenticated"] is True


def test_auth_user_unauthenticated():
    assert m.auth_user_decision(False)["authenticated"] is False


def test_task_working_on():
    assert m.task_working_decision(True)["working"] is True


def test_task_working_off():
    assert m.task_working_decision(False)["working"] is False


def test_task_canceled_on():
    assert m.task_canceled_decision(True)["canceled"] is True


def test_task_canceled_off():
    assert m.task_canceled_decision(False)["canceled"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_task_submitted():
    assert m.task_submitted_decision(True)["submitted"] is True


def test_task_completed():
    assert m.task_completed_decision(True)["completed"] is True


def test_task_failed():
    assert m.task_failed_decision(True)["failed"] is True


def test_task_failed_off():
    assert m.task_failed_decision(False)["failed"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_auth_status_decision():
    assert m.auth_status_decision(True)["authenticated"] is True

def test_auth_status_decision_off():
    assert m.auth_status_decision(False)["authenticated"] is False

def test_user_name_decision():
    assert m.user_name_decision(True)["named"] is True

def test_user_name_decision_off():
    assert m.user_name_decision(False)["named"] is False

def test_unauth_user_decision():
    assert m.unauth_user_decision(True)["fallback"] is True

def test_unauth_user_decision_off():
    assert m.unauth_user_decision(False)["fallback"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_task_rejected_decision():
    assert m.task_rejected_decision(True)["rejected"] is True

def test_task_rejected_decision_off():
    assert m.task_rejected_decision(False)["rejected"] is False

def test_message_part_decision():
    result = m.message_part_decision("sample")
    assert result["kind"] == "sample"
    assert "reason" in result

def test_message_part_decision_default():
    result = m.message_part_decision("unknown_xyz")
    assert result["kind"] == "unknown_xyz"
    assert "reason" in result

def test_agent_skill_decision():
    assert m.agent_skill_decision(True)["offered"] is True

def test_agent_skill_decision_off():
    assert m.agent_skill_decision(False)["offered"] is False


def test_task_state_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.task_state_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_state_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_message_role_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.message_role_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.message_role_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_card_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.agent_card_decision(True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_card_decision(False, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_capability_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.capability_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.capability_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_security_scheme_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.security_scheme_decision(True, "")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_scheme_decision(False, "")
    assert isinstance(r2, dict) and "reason" in r2


def test_trust_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.trust_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.trust_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_artifact_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_streaming_mode_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.streaming_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streaming_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_opacity_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.opacity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.opacity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_input_required_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.input_required_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.input_required_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_discovery_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_auth_required_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.auth_required_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.auth_required_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_auth_user_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.auth_user_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.auth_user_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_working_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.task_working_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_working_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_canceled_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.task_canceled_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_canceled_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_submitted_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.task_submitted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_submitted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_completed_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.task_completed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_completed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_failed_decision():
    import capri_runtime.a2a_patterns as m
    r1 = m.task_failed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_failed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
