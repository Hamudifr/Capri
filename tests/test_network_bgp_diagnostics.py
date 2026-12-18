"""Tests for capri_runtime.network_bgp_diagnostics (S375)."""

import dataclasses
import re

import pytest

from capri_runtime.network_bgp_diagnostics import (
    as_path_token_regex,
    diagnose_bgp,
    format_report,
    interpret_state,
    parse_bgp_summary,
)

SAMPLE = (
    "Neighbor        V    AS     MsgRcvd MsgSent   TblVer  InQ OutQ  Up/Down  State/PfxRcvd\n"
    "10.0.0.1        4    65001  120     110      300     0   0     2w3d     150\n"
    "10.0.0.2        4    65002  0       0        0       0   0     0d1h     Active\n"
    "10.0.0.3        4    65003  80      75       250     0   0     1w0d     Idle\n"
    "10.0.0.4        4    65004  50      48       100     0   0     3d04h    0\n"
)


class TestParse:
    def test_parses_all(self):
        rows = parse_bgp_summary(SAMPLE)
        assert len(rows) == 4
        assert rows[0]["neighbor"] == "10.0.0.1"
        assert rows[0]["remote_as"] == 65001

    def test_established_with_prefixes(self):
        rows = parse_bgp_summary(SAMPLE)
        assert rows[0]["state"] == "Established"
        assert rows[0]["prefixes_received"] == 150

    def test_state_string(self):
        rows = parse_bgp_summary(SAMPLE)
        assert rows[1]["state"] == "Active"
        assert rows[1]["prefixes_received"] is None

    def test_established_zero(self):
        rows = parse_bgp_summary(SAMPLE)
        assert rows[3]["state"] == "Established"
        assert rows[3]["prefixes_received"] == 0

    def test_empty(self):
        assert parse_bgp_summary("") == []


class TestInterpretState:
    def test_established(self):
        assert "inspect policy" in interpret_state("Established", 150)

    def test_established_zero(self):
        assert "zero prefixes" in interpret_state("Established", 0)

    def test_active(self):
        assert "not completing" in interpret_state("Active", None)

    def test_idle(self):
        assert "disabled" in interpret_state("Idle", None)

    def test_unknown(self):
        assert "Unknown" in interpret_state("Bogus", None)


class TestAsPathRegex:
    def test_shape(self):
        assert as_path_token_regex(65001) == "_65001_"

    def test_token_match(self):
        rx = as_path_token_regex(65001)
        assert re.search(rx, "100_65001_200")

    def test_no_longer_asn(self):
        rx = as_path_token_regex(65001)
        assert not re.search(rx, "650011")
        assert not re.search(rx, "650010")
        assert not re.search(rx, "100_650011_200")


class TestDiagnose:
    def test_categories(self):
        diags = diagnose_bgp(parse_bgp_summary(SAMPLE))
        assert len(diags) == 4
        assert diags[0].category == "established"
        assert diags[1].category == "transport"
        assert diags[2].category == "idle"
        assert diags[3].category == "policy"

    def test_first_check_populated(self):
        diags = diagnose_bgp(parse_bgp_summary(SAMPLE))
        for d in diags:
            assert d.first_check


class TestFormatReport:
    def test_report(self):
        diags = diagnose_bgp(parse_bgp_summary(SAMPLE))
        text = format_report(diags)
        assert "Network BGP Diagnostics" in text
        assert "10.0.0.1" in text
        assert "Summary:" in text

    def test_empty_report(self):
        assert "No BGP neighbors parsed" in format_report([])


class TestFrozen:
    def test_diagnosis_frozen(self):
        diags = diagnose_bgp(parse_bgp_summary(SAMPLE))
        with pytest.raises(dataclasses.FrozenInstanceError):
            diags[0].category = "x"
