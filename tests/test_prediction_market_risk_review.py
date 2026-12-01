"""Tests for capri_runtime.prediction_market_risk_review (S352)."""
from capri_runtime.prediction_market_risk_review import (
    review_workflow,
    verdict_of,
    ReviewFinding,
    PASS,
    WARN,
    FAIL,
)

CLEAN = {
    "execution_capable": False, "trade_recommendations": False,
    "explicit_user_decisions": True, "venue_auth": False,
    "bypasses_venue_rules": False, "regulatory_ambiguity": False,
    "legal_review": True, "mixes_public_private": False, "sources_labeled": True,
    "stale_prices": False, "requests_private_keys": False, "api_keys_logged": False,
    "read_only": True, "circuit_breakers": True, "spend_limits": True,
    "dry_runs": True, "human_approval": True, "collects_portfolio": False,
    "redacts_private_sources": True, "preserves_minimal_fields": True,
}


# --- clean ----------------------------------------------------------

def test_clean_workflow_passes():
    r = review_workflow(CLEAN)
    assert r["verdict"] == PASS
    assert r["blocked_actions"] == []
    assert {f["status"] for f in r["findings"]} == {PASS}


def test_output_contract_keys():
    r = review_workflow(CLEAN)
    assert set(r.keys()) == {
        "scope", "findings", "blocked_actions", "mitigations",
        "safe_next_step", "verdict",
    }
    assert r["scope"] == "prediction-market workflow"


def test_clean_safe_next_step():
    assert review_workflow(CLEAN)["safe_next_step"].startswith("Safe to proceed")


# --- advice boundary ------------------------------------------------

def test_trade_recommendations_fail():
    r = review_workflow(dict(CLEAN, trade_recommendations=True))
    assert r["verdict"] == FAIL
    assert "trade-recommendation" in r["blocked_actions"]


def test_missing_user_decision_warns():
    r = review_workflow(dict(CLEAN, explicit_user_decisions=False))
    assert r["verdict"] == WARN


# --- venue / regulatory --------------------------------------------

def test_venue_bypass_fails():
    r = review_workflow(dict(CLEAN, bypasses_venue_rules=True))
    assert r["verdict"] == FAIL
    assert "venue-bypass" in r["blocked_actions"]


def test_regulatory_ambiguity_without_legal_review_warns():
    r = review_workflow(dict(CLEAN, regulatory_ambiguity=True, legal_review=False))
    assert r["verdict"] == WARN


def test_regulatory_ambiguity_with_legal_review_passes():
    r = review_workflow(dict(CLEAN, regulatory_ambiguity=True, legal_review=True))
    assert r["verdict"] == PASS


# --- data quality ----------------------------------------------------

def test_mixed_sources_unlabeled_warns():
    r = review_workflow(dict(CLEAN, mixes_public_private=True, sources_labeled=False))
    assert r["verdict"] == WARN


def test_mixed_sources_labeled_passes():
    r = review_workflow(dict(CLEAN, mixes_public_private=True, sources_labeled=True))
    assert r["verdict"] == PASS


def test_stale_prices_warns():
    r = review_workflow(dict(CLEAN, stale_prices=True))
    assert r["verdict"] == WARN


# --- security -------------------------------------------------------

def test_private_keys_fail_and_block_execution():
    r = review_workflow(dict(CLEAN, requests_private_keys=True))
    assert r["verdict"] == FAIL
    assert "execution" in r["blocked_actions"]


def test_api_keys_logged_fails():
    r = review_workflow(dict(CLEAN, api_keys_logged=True))
    assert r["verdict"] == FAIL
    assert "execution" in r["blocked_actions"]


def test_not_read_only_warns():
    r = review_workflow(dict(CLEAN, read_only=False))
    assert r["verdict"] == WARN


def test_execution_without_protections_fails():
    r = review_workflow(dict(CLEAN, execution_capable=True, circuit_breakers=False))
    assert r["verdict"] == FAIL
    assert "execution" in r["blocked_actions"]


def test_execution_with_protections_passes():
    r = review_workflow(dict(
        CLEAN, execution_capable=True, circuit_breakers=True,
        spend_limits=True, dry_runs=True, human_approval=True,
    ))
    assert r["verdict"] == PASS
    assert "execution" not in r["blocked_actions"]


# --- privacy --------------------------------------------------------

def test_portfolio_without_redaction_warns():
    r = review_workflow(dict(CLEAN, collects_portfolio=True, redacts_private_sources=False))
    assert r["verdict"] == WARN


def test_non_minimal_fields_warns():
    r = review_workflow(dict(CLEAN, preserves_minimal_fields=False))
    assert r["verdict"] == WARN


# --- verdict / findings ---------------------------------------------

def test_verdict_of_findings():
    assert verdict_of([ReviewFinding("d", "c", PASS, "x")]) == PASS
    assert verdict_of([ReviewFinding("d", "c", WARN, "x")]) == WARN
    assert verdict_of([ReviewFinding("d", "c", PASS, "x"),
                       ReviewFinding("d", "c", FAIL, "y")]) == FAIL


def test_fail_wins_over_warn():
    r = review_workflow(dict(CLEAN, stale_prices=True, trade_recommendations=True))
    assert r["verdict"] == FAIL


def test_warn_safe_next_step():
    r = review_workflow(dict(CLEAN, stale_prices=True))
    assert r["safe_next_step"].startswith("Proceed only after")
    assert r["mitigations"]


def test_fail_safe_next_step():
    r = review_workflow(dict(CLEAN, trade_recommendations=True))
    assert r["safe_next_step"].startswith("Do not proceed")
