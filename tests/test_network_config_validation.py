"""Tests for capri_runtime.network_config_validation (S349)."""
from capri_runtime.network_config_validation import (
    find_dangerous_commands,
    extract_interfaces,
    find_duplicate_ips,
    find_subnet_overlaps,
    iter_blocks,
    check_vty_blocks,
    check_security,
    check_missing_hygiene,
    find_stale_references,
    validate_config,
)

CONFIG = """interface GigabitEthernet0/0
 ip address 10.0.0.1 255.255.255.0
interface GigabitEthernet0/1
 ip address 10.0.0.1 255.255.255.0
interface GigabitEthernet0/2
 ip address 10.0.0.5 255.255.255.0
"""


# --- dangerous commands --------------------------------------------

def test_dangerous_reload_and_erase():
    lines = ["reload", "erase startup-config"]
    findings = find_dangerous_commands(lines)
    assert [f["command"] for f in findings] == ["reload", "erase startup-config"]
    assert findings[0]["line"] == 1
    assert findings[1]["reason"] == "erases persistent storage"


def test_dangerous_format_and_no_router():
    findings = find_dangerous_commands(["format flash:", "no router bgp 65000"])
    assert [f["reason"] for f in findings] == [
        "formats a device filesystem",
        "removes a routing process",
    ]


def test_dangerous_no_interface_and_aaa():
    findings = find_dangerous_commands(
        ["no interface GigabitEthernet0/1", "aaa new-model", "crypto key zeroize rsa"]
    )
    assert [f["reason"] for f in findings] == [
        "removes interface configuration",
        "changes authentication behavior",
        "changes device SSH keys",
    ]


def test_safe_lines_are_not_flagged():
    lines = ["interface GigabitEthernet0/0", "ip address 10.0.0.1 255.255.255.0", "shutdown"]
    assert find_dangerous_commands(lines) == []


# --- interfaces / duplicates / overlaps ---------------------------

def test_extract_interfaces():
    entries = extract_interfaces(CONFIG)
    assert len(entries) == 3
    assert entries[0] == {
        "interface": "GigabitEthernet0/0",
        "ip": "10.0.0.1",
        "network": "10.0.0.0/24",
    }


def test_extract_interfaces_ignores_non_interface():
    assert extract_interfaces("hostname router\n") == []


def test_find_duplicate_ips():
    assert find_duplicate_ips(CONFIG) == ["10.0.0.1"]


def test_find_duplicate_ips_clean():
    clean = "interface GigabitEthernet0/0\n ip address 10.0.0.1 255.255.255.0\n"
    assert find_duplicate_ips(clean) == []


def test_find_subnet_overlaps():
    assert find_subnet_overlaps(CONFIG)  # the three interfaces share 10.0.0.0/24


def test_find_subnet_overlaps_distinct():
    cfg = (
        "interface Gi0/0\n ip address 10.0.0.1 255.255.255.0\n"
        "interface Gi0/1\n ip address 172.16.0.1 255.255.0.0\n"
    )
    assert find_subnet_overlaps(cfg) == []


# --- vty blocks ---------------------------------------------------

def test_vty_blocks_issues():
    vty = "line vty 0 4\n transport input telnet ssh\n"
    issues = check_vty_blocks(vty)
    assert "VTY allows Telnet; require SSH only." in issues
    assert "VTY block has no inbound access-class source restriction." in issues
    assert "VTY block has no explicit exec-timeout." in issues


def test_vty_blocks_clean():
    vty = (
        "line vty 0 4\n transport input ssh\n access-class 10 in\n"
        " exec-timeout 10 0\n"
    )
    assert check_vty_blocks(vty) == []


def test_vty_blocks_no_spill():
    # A second VTY block must not see the first block's settings.
    vty = (
        "line vty 0 4\n transport input ssh\n access-class 10 in\n exec-timeout 10 0\n"
        "line vty 5 9\n transport input telnet\n"
    )
    issues = check_vty_blocks(vty)
    assert "VTY allows Telnet; require SSH only." in issues


# --- security hygiene ---------------------------------------------

def test_check_security_flags():
    cfg = "snmp-server community public\n ip ssh version 1\n enable password cisco\n"
    issues = check_security(cfg)
    assert any("default SNMP community" in i for i in issues)
    assert any("SSH version 1" in i for i in issues)
    assert any("enable password" in i for i in issues)


def test_check_security_username_password():
    issues = check_security("username admin password x\n")
    assert any("password instead of secret" in i for i in issues)


def test_check_security_snmpv2_community():
    issues = check_security("snmp-server community mysecret\n")
    assert any("SNMPv2 community string" in i for i in issues)


def test_check_security_clean():
    cfg = "snmp-server group v3 priv auth\n ip ssh version 2\n enable secret x\n"
    assert check_security(cfg) == []


def test_check_missing_hygiene_all_missing():
    issues = check_missing_hygiene("interface GigabitEthernet0/0\n")
    assert len(issues) == 5
    assert "Missing NTP server" in issues
    assert "Missing log timestamps" in issues
    assert "Missing logging destination or buffer" in issues
    assert "Missing SNMPv3 authPriv group" in issues
    assert "Missing login banner" in issues


def test_check_missing_hygiene_none():
    cfg = (
        "ntp server 10.0.0.1\n service timestamps debug uptime\n"
        "logging host 10.0.0.2\n snmp-server group mgmt v3 priv\n"
        "banner login #hi#\n"
    )
    assert check_missing_hygiene(cfg) == []


# --- stale references ---------------------------------------------

def test_find_stale_references():
    cfg = """
access-list 10 permit any
ip access-group 10 in
ip access-group 20 in
route-map RM1 permit
ip route 0.0.0.0 0.0.0.0 10.0.0.1 route-map RM2
ip prefix-list PL1 seq 5 permit 10.0.0.0/8
match ip address prefix-list PL2
"""
    stale = find_stale_references(cfg)
    assert "stale access-list: 20" in stale
    assert "stale route-map: RM2" in stale
    assert "stale prefix-list: PL2" in stale


def test_find_stale_references_none():
    cfg = """
access-list 10 permit any
ip access-group 10 in
route-map RM1 permit
ip route 0.0.0.0 0.0.0.0 10.0.0.1 route-map RM1
ip prefix-list PL1 seq 5 permit 10.0.0.0/8
match ip address prefix-list PL1
"""
    assert find_stale_references(cfg) == []


# --- iter_blocks / validate ----------------------------------------

def test_iter_blocks():
    blocks = iter_blocks("line vty 0 4\n transport input ssh\nline vty 5 9\n transport input ssh\n", "line vty")
    assert len(blocks) == 2


def test_validate_config_summary():
    summary = validate_config(CONFIG)
    assert set(summary.keys()) == {
        "dangerous_commands",
        "duplicate_ips",
        "subnet_overlaps",
        "vty_issues",
        "security_issues",
        "missing_hygiene",
        "stale_references",
    }
    assert summary["duplicate_ips"] == ["10.0.0.1"]
