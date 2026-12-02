"""Network interface health core (S374).

Deterministic, stdlib-only model of ECC's network-interface-health skill:
diagnose interface errors, drops, CRCs, duplex mismatches, flapping, and speed
negotiation issues on routers, switches, and Linux hosts. The skill ships an
exact ``show interfaces`` parser and counter-evidence guidance; the adoptable
deterministic core is:

* ``parse_show_interfaces(raw)`` -> parsed interface records (name, status,
  protocol, duplex, speed, input/output errors, CRC) sliced per header block;
* ``classify_health(interface)`` -> health classification from counters and
  status (CRC/input errors, drops, duplex, link state);
* ``counter_trend(baseline, current)`` -> increments between two snapshots so
  historical counters are not mistaken for active problems;
* ``InterfaceFinding`` / ``evaluate_interfaces(interfaces)`` -> the per-interface
  findings report;
* ``format_report(findings)`` -> render the report.

Counters are evidence; the trend (increment) matters more than the absolute
number, per the skill.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

__all__ = [
    "HEADER_RE",
    "ERROR_RE",
    "DROP_RE",
    "DUPLEX_RE",
    "parse_show_interfaces",
    "classify_health",
    "counter_trend",
    "InterfaceFinding",
    "evaluate_interfaces",
    "format_report",
]

HEADER_RE = re.compile(
    r"^(?P<name>\S+) is (?P<status>(?:administratively )?down|up), "
    r"line protocol is (?P<protocol>up|down)",
    re.I | re.M,
)
ERROR_RE = re.compile(r"(?P<input>\d+) input errors, (?P<crc>\d+) CRC", re.I)
DROP_RE = re.compile(r"(?P<output>\d+) output errors", re.I)
DUPLEX_RE = re.compile(r"(?P<duplex>Full|Half|Auto)-duplex,\s+(?P<speed>[^,]+)", re.I)


def parse_show_interfaces(raw: str) -> List[Dict[str, Any]]:
    """Slice each interface block from one header to the next and parse it."""
    headers = list(HEADER_RE.finditer(raw))
    interfaces: List[Dict[str, Any]] = []
    for index, header in enumerate(headers):
        end = headers[index + 1].start() if index + 1 < len(headers) else len(raw)
        block = raw[header.start():end]
        errors = ERROR_RE.search(block)
        drops = DROP_RE.search(block)
        duplex = DUPLEX_RE.search(block)
        interfaces.append(
            {
                "name": header.group("name"),
                "status": header.group("status").lower(),
                "protocol": header.group("protocol").lower(),
                "duplex": duplex.group("duplex") if duplex else "unknown",
                "speed": (duplex.group("speed").split()[0] if duplex and duplex.group("speed").split() else "unknown"),
                "input_errors": int(errors.group("input")) if errors else 0,
                "crc_errors": int(errors.group("crc")) if errors else 0,
                "output_errors": int(drops.group("output")) if drops else 0,
            }
        )
    return interfaces


def classify_health(interface: Dict[str, Any]) -> str:
    """Classify a single interface's health from its counters and status.

    Returns one of: ``critical``, ``warning``, ``ok``.
    """
    status = interface.get("status", "down")
    protocol = interface.get("protocol", "down")
    crc = interface.get("crc_errors", 0)
    in_err = interface.get("input_errors", 0)
    out_err = interface.get("output_errors", 0)
    duplex = interface.get("duplex", "unknown")

    if status == "down" or protocol == "down":
        return "critical"
    if crc > 0 or in_err > 0:
        return "critical"
    if out_err > 0 or duplex.lower() == "half":
        return "warning"
    return "ok"


def counter_trend(baseline: Dict[str, int], current: Dict[str, int]) -> Dict[str, int]:
    """Return the increment of each counter between baseline and current."""
    return {key: current.get(key, 0) - baseline.get(key, 0) for key in current}


@dataclass(frozen=True, slots=True)
class InterfaceFinding:
    """A per-interface health finding."""

    name: str
    health: str
    status: str
    protocol: str
    duplex: str
    speed: str
    input_errors: int
    crc_errors: int
    output_errors: int


def evaluate_interfaces(interfaces: List[Dict[str, Any]]) -> List[InterfaceFinding]:
    """Produce a health finding for each parsed interface."""
    return [
        InterfaceFinding(
            name=iface["name"],
            health=classify_health(iface),
            status=iface["status"],
            protocol=iface["protocol"],
            duplex=iface["duplex"],
            speed=iface["speed"],
            input_errors=iface["input_errors"],
            crc_errors=iface["crc_errors"],
            output_errors=iface["output_errors"],
        )
        for iface in interfaces
    ]


def format_report(findings: List[InterfaceFinding]) -> str:
    """Render the interface health report."""
    lines = ["# Network Interface Health", ""]
    if not findings:
        lines.append("No interfaces parsed.")
        return "\n".join(lines) + "\n"
    for f in findings:
        lines.append(f"- {f.name}: {f.health} (status={f.status}, protocol={f.protocol}, "
                     f"duplex={f.duplex}, speed={f.speed}, in_err={f.input_errors}, "
                     f"crc={f.crc_errors}, out_err={f.output_errors})")
    counts = {"ok": 0, "warning": 0, "critical": 0}
    for f in findings:
        counts[f.health] = counts.get(f.health, 0) + 1
    lines.append("")
    lines.append(
        f"Summary: {counts['ok']} ok, {counts['warning']} warning, "
        f"{counts['critical']} critical"
    )
    return "\n".join(lines) + "\n"
