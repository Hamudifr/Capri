"""Tests for the last30days patterns core (S808)."""
import capri_runtime.last30days_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_ROUTING, m.AREA_DISPATCH, m.AREA_OUTPUT, m.AREA_RANKING,
        m.AREA_DISCOVERY, m.AREA_SECURITY, m.AREA_BACKEND, m.AREA_GROUNDING,
    }


def test_classify_pattern_area_routing():
    assert m.classify_pattern_area("reference routing table condition required read") == m.AREA_ROUTING


def test_classify_pattern_area_dispatch():
    assert m.classify_pattern_area("dispatch fast path library feed queue") == m.AREA_DISPATCH


def test_classify_pattern_area_output():
    assert m.classify_pattern_area("output law badge footer citation synthesis") == m.AREA_OUTPUT


def test_classify_pattern_area_ranking():
    assert m.classify_pattern_area("recommendation ranking signal weight mention count") == m.AREA_RANKING


def test_classify_pattern_area_discovery():
    assert m.classify_pattern_area("discovery trending nominate judgments finalize") == m.AREA_DISCOVERY


def test_classify_pattern_area_security():
    assert m.classify_pattern_area("consent cookie credential api key trust boundary") == m.AREA_SECURITY


def test_classify_pattern_area_backend():
    assert m.classify_pattern_area("hosted backend local engine route") == m.AREA_BACKEND


def test_classify_pattern_area_grounding():
    assert m.classify_pattern_area("entity grounding head token keyless primary entity") == m.AREA_GROUNDING


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated concern") == m.AREA_ROUTING


def test_select_idiom():
    assert "condition table" in m.select_idiom(m.AREA_ROUTING).lower()
    assert m.select_idiom("unknown-area") == m.IDIOMS[m.AREA_ROUTING]


def test_detect_anti_pattern_counting():
    assert "counting_not_judging" in m.detect_anti_pattern(
        "the report is ranked by mention count with no signal weights")


def test_detect_anti_pattern_suppressed_by_guard():
    assert "counting_not_judging" not in m.detect_anti_pattern(
        "ranked by signal quality, practitioner testimony leads the pick")


def test_detect_anti_pattern_citation():
    assert "citation_dropped" in m.detect_anti_pattern(
        "the inline citation omitted and a sources list replaces inline links")


def test_detect_anti_pattern_websearch_only():
    assert "websearch_only" in m.detect_anti_pattern(
        "produced a websearch-only report instead of running the engine")


def test_detect_anti_pattern_none():
    assert m.detect_anti_pattern("a well-routed research run with inline citations") == []


# --- executable distillations ----------------------------------------

def test_reference_routing_decision():
    assert m.reference_routing_decision(True)["routed"] is True
    assert "routing-table" in m.reference_routing_decision(True)["reason"]
    assert m.reference_routing_decision(False)["routed"] is False


def test_dispatch_fastpath_decision():
    assert m.dispatch_fastpath_decision(True)["fastpath"] is True
    assert "skip preflight" in m.dispatch_fastpath_decision(True)["reason"]
    assert m.dispatch_fastpath_decision(False)["fastpath"] is False


def test_first_run_gate_decision():
    assert m.first_run_gate_decision("1")["action"] == "proceed"
    assert m.first_run_gate_decision("REDDIT_OFFER")["action"] == "reddit_offer"
    assert m.first_run_gate_decision("FIRST_RUN_DETECTED")["action"] == "setup_wizard"
    assert "unrecognised" in m.first_run_gate_decision("bogus")["reason"]


def test_host_lane_decision():
    assert m.host_lane_decision("grok-bot")["lane"] == "grok-bot"
    assert "browser session" in m.host_lane_decision("grok-bot")["reason"]
    assert m.host_lane_decision("modal")["lane"] == "modal"
    assert m.host_lane_decision("prose")["lane"] == "prose"


def test_save_dir_resolution_decision():
    assert m.save_dir_resolution_decision(True)["saves"] is True
    assert m.save_dir_resolution_decision(False)["saves"] is True
    assert "~/Documents/Last30Days" in m.save_dir_resolution_decision(False)["reason"]
    assert m.save_dir_resolution_decision(True, empty=True)["saves"] is False


def test_output_law_decision():
    assert m.output_law_decision(True)["compliant"] is True
    assert "badge" in m.output_law_decision(True)["reason"]
    assert m.output_law_decision(False)["compliant"] is False


def test_citation_inline_decision():
    assert m.citation_inline_decision(True)["inline"] is True
    assert "inline" in m.citation_inline_decision(True)["reason"]
    assert m.citation_inline_decision(False)["inline"] is False


def test_nothing_solid_floor_decision():
    assert m.nothing_solid_floor_decision(True)["solid"] is True
    assert m.nothing_solid_floor_decision(False)["solid"] is False
    assert "empty result" in m.nothing_solid_floor_decision(False)["reason"]


