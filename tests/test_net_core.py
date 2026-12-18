"""Tests for S36 — networking fundamentals (capri_runtime.net_core)."""

from __future__ import annotations

import unittest

from capri_runtime.net_core import (
    NetworkError,
    NetAddress,
    COMMON_PORTS,
    TCP_FLAGS,
    TCP_STATES,
    cidr_broadcast_address,
    cidr_contains,
    cidr_host_count,
    cidr_network_address,
    decode_tcp_flags,
    format_ipv4,
    ip_class,
    is_loopback_ip,
    is_multicast_ip,
    is_private_ip,
    parse_cidr,
    parse_ipv4,
    parse_ipv6,
    port_class,
    protocol_characteristics,
    service_for_port,
    tcp_state_transition,
)


class TestIPv4Parsing(unittest.TestCase):
    def test_parse_and_format_roundtrip(self) -> None:
        for addr in ("0.0.0.0", "10.0.0.1", "192.168.1.255", "255.255.255.255"):
            self.assertEqual(format_ipv4(parse_ipv4(addr)), addr)

    def test_parse_invalid_rejected(self) -> None:
        for bad in ("256.1.1.1", "1.2.3", "a.b.c.d", "1.2.3.4.5", ""):
            with self.assertRaises(NetworkError):
                parse_ipv4(bad)

    def test_format_out_of_range(self) -> None:
        with self.assertRaises(NetworkError):
            format_ipv4(0x1_0000_0000)


class TestIPv6Parsing(unittest.TestCase):
    def test_full_address(self) -> None:
        groups = parse_ipv6("2001:0db8:0000:0000:0000:0000:0000:0001")
        self.assertEqual(len(groups), 8)
        self.assertEqual(groups[0], 0x2001)
        self.assertEqual(groups[-1], 1)

    def test_compression(self) -> None:
        groups = parse_ipv6("::1")
        self.assertEqual(groups, (0, 0, 0, 0, 0, 0, 0, 1))
        groups = parse_ipv6("2001:db8::1")
        self.assertEqual(len(groups), 8)
        self.assertEqual(groups[0], 0x2001)
        self.assertEqual(groups[-1], 1)

    def test_invalid_rejected(self) -> None:
        for bad in ("::::1", "2001:db8::1::2", "2001:db8:1", "gggg::1"):
            with self.assertRaises(NetworkError):
                parse_ipv6(bad)


class TestCIDRMath(unittest.TestCase):
    def test_network_and_broadcast(self) -> None:
        self.assertEqual(cidr_network_address("192.168.1.0/24"), parse_ipv4("192.168.1.0"))
        self.assertEqual(cidr_broadcast_address("192.168.1.0/24"), parse_ipv4("192.168.1.255"))

    def test_host_count(self) -> None:
        self.assertEqual(cidr_host_count("10.0.0.0/8"), 2 ** 24 - 2)
        self.assertEqual(cidr_host_count("192.168.1.0/30"), 2)
        self.assertEqual(cidr_host_count("10.0.0.0/31"), 2)
        self.assertEqual(cidr_host_count("10.0.0.1/32"), 1)

    def test_contains(self) -> None:
        cidr = "192.168.1.0/24"
        self.assertTrue(cidr_contains(parse_ipv4("192.168.1.50"), cidr))
        self.assertFalse(cidr_contains(parse_ipv4("192.168.2.1"), cidr))
        # /0 contains everything
        self.assertTrue(cidr_contains(parse_ipv4("8.8.8.8"), "0.0.0.0/0"))

    def test_invalid_cidr(self) -> None:
        for bad in ("10.0.0.0/33", "10.0.0.0/x", "10.0.0.0", "300.0.0.0/8"):
            with self.assertRaises(NetworkError):
                parse_cidr(bad)

    def test_broadcast_unavailable_for_p2p(self) -> None:
        with self.assertRaises(NetworkError):
            cidr_broadcast_address("10.0.0.0/31")


