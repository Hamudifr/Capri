"""Network BGP diagnostics core (S375).

Deterministic, stdlib-only model of ECC's network-bgp-diagnostics skill:
read-only BGP troubleshooting for neighbor state, route exchange, prefix
policy, AS path inspection, and safe evidence collection. The skill ships an
exact `show bgp summary` parser, a state-interpretation table, and AS-path
regex guidance; the adoptable deterministic core is:

* ``parse_bgp_summary(raw)`` -> parsed neighbor rows (neighbor, remote_as,
  state, prefixes_received, uptime), with Established rows distinguished by a
  numeric prefix count vs a state string;
* ``STATE_INTERPRETATION`` / ``interpret_state(state, prefixes_received)`` ->
  the deterministic first-check guidance per BGP state;
* ``as_path_token_regex(asn)`` -> a token-bounded AS-path regex
  (``_65001_`` style) that avoids matching longer ASNs or unrelated text;
* ``BgpNeighbor`` / ``diagnose_bgp(rows)`` -> per-neighbor triage
  classification (transport / policy / established / idle);
* ``format_report(diagnoses)`` -> render the triage report.

Read-only triage: policy and reset actions belong in a reviewed change window,
not automatic diagnostics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

__all__ = [
    "BGP_SUMMARY_RE",
    "STATE_INTERPRETATION",
    "parse_bgp_summary",
    "interpret_state",
    "as_path_token_regex",
    "BgpNeighbor",
    "diagnose_bgp",
    "format_report",
]

BGP_SUMMARY_RE = re.compile(
    r"^(?P<neighbor>\d{1,3}(?:\.\d{1,3}){3})\s+"
    r"(?P<version>\d+)\s+"
    r"(?P<remote_as>\d+)\s+"
    r"(?P<msg_rcvd>\d+)\s+"
    r"(?P<msg_sent>\d+)\s+"
    r"(?P<table_version>\d+)\s+"
    r"(?P<input_queue>\d+)\s+"
    r"(?P<output_queue>\d+)\s+"
    r"(?P<uptime>\S+)\s+"
    r"(?P<state_or_prefixes>\S+)$",
    re.M,
)

# Deterministic first-check guidance per BGP state.
STATE_INTERPRETATION: Dict[str, str] = {
    "Established": "Route exchange is up; inspect policy and table selection",
    "Active": "TCP session is not completing; check routing, source, ACLs, and peer reachability",
    "Connect": "TCP connection is in progress; check path and remote listener",
    "OpenSent": "TCP works; check ASN, authentication, timers, capabilities, and logs",
    "OpenConfirm": "TCP works; check ASN, authentication, timers, capabilities, and logs",
    "Idle": "Neighbor may be disabled, missing config, blocked by policy, or backoff timer",
}


def parse_bgp_summary(raw: str) -> List[Dict[str, Any]]:
    """Parse `show bgp summary` output into neighbor rows.

    An Established row's final column is a numeric prefix count; any other
    state is captured as the state string with ``prefixes_received`` None.
    """
    rows: List[Dict[str, Any]] = []
    for match in BGP_SUMMARY_RE.finditer(raw):
        state_or_prefixes = match.group("state_or_prefixes")
        if state_or_prefixes.isdigit():
            state = "Established"
            prefixes_received: Optional[int] = int(state_or_prefixes)
        else:
            state = state_or_prefixes
            prefixes_received = None
        rows.append(
            {
                "neighbor": match.group("neighbor"),
                "remote_as": int(match.group("remote_as")),
                "state": state,
                "prefixes_received": prefixes_received,
                "uptime": match.group("uptime"),
            }
        )
    return rows


def interpret_state(state: str, prefixes_received: Optional[int]) -> str:
    """Return the deterministic first-check guidance for a BGP state.

    An Established state with zero prefixes narrows to inbound policy /
    max-prefix / advertised-route / AFI-SAFI checks.
    """
    if state == "Established":
        if prefixes_received == 0:
            return "Established with zero prefixes: check inbound policy, max-prefix, advertised routes, and AFI/SAFI"
        return STATE_INTERPRETATION["Established"]
    return STATE_INTERPRETATION.get(state, "Unknown state; capture full neighbor detail")


def as_path_token_regex(asn: int) -> str:
    """Build a token-bounded AS-path regex for ``asn`` (``_65001_`` style).

    Matching the ASN as a delimited token avoids matching longer ASNs or
    unrelated text that a plain ``65001`` substring would hit.
    """
    return rf"_{asn}_"


@dataclass(frozen=True, slots=True)
class BgpNeighbor:
    """A triaged BGP neighbor."""

    neighbor: str
    remote_as: int
    state: str
    prefixes_received: Optional[int]
    uptime: str
    category: str  # "established" | "transport" | "policy" | "idle"
    first_check: str


def _classify(state: str, prefixes_received: Optional[int]) -> str:
    if state == "Idle":
        return "idle"
    if state == "Established":
        return "policy" if prefixes_received == 0 else "established"
    # Active / Connect / OpenSent / OpenConfirm => transport-level
    return "transport"


def diagnose_bgp(rows: List[Dict[str, Any]]) -> List[BgpNeighbor]:
    """Triage parsed BGP summary rows into per-neighbor diagnoses."""
    diagnoses: List[BgpNeighbor] = []
    for row in rows:
        state = row["state"]
        prefixes = row["prefixes_received"]
        diagnoses.append(
            BgpNeighbor(
                neighbor=row["neighbor"],
                remote_as=row["remote_as"],
                state=state,
                prefixes_received=prefixes,
                uptime=row["uptime"],
                category=_classify(state, prefixes),
                first_check=interpret_state(state, prefixes),
            )
        )
    return diagnoses


def format_report(diagnoses: List[BgpNeighbor]) -> str:
    """Render the BGP triage report."""
    lines = ["# Network BGP Diagnostics", ""]
    if not diagnoses:
        lines.append("No BGP neighbors parsed.")
        return "\n".join(lines) + "\n"
    for d in diagnoses:
        pfx = d.prefixes_received if d.prefixes_received is not None else "—"
        lines.append(
            f"- {d.neighbor} (AS {d.remote_as}): {d.state} [{d.category}], "
            f"prefixes={pfx}, uptime={d.uptime} -> {d.first_check}"
        )
    counts: Dict[str, int] = {}
    for d in diagnoses:
        counts[d.category] = counts.get(d.category, 0) + 1
    lines.append("")
    lines.append("Summary: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return "\n".join(lines) + "\n"