def test_query_type_decision():
    assert m.query_type_decision("COMPARISON")["query_type"] == "COMPARISON"
    assert m.query_type_decision("news")["query_type"] == "NEWS"
    assert "fall back" in m.query_type_decision("zebra")["reason"]


def test_signal_weight_decision():
    assert m.signal_weight_decision("practitioner_testimony")["weight"] == 5
    assert m.signal_weight_decision("promotional")["weight"] == 0
    assert m.signal_weight_decision("expert defection")["signal"] == "expert_defection"
    assert m.signal_weight_decision("unknown-kind")["weight"] == 0


def test_entity_grounding_decision():
    assert m.entity_grounding_decision(True)["grounded"] is True
    assert "head-token" in m.entity_grounding_decision(True)["reason"]
    assert "demotion" in m.entity_grounding_decision(False)["reason"]


def test_discovery_protocol_decision():
    assert m.discovery_protocol_decision("nominate")["leg"] == "nominate"
    assert m.discovery_protocol_decision("judgments")["leg"] == "judgments"
    assert m.discovery_protocol_decision("finalize")["leg"] == "finalize"
    assert "unrecognised" in m.discovery_protocol_decision("bogus")["reason"]


def test_keyless_floor_decision():
    assert m.keyless_floor_decision(True)["keyless"] is True
    assert "entity grounding" in m.keyless_floor_decision(True)["reason"]
    assert m.keyless_floor_decision(False)["keyless"] is False


def test_backend_route_decision():
    assert m.backend_route_decision(True)["route"] == "hosted"
    assert m.backend_route_decision(False)["route"] == "local"


# --- review ------------------------------------------------------------

def test_review_structure():
    review = m.review_last30days_code("the entity grounding check on ranking")
    assert review.area == m.AREA_GROUNDING
    assert isinstance(review.anti_patterns, tuple)
    assert review.idiom == m.IDIOMS[m.AREA_GROUNDING]


def test_format_review():
    review = m.review_last30days_code("recommendation ranking signal weight")
    text = m.format_review(review)
    assert "pattern area: ranking" in text
    assert "recommended idiom" in text


def test_library_fastpath_decision():
    assert m.library_fastpath_decision(True)["offline"] is True
    assert "offline" in m.library_fastpath_decision(True)["reason"]
    assert m.library_fastpath_decision(False)["offline"] is False


def test_followup_route_decision():
    assert m.followup_route_decision("drill")["route"] == "drill"
    assert m.followup_route_decision("register")["route"] == "register"
    assert "re-research" in m.followup_route_decision("drill")["reason"]
    assert "unrecognised" in m.followup_route_decision("bogus")["reason"]


def test_hiring_secret_signal_decision():
    assert m.hiring_secret_signal_decision(True)["signal"] is True
    assert "out-of-character" in m.hiring_secret_signal_decision(True)["reason"]
    assert m.hiring_secret_signal_decision(False)["signal"] is False


def test_agent_mode_output_decision():
    assert m.agent_mode_output_decision(True)["structured"] is True
    assert "--emit=json" in m.agent_mode_output_decision(True)["reason"]
    assert m.agent_mode_output_decision(False)["structured"] is False


def test_save_html_gate_decision():
    assert m.save_html_gate_decision(True)["html"] is True
    assert "explicit" in m.save_html_gate_decision(True)["reason"]
    assert m.save_html_gate_decision(False)["html"] is False
    assert "unprompted" in m.save_html_gate_decision(False)["reason"]


def test_reddit_session_consent_decision():
    assert m.reddit_session_consent_decision(True)["consented"] is True
    assert "reddit.com" in m.reddit_session_consent_decision(True)["reason"]
    assert m.reddit_session_consent_decision(False)["consented"] is False
    assert "X consent" in m.reddit_session_consent_decision(False)["reason"]


def test_comparison_local_gate_decision():
    assert m.comparison_local_gate_decision(True)["local"] is True
    assert "local engine" in m.comparison_local_gate_decision(True)["reason"]
    assert m.comparison_local_gate_decision(False)["local"] is False
    assert "ask whether" in m.comparison_local_gate_decision(False)["reason"]


def test_preflight_inspector_decision():
    assert m.preflight_inspector_decision(True)["preflight"] is True
    assert "opt-in" in m.preflight_inspector_decision(True)["reason"]
    assert m.preflight_inspector_decision(False)["preflight"] is False
    assert "required first-run" in m.preflight_inspector_decision(False)["reason"]


def test_recommendations_delta_decision():
    assert m.recommendations_delta_decision(True)["delta"] is True
    assert "30-day" in m.recommendations_delta_decision(True)["reason"]
    assert m.recommendations_delta_decision(False)["delta"] is False
    assert "footer item" in m.recommendations_delta_decision(False)["reason"]


def test_synthesis_quote_decision():
    assert m.synthesis_quote_decision(True)["quoted"] is True
    assert "blockquote" in m.synthesis_quote_decision(True)["reason"]
    assert m.synthesis_quote_decision(False)["quoted"] is False
    assert "never narrate" in m.synthesis_quote_decision(False)["reason"]
