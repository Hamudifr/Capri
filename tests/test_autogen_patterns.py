"""Tests for autogen_patterns."""

import pytest

from capri_runtime import autogen_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    assert len(m.TERMINATION_TYPES) == 10
    assert len(m.SPEAKER_STRATEGIES) == 5
    for area in (
        m.AREA_TERMINATION, m.AREA_TOPOLOGY, m.AREA_HANDOFF,
        m.AREA_SPEAKER, m.AREA_TEAM, m.AREA_CONTEXT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TERMINATION", "AREA_TOPOLOGY", "AREA_HANDOFF",
        "AREA_SPEAKER", "AREA_TEAM", "AREA_CONTEXT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area("Define a composable, resetable stopping condition for the conversation.") == m.AREA_TERMINATION
    assert m.classify_pattern_area("Choose the group-chat topology for the coordination pattern.") == m.AREA_TOPOLOGY
    assert m.classify_pattern_area("Delegate control between agents via an explicit handoff.") == m.AREA_HANDOFF
    assert m.classify_pattern_area("Select the next speaker deterministically from the conversation state.") == m.AREA_SPEAKER
    assert m.classify_pattern_area("Keep team state saveable and resumable with reset before each run.") == m.AREA_TEAM
    assert m.classify_pattern_area("Bound model context with a buffered policy when the transcript grows.") == m.AREA_CONTEXT


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated request") == m.AREA_TEAM


def test_select_idiom_by_area():
    for area in (
        m.AREA_TERMINATION, m.AREA_TOPOLOGY, m.AREA_HANDOFF,
        m.AREA_SPEAKER, m.AREA_TEAM, m.AREA_CONTEXT,
    ):
        assert m.select_idiom(area) == m.IDIOMS[area]
    assert m.select_idiom("unknown") == m.IDIOMS[m.AREA_TEAM]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("running a team with no termination condition, so the conversation never ends", ["termination_missing"]),
        ("reusing a termination condition without resetting its accumulated state", ["termination_not_reset"]),
        ("handoff to a target that is not one of the participants", ["handoff_unvalidated"]),
        ("a selector with an empty candidate set, so no valid speaker exists", ["speaker_starved"]),
        ("a topology cycle with no conditional edge, so the loop never breaks", ["topology_unvalidated"]),
        ("unbounded model context with no buffering, so context grows without limit", ["context_unbounded"]),
    ],
)
def test_detect_anti_pattern_fires(text, expected):
    assert m.detect_anti_pattern(text) == expected


def test_detect_anti_pattern_guard_suppresses():
    assert m.detect_anti_pattern("termination condition set and reset before reuse") == []
    assert m.detect_anti_pattern("handoff target validated against the participants") == []


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern("the team state is saved and resumable with a reset") == []


def test_termination_type():
    assert m.termination_type("terminate after a maximum number of messages exchanged") == "max_message"
    assert m.termination_type("terminate when a specific text is mentioned") == "text_mention"
    assert m.termination_type("terminate when a handoff to a given target occurs") == "handoff"
    assert m.termination_type("terminate when a token-usage limit is reached") == "token_usage"
    assert m.termination_type("terminate when a StopMessage is received") == "stop_message"
    assert m.termination_type("terminate after a specified duration has passed") == "timeout"
    assert m.termination_type("terminate on an external signal") == "external"
    assert m.termination_type("terminate after a specific agent responds") == "source_match"
    assert m.termination_type("terminate when a specific function is executed") == "function_call"
    assert m.termination_type("terminate when a custom predicate over the messages is met") == "functional"


def test_termination_type_default():
    assert m.termination_type("some unspecified stopping rule") == "max_message"


def test_compose_termination_or():
    result = m.compose_termination(["max_message", "text_mention"], op="or")
    assert result["op"] == "or"
    assert result["conditions"] == ["max_message", "text_mention"]
    assert result["reset_required"] is True
    assert "any single" in result["combined"]


def test_compose_termination_and():
    result = m.compose_termination(["token_usage", "timeout"], op="and")
    assert result["op"] == "and"
    assert result["conditions"] == ["token_usage", "timeout"]
    assert "all conditions" in result["combined"]


def test_compose_termination_invalid_op():
    with pytest.raises(ValueError):
        m.compose_termination(["max_message"], op="xor")


def test_compose_termination_empty():
    with pytest.raises(ValueError):
        m.compose_termination([])


def test_compose_termination_normalizes_unknown():
    result = m.compose_termination(["bogus"], op="or")
    assert result["conditions"] == ["max_message"]


def test_speaker_strategy():
    assert m.speaker_strategy("agents take turns in a round-robin fashion") == "round_robin"
    assert m.speaker_strategy("the model selects the next speaker from roles and history") == "selector"
    assert m.speaker_strategy("the next speaker follows from the last handoff (swarm)") == "handoff"
    assert m.speaker_strategy("route along a directed graph with conditional edges") == "digraph"
    assert m.speaker_strategy("an orchestrator plans steps and tracks facts (magentic)") == "magentic"