class TestIPClassification(unittest.TestCase):
    def test_private_ranges(self) -> None:
        for addr in ("10.1.2.3", "172.16.5.4", "172.31.255.255", "192.168.0.1"):
            self.assertTrue(is_private_ip(parse_ipv4(addr)))
        self.assertFalse(is_private_ip(parse_ipv4("172.32.0.1")))  # outside 172.16/12
        self.assertFalse(is_private_ip(parse_ipv4("8.8.8.8")))

    def test_loopback_and_multicast(self) -> None:
        self.assertTrue(is_loopback_ip(parse_ipv4("127.0.0.1")))
        self.assertFalse(is_loopback_ip(parse_ipv4("128.0.0.1")))
        self.assertTrue(is_multicast_ip(parse_ipv4("224.0.0.1")))
        self.assertFalse(is_multicast_ip(parse_ipv4("223.0.0.1")))

    def test_ip_class(self) -> None:
        self.assertEqual(ip_class(parse_ipv4("127.0.0.1")), "loopback")
        self.assertEqual(ip_class(parse_ipv4("192.168.1.1")), "private")
        self.assertEqual(ip_class(parse_ipv4("224.0.0.1")), "multicast")
        self.assertEqual(ip_class(parse_ipv4("192.0.2.1")), "reserved")
        self.assertEqual(ip_class(parse_ipv4("93.184.216.34")), "public")


class TestPortsAndProtocols(unittest.TestCase):
    def test_port_class(self) -> None:
        self.assertEqual(port_class(22), "well-known")
        self.assertEqual(port_class(1023), "well-known")
        self.assertEqual(port_class(8080), "registered")
        self.assertEqual(port_class(49151), "registered")
        self.assertEqual(port_class(60000), "dynamic")
        with self.assertRaises(NetworkError):
            port_class(70000)

    def test_service_lookup(self) -> None:
        self.assertEqual(service_for_port(443), "HTTPS")
        self.assertEqual(service_for_port(22), "SSH")
        self.assertIsNone(service_for_port(12345))

    def test_common_ports_registry(self) -> None:
        self.assertEqual(COMMON_PORTS["HTTP"], 80)
        self.assertEqual(COMMON_PORTS["HTTPS"], 443)

    def test_protocol_characteristics(self) -> None:
        self.assertIn("reliable", protocol_characteristics("TCP"))
        self.assertIn("connectionless", protocol_characteristics("UDP"))
        with self.assertRaises(NetworkError):
            protocol_characteristics("QUIC")


class TestTCP(unittest.TestCase):
    def test_flag_decoding(self) -> None:
        flags = TCP_FLAGS["SYN"] | TCP_FLAGS["ACK"]
        decoded = decode_tcp_flags(flags)
        self.assertTrue(decoded["SYN"])
        self.assertTrue(decoded["ACK"])
        self.assertFalse(decoded["FIN"])
        with self.assertRaises(NetworkError):
            decode_tcp_flags(0x100)

    def test_state_machine(self) -> None:
        self.assertTrue(tcp_state_transition("CLOSED", "LISTEN"))
        self.assertTrue(tcp_state_transition("LISTEN", "SYN_RCVD"))
        self.assertTrue(tcp_state_transition("SYN_RCVD", "ESTABLISHED"))
        self.assertTrue(tcp_state_transition("ESTABLISHED", "FIN_WAIT_1"))
        self.assertTrue(tcp_state_transition("TIME_WAIT", "CLOSED"))
        # illegal jumps
        self.assertFalse(tcp_state_transition("LISTEN", "ESTABLISHED"))
        self.assertFalse(tcp_state_transition("CLOSED", "TIME_WAIT"))

    def test_state_set_complete(self) -> None:
        self.assertEqual(len(TCP_STATES), 11)


class TestNetAddress(unittest.TestCase):
    def test_dataclass(self) -> None:
        addr = NetAddress(parse_ipv4("10.0.0.5"))
        self.assertEqual(addr.text, "10.0.0.5")
        self.assertEqual(addr.classification, "private")


if __name__ == "__main__":
    unittest.main()
