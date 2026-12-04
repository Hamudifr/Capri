"""Tests for openhands_patterns."""

import pytest

from capri_runtime import openhands_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    assert len(m.BACKEND_KINDS) == 4
    assert len(m.TRIGGER_KINDS) == 4
    assert len(m.AGENT_KINDS) == 3
    assert len(m.CONVERSATION_STATUSES) == 4
    for area in (
        m.AREA_BACKEND, m.AREA_CONVERSATION, m.AREA_AUTOMATION,
        m.AREA_AGENT, m.AREA_SANDBOX, m.AREA_PROFILE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_BACKEND", "AREA_CONVERSATION", "AREA_AUTOMATION",
        "AREA_AGENT", "AREA_SANDBOX", "AREA_PROFILE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area("Pick the backend that matches the runtime, and make selection switchable.") == m.AREA_BACKEND
    assert m.classify_pattern_area("Model the conversation lifecycle with an explicit agent type and sandbox status.") == m.AREA_CONVERSATION
    assert m.classify_pattern_area("Drive agent runs with an explicit trigger (cron or event) and an enable guard.") == m.AREA_AUTOMATION
    assert m.classify_pattern_area("Select the agent type for the task and store the choice per backend.") == m.AREA_AGENT
    assert m.classify_pattern_area("Isolate the agent in a sandbox and scope the workspace to the task.") == m.AREA_SANDBOX
    assert m.classify_pattern_area("Keep the agent/model profile and its secrets scoped per backend.") == m.AREA_PROFILE


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated request") == m.AREA_BACKEND


def test_select_idiom_by_area():
    for area in (
        m.AREA_BACKEND, m.AREA_CONVERSATION, m.AREA_AUTOMATION,
        m.AREA_AGENT, m.AREA_SANDBOX, m.AREA_PROFILE,
    ):
        assert m.select_idiom(area) == m.IDIOMS[area]
    assert m.select_idiom("unknown") == m.IDIOMS[m.AREA_BACKEND]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("running an agent without a selected backend", ["backend_unselected"]),
        ("running with host filesystem access and no sandbox scoping", ["sandbox_unscoped"]),
        ("exposing credentials outside the configured backend", ["secret_exposed"]),
        ("an automation without a trigger or an enable guard", ["automation_unguarded"]),
        ("an ACP agent without a configured command or provider", ["agent_unconfigured"]),
        ("a conversation without sandbox or workspace scoping", ["conversation_unbounded"]),
    ],
)
def test_detect_anti_pattern_fires(text, expected):
    assert m.detect_anti_pattern(text) == expected


def test_detect_anti_pattern_guard_suppresses():
    assert m.detect_anti_pattern("a backend is selected and sandbox isolation enabled") == []
    assert m.detect_anti_pattern("the automation has a trigger and an enable guard") == []


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern("the agent command is configured per backend") == []


def test_backend_kind():
    assert m.backend_kind("run the agent in a Docker container") == "docker"
    assert m.backend_kind("run the agent on hosted cloud infrastructure") == "cloud"
    assert m.backend_kind("run the agent on a dedicated virtual machine") == "vm"
    assert m.backend_kind("run the agent on your local machine") == "local"


def test_backend_kind_default():
    assert m.backend_kind("some unspecified deployment") == "local"


def test_trigger_kind():
    assert m.trigger_kind("run on a recurring schedule") == "cron"
    assert m.trigger_kind("run when a webhook is received") == "webhook"
    assert m.trigger_kind("run in response to an event") == "event"
    assert m.trigger_kind("run only when triggered manually") == "manual"


def test_trigger_kind_default():
    assert m.trigger_kind("some unspecified trigger") == "cron"


def test_agent_kind():
    assert m.agent_kind("drive claude code over json-rpc") == "acp"
    assert m.agent_kind("a planning agent that decomposes the task") == "plan"
    assert m.agent_kind("the standard agent that reasons end-to-end") == "default"


def test_conversation_status():
    assert m.conversation_status("the conversation is actively executing turns") == "running"
    assert m.conversation_status("the conversation has completed its task") == "finished"
    assert m.conversation_status("the conversation is paused but preserved") == "paused"
    assert m.conversation_status("the conversation stopped with an error") == "error"