def test_speaker_strategy_default():
    assert m.speaker_strategy("some unspecified coordination") == "round_robin"


def test_handoff_target_extracts():
    result = m.handoff_target("handoff to Flight_Agent")
    assert result["target"] == "flight_agent"
    assert result["valid"] is True


def test_handoff_target_validates_against_participants():
    result = m.handoff_target("handoff to Bob", participants=["Alice", "Bob"])
    assert result["valid"] is True
    assert result["target"] == "Bob"


def test_handoff_target_invalid():
    result = m.handoff_target("handoff to Charlie", participants=["Alice", "Bob"])
    assert result["valid"] is False
    assert "not one of the participants" in result["reason"]


def test_handoff_target_case_insensitive_match():
    result = m.handoff_target("transfer control to Alice", participants=["Alice", "Bob"])
    assert result["valid"] is True
    assert result["target"] == "Alice"


def test_handoff_target_no_target():
    result = m.handoff_target("a statement with no target")
    assert result["valid"] is False
    assert result["target"] == ""


def test_team_topology_clean():
    result = m.team_topology(["a", "b", "c"], [("a", "b"), ("b", "c")])
    assert result["entry"] == ["a"]
    assert result["final"] == ["c"]
    assert result["has_cycle"] is False
    assert result["valid"] is True


def test_team_topology_multiple_entries_and_finals():
    result = m.team_topology(["a", "b", "c"], [("a", "c"), ("b", "c")])
    assert sorted(result["entry"]) == ["a", "b"]
    assert result["final"] == ["c"]


def test_team_topology_cycle_invalid():
    result = m.team_topology(["a", "b"], [("a", "b"), ("b", "a")])
    assert result["has_cycle"] is True
    assert result["unconditional_cycle"] is True
    assert result["valid"] is False


def test_team_topology_no_entry_cycle():
    result = m.team_topology(["a", "b"], [("a", "b"), ("b", "a")])
    assert result["entry"] == []


def test_message_type():
    assert m.message_type("delegating control to another agent") == "handoff"
    assert m.message_type("ending the conversation now") == "stop_message"
    assert m.message_type("executed a function call") == "tool_call"
    assert m.message_type("the tool summary and result") == "tool_summary"
    assert m.message_type("structured json output") == "structured"
    assert m.message_type("attaching an image") == "multi_modal"
    assert m.message_type("a plain text reply") == "text"


def test_context_policy_unbounded():
    result = m.context_policy()
    assert result["policy"] == "unbounded"
    assert result["bounded"] is False


def test_context_policy_unbounded_zero():
    result = m.context_policy(0)
    assert result["policy"] == "unbounded"


def test_context_policy_buffered():
    result = m.context_policy(5)
    assert result["policy"] == "buffered"
    assert result["buffer_size"] == 5
    assert result["bounded"] is True


def test_review_autogen_code():
    text = "Compose termination conditions with AND/OR and always reset them before reuse."
    review = m.review_autogen_code(text)
    assert review.area == m.AREA_TERMINATION
    assert review.idiom == m.IDIOMS[m.AREA_TERMINATION]
    assert review.anti_patterns == ()


def test_review_autogen_code_detects_anti():
    text = "running a team with no termination condition, so the conversation never ends"
    review = m.review_autogen_code(text)
    assert "termination_missing" in review.anti_patterns


def test_format_review():
    review = m.AutoGenReview(
        area=m.AREA_TOPOLOGY,
        anti_patterns=("topology_unvalidated",),
        idiom=m.IDIOMS[m.AREA_TOPOLOGY],
    )
    out = m.format_review(review)
    assert "AutoGen Review" in out
    assert "area: topology" in out
    assert "topology_unvalidated" in out
    assert "idiom:" in out


def test_format_review_no_anti():
    review = m.AutoGenReview(area=m.AREA_CONTEXT, anti_patterns=(), idiom=m.IDIOMS[m.AREA_CONTEXT])
    out = m.format_review(review)
    assert "anti-patterns: none" in out


# --- S764 deepening: routing & reuse distillations -------------------------

def test_activation_group_decision_all():
    result = m.activation_group_decision([True, True, False], activation_condition="all")
    assert result["can_execute"] is False
    assert result["activation_condition"] == "all"
    assert "not all" in result["reason"]


def test_activation_group_decision_all_satisfied():
    result = m.activation_group_decision([True, True], activation_condition="all")
    assert result["can_execute"] is True


def test_activation_group_decision_any():
    result = m.activation_group_decision([True, False, False], activation_condition="any")
    assert result["can_execute"] is True
    assert "at least one" in result["reason"]


