"""Tests for logistics_exception_management_patterns."""

import pytest

from capri_runtime import logistics_exception_management_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DELAYS, m.AREA_DAMAGE, m.AREA_ESCALATION,
        m.AREA_CARRIER, m.AREA_CLAIMS, m.AREA_DECISION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DELAYS", "AREA_DAMAGE", "AREA_ESCALATION",
        "AREA_CARRIER", "AREA_CLAIMS", "AREA_DECISION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Delay handling tracks and escalates shipment delays and transit exceptions.') == m.AREA_DELAYS
    assert m.classify_pattern_area('Damage and loss reports cargo damage, shortages, and loss with documentation.') == m.AREA_DAMAGE
    assert m.classify_pattern_area('Escalation protocols escalate exceptions through severity-based protocols.') == m.AREA_ESCALATION
    assert m.classify_pattern_area('Carrier behaviors handle carrier disputes with mode-specific behaviors.') == m.AREA_CARRIER
    assert m.classify_pattern_area('Claims procedures file claims with complete evidence and documentation.') == m.AREA_CLAIMS
    assert m.classify_pattern_area('Cost vs claim applies eat-the-cost vs fight-the-claim judgment frameworks.') == m.AREA_DECISION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DELAYS) == m.IDIOMS[m.AREA_DELAYS]
    assert m.select_idiom(m.AREA_DAMAGE) == m.IDIOMS[m.AREA_DAMAGE]
    assert m.select_idiom(m.AREA_ESCALATION) == m.IDIOMS[m.AREA_ESCALATION]
    assert m.select_idiom(m.AREA_CARRIER) == m.IDIOMS[m.AREA_CARRIER]
    assert m.select_idiom(m.AREA_CLAIMS) == m.IDIOMS[m.AREA_CLAIMS]
    assert m.select_idiom(m.AREA_DECISION) == m.IDIOMS[m.AREA_DECISION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('shipment delays not reported or escalated', ['silent_delays'])),
        (('cargo damage reported without evidence or documentation', ['undocumented_damage'])),
        (('exceptions handled without severity-based escalation', ['no_escalation'])),
        (('carrier disputes handled with generic approaches ignoring mode', ['generic_carrier'])),
        (('claims filed without complete evidence or documentation', ['weak_claims'])),
        (('cost decisions made without eat-the-cost vs fight-the-claim analysis', ['no_cost_judgment'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Freight exceptions are tracked with delay reporting, damage is documented with evidence, escalation follows severity protocols, carrier disputes use mode-specific behaviors, claims are filed with documentation, and cost decisions use eat-the-cost vs fight-the-claim analysis.') == []


def test_review_is_frozen_dataclass():
    review = m.review_logistics_exception_management_code('Freight exceptions are tracked with delay reporting, damage is documented with evidence, escalation follows severity protocols, carrier disputes use mode-specific behaviors, claims are filed with documentation, and cost decisions use eat-the-cost vs fight-the-claim analysis.')
    assert review.area == m.classify_pattern_area('Freight exceptions are tracked with delay reporting, damage is documented with evidence, escalation follows severity protocols, carrier disputes use mode-specific behaviors, claims are filed with documentation, and cost decisions use eat-the-cost vs fight-the-claim analysis.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_logistics_exception_management_code('Freight exceptions are tracked with delay reporting, damage is documented with evidence, escalation follows severity protocols, carrier disputes use mode-specific behaviors, claims are filed with documentation, and cost decisions use eat-the-cost vs fight-the-claim analysis.')
    out = m.format_review(review)
    assert "# Logistics Exception Management Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['shipment delays not reported or escalated', 'cargo damage reported without evidence or documentation', 'exceptions handled without severity-based escalation', 'carrier disputes handled with generic approaches ignoring mode', 'claims filed without complete evidence or documentation', 'cost decisions made without eat-the-cost vs fight-the-claim analysis'])
    review = m.review_logistics_exception_management_code(code)
    assert set(review.anti_patterns) == {'no_escalation', 'weak_claims', 'no_cost_judgment', 'generic_carrier', 'undocumented_damage', 'silent_delays'}


def test_logistics_exception_management_patterns_delay_handling_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_delay_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_delay_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_damage_loss_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_damage_loss_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_damage_loss_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_escalation_protocols_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_escalation_protocols_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_escalation_protocols_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_carrier_behaviors_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_carrier_behaviors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_carrier_behaviors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_claims_procedures_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_claims_procedures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_claims_procedures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_cost_vs_claim_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_cost_vs_claim_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_cost_vs_claim_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_anti_silent_delays_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_anti_silent_delays_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_anti_silent_delays_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_anti_undocumented_damage_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_anti_undocumented_damage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_anti_undocumented_damage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_anti_no_escalation_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_anti_no_escalation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_anti_no_escalation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_anti_generic_carrier_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_anti_generic_carrier_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_anti_generic_carrier_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_anti_weak_claims_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_anti_weak_claims_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_anti_weak_claims_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_logistics_exception_management_patterns_anti_no_cost_judgment_decision():
    import capri_runtime.logistics_exception_management_patterns as m
    r1 = m.logistics_exception_management_patterns_anti_no_cost_judgment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.logistics_exception_management_patterns_anti_no_cost_judgment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