def test_conversation_status_default():
    assert m.conversation_status("some unspecified state") == "running"


def test_sandbox_policy():
    assert m.sandbox_policy("isolate in a docker container") == "docker"
    assert m.sandbox_policy("run on a virtual machine") == "vm"
    assert m.sandbox_policy("direct host filesystem access in a trusted environment") == "host"


def test_sandbox_policy_default():
    assert m.sandbox_policy("some unspecified isolation") == "docker"


def test_automation_decision_ready_cron():
    result = m.automation_decision("cron", schedule="0 9 * * *", enabled=True)
    assert result["should_run"] is True


def test_automation_decision_ready_event():
    result = m.automation_decision("event", enabled=True)
    assert result["should_run"] is True


def test_automation_decision_disabled():
    result = m.automation_decision("cron", schedule="0 9 * * *", enabled=False)
    assert result["should_run"] is False
    assert "disabled" in result["reason"]


def test_automation_decision_no_trigger():
    result = m.automation_decision(None, enabled=True)
    assert result["should_run"] is False
    assert "no trigger" in result["reason"]


def test_automation_decision_cron_no_schedule():
    result = m.automation_decision("cron", schedule=None, enabled=True)
    assert result["should_run"] is False
    assert "schedule" in result["reason"]


def test_review_openhands_code():
    text = "Pick the backend that matches the runtime, and make backend selection explicit and switchable."
    review = m.review_openhands_code(text)
    assert review.area == m.AREA_BACKEND
    assert review.idiom == m.IDIOMS[m.AREA_BACKEND]
    assert review.anti_patterns == ()


def test_review_openhands_code_detects_anti():
    text = "running with host filesystem access and no sandbox scoping"
    review = m.review_openhands_code(text)
    assert "sandbox_unscoped" in review.anti_patterns


def test_format_review():
    review = m.OpenHandsReview(
        area=m.AREA_AUTOMATION,
        anti_patterns=("automation_unguarded",),
        idiom=m.IDIOMS[m.AREA_AUTOMATION],
    )
    out = m.format_review(review)
    assert "OpenHands Review" in out
    assert "area: automation" in out
    assert "automation_unguarded" in out
    assert "idiom:" in out


def test_format_review_no_anti():
    review = m.OpenHandsReview(area=m.AREA_SANDBOX, anti_patterns=(), idiom=m.IDIOMS[m.AREA_SANDBOX])
    out = m.format_review(review)
    assert "anti-patterns: none" in out


# --- S767 deepening: trigger, sandbox-trust & repo-ref distillations ------

def test_trigger_validation_event_ok():
    result = m.trigger_validation({"type": "event", "source": "github", "on": "push"})
    assert result["valid"] is True
    assert result["kind"] == "event"


def test_trigger_validation_event_missing():
    result = m.trigger_validation({"type": "event", "source": "github"})
    assert result["valid"] is False


def test_trigger_validation_cron_ok():
    result = m.trigger_validation({"type": "cron", "schedule": "0 * * * *"})
    assert result["valid"] is True


def test_trigger_validation_cron_missing():
    result = m.trigger_validation({"type": "cron"})
    assert result["valid"] is False


def test_trigger_validation_webhook_ok():
    result = m.trigger_validation({"type": "webhook", "url": "https://x", "secret": "s"})
    assert result["valid"] is True


def test_trigger_validation_webhook_missing():
    result = m.trigger_validation({"type": "webhook", "url": "https://x"})
    assert result["valid"] is False


def test_trigger_validation_no_type():
    result = m.trigger_validation({"source": "github"})
    assert result["valid"] is False


def test_trigger_validation_unknown():
    result = m.trigger_validation({"type": "kafka"})
    assert result["valid"] is False


def test_sandbox_trust_cloud():
    result = m.sandbox_trust_decision("cloud")
    assert result["isolated"] is True
    assert result["policy"] == "hosted-sandbox"


def test_sandbox_trust_local_docker():
    result = m.sandbox_trust_decision("local", "docker")
    assert result["isolated"] is True
    assert result["policy"] == "docker"


