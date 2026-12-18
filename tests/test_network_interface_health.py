"""Tests for capri_runtime.network_interface_health (S374)."""

import dataclasses

import pytest

from capri_runtime.network_interface_health import (
    classify_health,
    counter_trend,
    evaluate_interfaces,
    format_report,
    parse_show_interfaces,
)

SAMPLE = """Gi0/0 is up, line protocol is up
  Full-duplex, 1000Mb/s
  0 input errors, 0 CRC
  0 output errors
Gi0/1 is up, line protocol is up
  Full-duplex, 1000Mb/s
  5 input errors, 3 CRC
  0 output errors
Gi0/2 is up, line protocol is down
  Half-duplex, 100Mb/s
  0 input errors, 0 CRC
  12 output errors
Gi0/3 is administratively down, line protocol is down
  Full-duplex, 1000Mb/s
  0 input errors, 0 CRC
  0 output errors
"""


class TestParse:
    def test_parses_all(self):
        ifaces = parse_show_interfaces(SAMPLE)
        assert len(ifaces) == 4
        assert [i["name"] for i in ifaces] == ["Gi0/0", "Gi0/1", "Gi0/2", "Gi0/3"]

    def test_fields(self):
        ifaces = parse_show_interfaces(SAMPLE)
        assert ifaces[0]["status"] == "up"
        assert ifaces[0]["protocol"] == "up"
        assert ifaces[0]["duplex"] == "Full"
        assert ifaces[0]["speed"] == "1000Mb/s"
        assert ifaces[1]["crc_errors"] == 3
        assert ifaces[1]["input_errors"] == 5
        assert ifaces[2]["protocol"] == "down"
        assert ifaces[2]["output_errors"] == 12
        assert ifaces[3]["status"] == "administratively down"

    def test_empty(self):
        assert parse_show_interfaces("") == []


class TestClassifyHealth:
    def test_ok(self):
        iface = {"status": "up", "protocol": "up", "crc_errors": 0,
                 "input_errors": 0, "output_errors": 0, "duplex": "Full"}
        assert classify_health(iface) == "ok"

    def test_crc_is_critical(self):
        iface = {"status": "up", "protocol": "up", "crc_errors": 3,
                 "input_errors": 0, "output_errors": 0, "duplex": "Full"}
        assert classify_health(iface) == "critical"

    def test_input_errors_is_critical(self):
        iface = {"status": "up", "protocol": "up", "crc_errors": 0,
                 "input_errors": 5, "output_errors": 0, "duplex": "Full"}
        assert classify_health(iface) == "critical"

    def test_protocol_down_is_critical(self):
        iface = {"status": "up", "protocol": "down", "crc_errors": 0,
                 "input_errors": 0, "output_errors": 0, "duplex": "Full"}
        assert classify_health(iface) == "critical"

    def test_output_errors_is_warning(self):
        iface = {"status": "up", "protocol": "up", "crc_errors": 0,
                 "input_errors": 0, "output_errors": 5, "duplex": "Full"}
        assert classify_health(iface) == "warning"

    def test_half_duplex_is_warning(self):
        iface = {"status": "up", "protocol": "up", "crc_errors": 0,
                 "input_errors": 0, "output_errors": 0, "duplex": "Half"}
        assert classify_health(iface) == "warning"


class TestCounterTrend:
    def test_no_change(self):
        base = {"crc_errors": 10, "input_errors": 4, "output_errors": 0}
        cur = {"crc_errors": 10, "input_errors": 4, "output_errors": 0}
        assert counter_trend(base, cur) == {"crc_errors": 0, "input_errors": 0, "output_errors": 0}

    def test_increments(self):
        base = {"crc_errors": 10, "input_errors": 4, "output_errors": 0}
        cur = {"crc_errors": 10, "input_errors": 9, "output_errors": 2}
        assert counter_trend(base, cur) == {"crc_errors": 0, "input_errors": 5, "output_errors": 2}


class TestReport:
    def test_evaluate_and_format(self):
        ifaces = parse_show_interfaces(SAMPLE)
        findings = evaluate_interfaces(ifaces)
        assert len(findings) == 4
        text = format_report(findings)
        assert "Network Interface Health" in text
        assert "Gi0/1: critical" in text
        assert "Summary: 1 ok, 0 warning, 3 critical" in text

    def test_empty_report(self):
        assert "No interfaces parsed" in format_report([])


class TestFrozen:
    def test_finding_frozen(self):
        findings = evaluate_interfaces(parse_show_interfaces(SAMPLE))
        with pytest.raises(dataclasses.FrozenInstanceError):
            findings[0].health = "ok"
