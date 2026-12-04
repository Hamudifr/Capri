"""Tests for intent_driven_development_patterns."""

import pytest

from capri_runtime import intent_driven_development_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INSPECT, m.AREA_DEPTH, m.AREA_QUESTIONS,
        m.AREA_CRITERIA, m.AREA_RISK, m.AREA_HANDOFF,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INSPECT", "AREA_DEPTH", "AREA_QUESTIONS",
        "AREA_CRITERIA", "AREA_RISK", "AREA_HANDOFF",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Context inspection reads the repo, docs, schemas, and test infrastructure first.') == m.AREA_INSPECT
    assert m.classify_pattern_area('Depth selection chooses Quick Capture or a Full Acceptance Brief by risk profile.') == m.AREA_DEPTH
    assert m.classify_pattern_area('Minimal questions asks only questions that cannot be inferred from context.') == m.AREA_QUESTIONS
    assert m.classify_pattern_area('Observable criteria writes AC-NNN criteria with starting conditions and verifiable outcomes.') == m.AREA_CRITERIA
    assert m.classify_pattern_area('Risk review reviews risks for high-impact security data and migration changes.') == m.AREA_RISK
    assert m.classify_pattern_area('Handoff artifacts prepares verifiable handoffs with reconciled current state and evidence.') == m.AREA_HANDOFF


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INSPECT) == m.IDIOMS[m.AREA_INSPECT]
    assert m.select_idiom(m.AREA_DEPTH) == m.IDIOMS[m.AREA_DEPTH]
    assert m.select_idiom(m.AREA_QUESTIONS) == m.IDIOMS[m.AREA_QUESTIONS]
    assert m.select_idiom(m.AREA_CRITERIA) == m.IDIOMS[m.AREA_CRITERIA]
    assert m.select_idiom(m.AREA_RISK) == m.IDIOMS[m.AREA_RISK]
    assert m.select_idiom(m.AREA_HANDOFF) == m.IDIOMS[m.AREA_HANDOFF]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('specification turned into unnecessary ceremony instead of useful criteria', ['ceremony'])),
        (('acceptance criteria written that cannot be verified or tested', ['unverifiable_ac'])),
        (('questions asked whose answers can be inferred from context', ['over_asking'])),
        (('questions asked before inspecting the available context', ['skip_context'])),
        (('risk review skipped for high-impact security data or migration changes', ['no_risk_review'])),
        (('handoff prepared without reconciling the current issue state', ['stale_handoff'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.') == []


def test_review_is_frozen_dataclass():
    review = m.review_intent_driven_development_code('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.')
    assert review.area == m.classify_pattern_area('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_intent_driven_development_code('Context is inspected first, depth is chosen by risk, only non-inferable questions are asked, criteria are observable, and risks are reviewed.')
    out = m.format_review(review)
    assert "# Intent-Driven Development Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['specification turned into unnecessary ceremony instead of useful criteria', 'acceptance criteria written that cannot be verified or tested', 'questions asked whose answers can be inferred from context', 'questions asked before inspecting the available context', 'risk review skipped for high-impact security data or migration changes', 'handoff prepared without reconciling the current issue state'])
    review = m.review_intent_driven_development_code(code)
    assert set(review.anti_patterns) == {'no_risk_review', 'skip_context', 'ceremony', 'stale_handoff', 'over_asking', 'unverifiable_ac'}


# --- S756 deepening: executable distillations -------------------------------

def test_context_coverage_complete():
    result = m.context_coverage(["repo", "docs", "schemas", "test infrastructure"])
    # Every required source category is matched.
    assert result["covered_all"] is True
    assert "repo" in result["covered"]
    assert result["missing"] == []


def test_context_coverage_missing():
    result = m.context_coverage(["repo"])
    assert result["covered_all"] is False
    assert "docs" in result["missing"]
    assert "schemas" in result["missing"]


def test_depth_decision_quick_capture():
    result = m.depth_decision(["low risk", "moderate"])
    assert result["depth"] == "quick_capture"
    assert result["triggers"] == []


def test_depth_decision_full_brief():
    result = m.depth_decision(["security", "migration"])
    assert result["depth"] == "full_acceptance_brief"
    assert "security" in result["triggers"]
    assert "migration" in result["triggers"]


def test_depth_decision_handoff_trigger():
    result = m.depth_decision(["handoff"])
    assert result["depth"] == "full_acceptance_brief"
    assert "handoff" in result["triggers"]


def test_question_decision_inferable():
    result = m.question_decision("what is the schema?", inferable=True)
    assert result["ask"] is False
    assert "inferred" in result["reason"]


def test_question_decision_not_material():
    result = m.question_decision("a preference question", inferable=False, material=False)
    assert result["ask"] is False
    assert "materially" in result["reason"]


def test_question_decision_ask():
    result = m.question_decision("what is the retention policy?", inferable=False, material=True)
    assert result["ask"] is True


def test_acceptance_criterion_valid_pass():
    ac = ("AC-001: Export generates file with correct headers\n"
          "- Scenario: authenticated user, one row visible\n"
          "- Action: click Export CSV\n"
          "- Expected: browser downloads file with columns [id, name]\n"
          "- Verification: automated integration test")
    result = m.acceptance_criterion_valid(ac)
    assert result["valid"] is True
    assert result["vague"] == []
    assert result["missing"] == []


def test_acceptance_criterion_valid_vague():
    result = m.acceptance_criterion_valid("AC-001: The export works correctly and is secure.")
    assert result["valid"] is False
    assert "correctly" in result["vague"]
    assert "secure" in result["vague"]


def test_acceptance_criterion_valid_missing_parts():
    result = m.acceptance_criterion_valid("AC-001: The system behaves as expected.")
    assert result["valid"] is False
    assert "verification" in result["missing"]
    assert "scenario" in result["missing"]


def test_acceptance_criterion_valid_security_not_flagged_as_vague():
    # "security" must not be flagged as the vague term "secure".
    ac = ("AC-001: Auth is secure\n- Scenario: user logged in\n- Action: submit\n"
          "- Expected: token issued\n- Verification: security review")
    result = m.acceptance_criterion_valid(ac)
    # "secure" is still vague here, but "security" in verification is not.
    assert "security" not in result["vague"]


def test_risk_review_required():
    result = m.risk_review_required(["data", "migration"])
    assert result["required"] is True
    assert "data" in result["risk_areas"]
    assert "migration" in result["risk_areas"]


def test_risk_review_not_required():
    result = m.risk_review_required(["docs update", "typo fix"])
    assert result["required"] is False
    assert result["risk_areas"] == []


def test_handoff_reconciled_ready():
    result = m.handoff_reconciled(["phase_a", "phase_b"], ["phase_a", "phase_b"])
    assert result["ready"] is True
    assert result["unverified"] == []


def test_handoff_reconciled_unverified():
    result = m.handoff_reconciled(["phase_a", "phase_b"], ["phase_a"])
    assert result["ready"] is False
    assert result["unverified"] == ["phase_b"]
    assert "phase_a" in result["verified"]


def test_business_constraint_classify_business():
    result = m.business_constraint_classify("Users on the free tier are limited to 100 exports per month.")
    assert result["kind"] == "business_constraint"
    assert "tier" in result["keywords"]
    assert "limit" in result["keywords"]


def test_business_constraint_classify_technical():
    result = m.business_constraint_classify("The export reads rows from the users table.")
    assert result["kind"] == "technical_fact"
    assert result["keywords"] == []


# --- Anvil standard deepening (S800) -----------------

def test_context_first():
    assert m.context_first_decision(True)["inspected"] is True


def test_observable_ac():
    assert m.observable_ac_decision(True)["observable"] is True


def test_verification_method():
    assert m.verification_method_decision(True)["fits"] is True


def test_in_scope():
    assert m.in_scope_decision(True)["in_scope"] is True


def test_assumption():
    assert m.assumption_decision(True)["stated"] is True


def test_revision_marker():
    assert m.revision_marker_decision(True)["marked"] is True


def test_revision_increment():
    assert m.revision_increment_decision(True)["incremented"] is True


def test_blocker_wait():
    assert m.blocker_wait_decision(True)["blocking"] is True


def test_handoff_artifact():
    assert m.handoff_artifact_decision(True)["handoff"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_ceremony_guard():
    assert m.ceremony_guard_decision(True)["guarded"] is True


def test_unverifiable_guard():
    assert m.unverifiable_guard_decision(True)["guarded"] is True


def test_over_asking_guard():
    assert m.over_asking_guard_decision(True)["guarded"] is True


def test_over_asking_guard_off():
    assert m.over_asking_guard_decision(False)["guarded"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_skip_context_guard_decision():
    assert m.skip_context_guard_decision(True)["guarded"] is True

def test_skip_context_guard_decision_off():
    assert m.skip_context_guard_decision(False)["guarded"] is False

def test_risk_review_guard_decision():
    assert m.risk_review_guard_decision(True)["guarded"] is True

def test_risk_review_guard_decision_off():
    assert m.risk_review_guard_decision(False)["guarded"] is False

def test_stale_handoff_guard_decision():
    assert m.stale_handoff_guard_decision(True)["guarded"] is True

def test_stale_handoff_guard_decision_off():
    assert m.stale_handoff_guard_decision(False)["guarded"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_ac_priority_decision():
    assert m.ac_priority_decision(True)["prioritized"] is True

def test_ac_priority_decision_off():
    assert m.ac_priority_decision(False)["prioritized"] is False

def test_revision_redisplay_decision():
    assert m.revision_redisplay_decision(True)["redisplayed"] is True

def test_revision_redisplay_decision_off():
    assert m.revision_redisplay_decision(False)["redisplayed"] is False

def test_assumption_flag_decision():
    assert m.assumption_flag_decision(True)["flagged"] is True

def test_assumption_flag_decision_off():
    assert m.assumption_flag_decision(False)["flagged"] is False


def test_context_first_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.context_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_observable_ac_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.observable_ac_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.observable_ac_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_verification_method_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.verification_method_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.verification_method_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_in_scope_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.in_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.in_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_assumption_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.assumption_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.assumption_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_revision_marker_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.revision_marker_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.revision_marker_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_revision_increment_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.revision_increment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.revision_increment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blocker_wait_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.blocker_wait_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blocker_wait_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_handoff_artifact_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.handoff_artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.handoff_artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ceremony_guard_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.ceremony_guard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ceremony_guard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_unverifiable_guard_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.unverifiable_guard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.unverifiable_guard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_over_asking_guard_decision():
    import capri_runtime.intent_driven_development_patterns as m
    r1 = m.over_asking_guard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.over_asking_guard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