def test_sandbox_trust_local_host():
    result = m.sandbox_trust_decision("local")
    assert result["isolated"] is False
    assert result["policy"] == "host"


def test_repo_ref_url():
    assert m.repo_ref_valid("https://github.com/x/y")["valid"] is True


def test_repo_ref_ssh():
    assert m.repo_ref_valid("git@github.com:x/y")["valid"] is True


def test_repo_ref_bad():
    assert m.repo_ref_valid("github.com/x/y")["valid"] is False


def test_repo_ref_empty():
    assert m.repo_ref_valid("")["valid"] is False


# --- Anvil standard deepening (S800) -----------------

def test_backend_kind_cloud():
    assert m.backend_kind_decision("cloud")["backend_kind"] == "cloud"


def test_backend_kind_local():
    assert m.backend_kind_decision("local")["backend_kind"] == "local"


def test_backend_auth_cookie():
    assert m.backend_auth_decision("cookie")["backend_auth"] == "cookie"


def test_backend_auth_apikey():
    assert m.backend_auth_decision("api-key")["backend_auth"] == "api-key"


def test_backend_selection():
    assert m.backend_selection_decision(True)["selected"] is True


def test_sandbox_status():
    assert m.sandbox_status_decision("running")["status"] == "running"


def test_message_role_tool():
    assert m.message_role_decision("tool")["message_role"] == "tool"


def test_message_content_image():
    assert m.message_content_decision("image png")["message_content"] == "image"


def test_agent_server():
    assert m.agent_server_decision(True)["server"] is True


def test_automation_backend():
    assert m.automation_backend_decision(True)["automation"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_conversation_trigger():
    assert m.conversation_trigger_decision("schedule")["conversation_trigger"] == "schedule"


def test_execution_status():
    assert m.execution_status_decision("running")["status"] == "running"


def test_execution_status_empty():
    assert m.execution_status_decision("")["status"] == "unknown"


def test_plugin_conversation():
    assert m.plugin_conversation_decision(True)["plugin"] is True


# --- Anvil standard round 5 (S802) -------------------

def test_backend_resolution_decision():
    assert m.backend_resolution_decision(True)["resolved"] is True

def test_backend_resolution_decision_off():
    assert m.backend_resolution_decision(False)["resolved"] is False

def test_acp_provider_decision():
    result = m.acp_provider_decision("sample")
    assert result["provider"] == "sample"
    assert "reason" in result

def test_acp_provider_decision_default():
    result = m.acp_provider_decision("unknown_xyz")
    assert result["provider"] == "unknown_xyz"
    assert "reason" in result

def test_webhook_trigger_decision():
    assert m.webhook_trigger_decision(True)["webhook"] is True

def test_webhook_trigger_decision_off():
    assert m.webhook_trigger_decision(False)["webhook"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_plugin_spec_decision():
    assert m.plugin_spec_decision(True)["specified"] is True

def test_plugin_spec_decision_off():
    assert m.plugin_spec_decision(False)["specified"] is False

def test_hook_matcher_decision():
    assert m.hook_matcher_decision(True)["matched"] is True

def test_hook_matcher_decision_off():
    assert m.hook_matcher_decision(False)["matched"] is False

def test_runtime_metrics_decision():
    assert m.runtime_metrics_decision(True)["snapshotted"] is True

def test_runtime_metrics_decision_off():
    assert m.runtime_metrics_decision(False)["snapshotted"] is False


def test_automation_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.automation_decision(None, None, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_decision(None, None, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_kind_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.backend_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_auth_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.backend_auth_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_auth_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_backend_selection_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.backend_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.backend_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sandbox_status_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.sandbox_status_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sandbox_status_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_message_role_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.message_role_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.message_role_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_message_content_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.message_content_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.message_content_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_server_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.agent_server_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_server_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_automation_backend_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.automation_backend_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.automation_backend_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_conversation_trigger_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.conversation_trigger_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conversation_trigger_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_execution_status_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.execution_status_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.execution_status_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_plugin_conversation_decision():
    import capri_runtime.openhands_patterns as m
    r1 = m.plugin_conversation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.plugin_conversation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
