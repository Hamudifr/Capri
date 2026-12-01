"""Tests for capri_runtime.deployment_strategy (S336)."""
import pytest

from capri_runtime.deployment_strategy import (
    BLUE_GREEN, CANARY, ROLLING, DeploymentStrategyError, rollback_mode,
    select_strategy,
)


# --- rollback modes ---------------------------------------------------

def test_rollback_rolling():
    assert "progressive" in rollback_mode(ROLLING)


def test_rollback_blue_green():
    assert "instant" in rollback_mode(BLUE_GREEN)


def test_rollback_canary():
    assert "re-route" in rollback_mode(CANARY)


def test_rollback_bad_strategy():
    with pytest.raises(DeploymentStrategyError):
        rollback_mode("bogus")


# --- strategy selection ----------------------------------------------

def test_critical_is_blue_green():
    p = select_strategy(True, "low", False)
    assert p.strategy == BLUE_GREEN


def test_critical_ignores_risk_and_infra():
    p = select_strategy(True, "high", True)
    assert p.strategy == BLUE_GREEN


def test_high_risk_with_canary_is_canary():
    p = select_strategy(False, "high", True)
    assert p.strategy == CANARY


def test_high_risk_without_canary_is_blue_green():
    p = select_strategy(False, "high", False)
    assert p.strategy == BLUE_GREEN


def test_low_risk_is_rolling():
    assert select_strategy(False, "low", True).strategy == ROLLING


def test_low_risk_is_rolling_without_infra():
    assert select_strategy(False, "low", False).strategy == ROLLING


def test_medium_risk_is_rolling():
    assert select_strategy(False, "medium", True).strategy == ROLLING


# --- plan contents ----------------------------------------------------

def test_plan_rollback_mode_property():
    p = select_strategy(True, "low", False)
    assert p.rollback_mode == p.rollback


def test_plan_rationale_present():
    p = select_strategy(False, "high", True)
    assert p.rationale


def test_plan_strategy_in_set():
    for critical in (True, False):
        for risk in ("low", "medium", "high"):
            for infra in (True, False):
                p = select_strategy(critical, risk, infra)
                assert p.strategy in (ROLLING, BLUE_GREEN, CANARY)


# --- errors -----------------------------------------------------------

def test_bad_critical():
    with pytest.raises(DeploymentStrategyError):
        select_strategy("yes", "low", False)


def test_bad_risk():
    with pytest.raises(DeploymentStrategyError):
        select_strategy(False, "bogus", False)


def test_bad_traffic_splitting():
    with pytest.raises(DeploymentStrategyError):
        select_strategy(False, "low", "yes")
