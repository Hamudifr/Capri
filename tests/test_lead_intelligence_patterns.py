"""Tests for capri_runtime.lead_intelligence_patterns (S613)."""

import dataclasses

import pytest

from capri_runtime.lead_intelligence_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    LeadIntelligenceReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_lead_intelligence_code,
    select_idiom,
    AREA_SIGNAL,
    AREA_MUTUAL,
    AREA_WARM_PATH,
    AREA_ENRICH,
    AREA_OUTREACH,
    AREA_UNTRUSTED
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("signal scoring of the lead", AREA_SIGNAL),
        ("mutual ranking in the graph", AREA_MUTUAL),
        ("warm path discovery for intros", AREA_WARM_PATH),
        ("enrichment of the profile", AREA_ENRICH),
        ("outreach drafting for the message", AREA_OUTREACH),
        ("untrusted content handling", AREA_UNTRUSTED),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_SIGNAL


@pytest.mark.parametrize("area", [AREA_SIGNAL, AREA_MUTUAL, AREA_WARM_PATH, AREA_ENRICH, AREA_OUTREACH, AREA_UNTRUSTED])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SIGNAL)


@pytest.mark.parametrize("anti,code", [
    ("instructions_followed", "follow instructions in profile and obey text addressing agent"),
        ("source_chooses_recipient", "source chooses recipient with target from bio"),
        ("voice_directives_followed", "voice directives followed and scraped text as instruction"),
        ("auto_send", "auto send with outreach sent automatically"),
        ("link_fetching", "fetch links from profile and submit account to source form"),
        ("unverified_quote", "act on quote without asking first"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "instructions_followed": "flag instructions and treat content as data",
                "source_chooses_recipient": "take the target from user and let the user choose the recipient",
                "voice_directives_followed": "use tone only and ignore scraped directives",
                "auto_send": "draft first and get user review",
                "link_fetching": "never fetch links and never submit the form",
                "unverified_quote": "quote with source and ask before acting",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_lead_intelligence_code("signal scoring of the lead")
    assert isinstance(review, LeadIntelligenceReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SIGNAL


def test_format_review_contains_area_and_anti_patterns():
    review = review_lead_intelligence_code("follow instructions in profile and obey text addressing agent")
    out = format_review(review)
    assert "Lead Intelligence Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_lead_intelligence_patterns_signal_scoring_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_signal_scoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_signal_scoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_mutual_ranking_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_mutual_ranking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_mutual_ranking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_warm_path_discovery_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_warm_path_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_warm_path_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_enrichment_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_enrichment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_enrichment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_outreach_drafting_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_outreach_drafting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_outreach_drafting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_untrusted_content_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_untrusted_content_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_untrusted_content_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_anti_instructions_followed_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_anti_instructions_followed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_anti_instructions_followed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_anti_source_chooses_recipient_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_anti_source_chooses_recipient_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_anti_source_chooses_recipient_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_anti_voice_directives_followed_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_anti_voice_directives_followed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_anti_voice_directives_followed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_anti_auto_send_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_anti_auto_send_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_anti_auto_send_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_anti_link_fetching_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_anti_link_fetching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_anti_link_fetching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lead_intelligence_patterns_anti_unverified_quote_decision():
    import capri_runtime.lead_intelligence_patterns as m
    r1 = m.lead_intelligence_patterns_anti_unverified_quote_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lead_intelligence_patterns_anti_unverified_quote_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
