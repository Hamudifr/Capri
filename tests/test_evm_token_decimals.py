"""Tests for capri_runtime.evm_token_decimals (S373)."""

import dataclasses
from decimal import Decimal

import pytest

from capri_runtime.evm_token_decimals import (
    DEFAULT_DECIMALS,
    WAD_DECIMALS,
    TokenDecimalsPlan,
    format_amount,
    human_amount,
    normalize_to_wad,
    plan_decimals,
    scale_amount,
    wad_to_amount,
)


class TestNormalizeToWad:
    def test_scale_up(self):
        assert normalize_to_wad(1_000_000, 6) == 10**18

    def test_wad_unchanged(self):
        assert normalize_to_wad(5, 18) == 5

    def test_scale_down(self):
        assert normalize_to_wad(10**20, 20) == 10**18

    def test_scale_down_truncates(self):
        assert normalize_to_wad(123, 20) == 1


class TestWadToAmount:
    def test_roundtrip(self):
        wad = normalize_to_wad(1_000_000, 6)
        assert wad_to_amount(wad, 6) == 1_000_000

    def test_wad_unchanged(self):
        assert wad_to_amount(5, 18) == 5

    def test_scale_down(self):
        assert wad_to_amount(10**18, 6) == 1_000_000


class TestScaleAmount:
    def test_up(self):
        assert scale_amount(1_000_000, 6, 18) == 10**18

    def test_down(self):
        assert scale_amount(10**18, 18, 6) == 1_000_000

    def test_same(self):
        assert scale_amount(5, 18, 18) == 5


class TestHumanAmount:
    def test_exact(self):
        assert human_amount(1_000_000, 6) == Decimal("1")

    def test_fraction(self):
        assert human_amount(1500000, 6) == Decimal("1.5")

    def test_wad(self):
        assert human_amount(1, 18) == Decimal("0.000000000000000001")


class TestPlanDecimals:
    def test_runtime(self):
        p = plan_decimals(6)
        assert p.decimals == 6
        assert p.used_fallback is False

    def test_fallback(self):
        p = plan_decimals(None)
        assert p.decimals == 18
        assert p.used_fallback is True
        assert "fallback" in p.reason

    def test_custom_fallback(self):
        p = plan_decimals(None, fallback=8)
        assert p.decimals == 8


class TestFormatAmount:
    def test_clean(self):
        assert format_amount(1_000_000, 6) == "1"

    def test_fraction(self):
        assert format_amount(1500000, 6) == "1.5"

    def test_fixed_places(self):
        assert format_amount(12345678901, 8, places=4) == "123.4568"


class TestConstants:
    def test_constants(self):
        assert WAD_DECIMALS == 18
        assert DEFAULT_DECIMALS == 18


class TestFrozen:
    def test_plan_frozen(self):
        p = plan_decimals(6)
        with pytest.raises(dataclasses.FrozenInstanceError):
            p.decimals = 9