def test_activation_group_decision_any_none():
    result = m.activation_group_decision([False, False], activation_condition="any")
    assert result["can_execute"] is False


def test_activation_group_decision_empty():
    result = m.activation_group_decision([], activation_condition="all")
    assert result["can_execute"] is False
    assert "no edges" in result["reason"]


def test_activation_group_decision_invalid_condition():
    with pytest.raises(ValueError):
        m.activation_group_decision([True], activation_condition="xor")


def test_selector_fallback_within_attempts():
    result = m.selector_fallback(1, max_attempts=3)
    assert result["fallback"] is None
    assert "within" in result["reason"]


def test_selector_fallback_previous_speaker():
    result = m.selector_fallback(3, max_attempts=3, previous_speaker="Alice", participants=["Alice", "Bob"])
    assert result["fallback"] == "Alice"


def test_selector_fallback_first_participant():
    result = m.selector_fallback(3, max_attempts=3, previous_speaker=None, participants=["Alice", "Bob"])
    assert result["fallback"] == "Alice"


def test_selector_fallback_no_participants():
    result = m.selector_fallback(3, max_attempts=3, previous_speaker=None, participants=[])
    assert result["fallback"] is None
    assert "no fallback" in result["reason"]


def test_termination_reuse_unsafe():
    result = m.termination_reuse_safe(terminated=True, reset=False)
    assert result["safe"] is False
    assert "TerminatedException" in result["reason"]


def test_termination_reuse_safe_after_reset():
    result = m.termination_reuse_safe(terminated=True, reset=True)
    assert result["safe"] is True


def test_termination_reuse_not_reached():
    result = m.termination_reuse_safe(terminated=False, reset=False)
    assert result["safe"] is True


# --- Anvil standard deepening (S800) -----------------

def test_stop_message_termination():
    assert m.stop_message_termination_decision(True)["terminated"] is True


def test_handoff_target():
    assert m.handoff_target_decision("researcher")["target"] == "researcher"


def test_handoff_description():
    assert m.handoff_description_decision(True)["description"] is True


def test_handoff_message():
    assert m.handoff_message_decision(True)["message"] is True


def test_swarm_speaker():
    assert m.swarm_speaker_decision(True)["by_handoff"] is True


def test_message_type_handoff():
    assert m.message_type_decision("handoff")["message_type"] == "handoff"


def test_message_type_stop():
    assert m.message_type_decision("stop")["message_type"] == "stop"


def test_group_chat_termination():
    assert m.group_chat_termination_decision(True)["terminated"] is True


def test_handoff_tool():
    assert m.handoff_tool_decision(True)["tool"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_team_runtime():
    assert m.team_runtime_decision(True)["runtime"] is True


def test_group_chat_state():
    assert m.group_chat_state_decision(True)["stateful"] is True


def test_agent_event():
    assert m.agent_event_decision(True)["event"] is True


def test_agent_event_off():
    assert m.agent_event_decision(False)["event"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_termination_combine_decision():
    result = m.termination_combine_decision("sample")
    assert result["op"] == "sample"
    assert "reason" in result

def test_termination_combine_decision_default():
    result = m.termination_combine_decision("unknown_xyz")
    assert result["op"] == "unknown_xyz"
    assert "reason" in result

def test_max_message_decision():
    assert m.max_message_decision(3)["max_messages"] == 3

def test_handoff_tool_config_decision():
    assert m.handoff_tool_config_decision(True)["tool"] is True

def test_handoff_tool_config_decision_off():
    assert m.handoff_tool_config_decision(False)["tool"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_swarm_config_decision():
    assert m.swarm_config_decision(True)["configured"] is True

def test_swarm_config_decision_off():
    assert m.swarm_config_decision(False)["configured"] is False

def test_digraph_edge_decision():
    assert m.digraph_edge_decision(True)["directed"] is True

def test_digraph_edge_decision_off():
    assert m.digraph_edge_decision(False)["directed"] is False

def test_graph_flow_decision():
    assert m.graph_flow_decision(True)["driven"] is True

def test_graph_flow_decision_off():
    assert m.graph_flow_decision(False)["driven"] is False


def test_stop_message_termination_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.stop_message_termination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.stop_message_termination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_handoff_target_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.handoff_target_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.handoff_target_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_handoff_description_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.handoff_description_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.handoff_description_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_handoff_message_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.handoff_message_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.handoff_message_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swarm_speaker_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.swarm_speaker_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swarm_speaker_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_message_type_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.message_type_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.message_type_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_group_chat_termination_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.group_chat_termination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.group_chat_termination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_handoff_tool_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.handoff_tool_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.handoff_tool_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_team_runtime_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.team_runtime_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.team_runtime_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_group_chat_state_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.group_chat_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.group_chat_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_event_decision():
    import capri_runtime.autogen_patterns as m
    r1 = m.agent_event_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_event_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
