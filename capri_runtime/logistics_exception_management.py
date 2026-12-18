"""Logistics exception management core (S347).

Deterministic, offline, stdlib-only model of ECC's logistics-exception-management
skill: freight-exception handling for shipment delays, damages, losses,
shortages, and carrier disputes, focused on the judgment machinery.

The buildable core is the decisions:

* **severity classification** assesses every exception on three axes -
  financial impact, customer impact, and time sensitivity - and takes the
  highest;
* **eat-the-cost vs fight-the-claim** picks an action from the value band (with
  a settlement floor) and flags a carrier-performance issue on repeats;
* **escalation triggers** evaluate the exception against the automatic-escalation
  table;
* **priority sequencing** orders active exceptions by the skill's rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

__all__ = [
    "LogisticsError",
    "EXCEPTION_TYPES",
    "ExceptionRecord",
    "financial_level",
    "customer_elevation",
    "time_elevation",
    "classify_severity",
    "Decision",
    "eat_or_fight",
    "escalation_triggers",
    "priority_rank",
    "prioritize",
]


class LogisticsError(Exception):
    """Raised when an exception-management operation is invalid."""


# The freight-exception taxonomy.
EXCEPTION_TYPES: Tuple[str, ...] = (
    "delay",
    "damage_visible",
    "damage_concealed",
    "damage_temperature",
    "shortage",
    "overage",
    "refused",
    "misdelivered",
    "lost_full",
    "lost_partial",
    "contaminated",
)


@dataclass(frozen=True)
class ExceptionRecord:
    """A freight exception with the fields the decision logic uses."""

    ref: str
    type: str
    value: float
    customer_tier: str = "standard"  # standard|key|enterprise|production
    time_sensitivity: str = "standard"  # standard|48h|critical
    hours_elapsed: float = 0.0
    temperature_regulated: bool = False
    high_value_no_scan: bool = False
    claim_denied: bool = False
    repeat_count_30d: int = 0
    perishable_hours: Optional[float] = None
    relationship_strong: bool = True

    def __post_init__(self) -> None:
        if self.type not in EXCEPTION_TYPES:
            raise LogisticsError(
                f"unknown exception type {self.type!r}; expected one of {EXCEPTION_TYPES}"
            )
        if self.customer_tier not in ("standard", "key", "enterprise", "production"):
            raise LogisticsError(f"unknown customer tier {self.customer_tier!r}")
        if self.time_sensitivity not in ("standard", "48h", "critical"):
            raise LogisticsError(f"unknown time sensitivity {self.time_sensitivity!r}")
        if self.value < 0:
            raise LogisticsError("exception value must be non-negative")


# --- severity classification -----------------------------------------

def financial_level(value: float) -> int:
    """Financial-impact level (1-5) from the product value."""
    if value < 1000:
        return 1
    if value < 5000:
        return 2
    if value < 25000:
        return 3
    if value < 100000:
        return 4
    return 5


def customer_elevation(customer_tier: str) -> int:
    """Customer-impact elevation (0, 1, 2) or 4 for production/launch risk."""
    if customer_tier == "standard":
        return 0
    if customer_tier == "key":
        return 1
    if customer_tier == "enterprise":
        return 2
    return 4  # production/launch at risk -> automatic Level 4+


def time_elevation(time_sensitivity: str) -> int:
    """Time-sensitivity elevation (0, 1) or 4 for same/next-day critical."""
    if time_sensitivity == "standard":
        return 0
    if time_sensitivity == "48h":
        return 1
    return 4  # same/next-day critical -> automatic Level 4+


def classify_severity(
    value: float, customer_tier: str, time_sensitivity: str
) -> int:
    """Overall severity level (1-5): the highest of the three axes."""
    return max(
        financial_level(value),
        customer_elevation(customer_tier),
        time_elevation(time_sensitivity),
    )


# --- eat-the-cost vs fight-the-claim ---------------------------------

@dataclass(frozen=True)
class Decision:
    """The eat-vs-fight action and its settlement floor."""

    action: str  # absorb|file_claim|full_claim|vp_level|carrier_performance
    settlement_floor: Optional[float]  # min fraction of value to accept


def eat_or_fight(
    value: float,
    relationship_strong: bool = True,
    repeat_count_30d: int = 0,
) -> Decision:
    """Choose absorb/claim action from the value band and relationship.

    A repeat carrier pattern (3+ exceptions in 30 days) becomes a
    carrier-performance issue regardless of the dollar amount.
    """
    if value < 0:
        raise LogisticsError("exception value must be non-negative")
    if repeat_count_30d >= 3:
        return Decision("carrier_performance", None)
    if value < 500 and relationship_strong:
        return Decision("absorb", None)
    if value < 2500:
        return Decision("file_claim", 0.70)
    if value < 10000:
        return Decision("full_claim", 0.80)
    return Decision("vp_level", 0.90)


# --- escalation triggers ---------------------------------------------

def escalation_triggers(record: ExceptionRecord) -> Tuple[str, ...]:
    """Evaluate an exception against the automatic-escalation table.

    Returns the triggered actions (possibly empty), in a deterministic order.
    """
    triggered: List[str] = []
    if record.value > 25000:
        triggered.append("notify_vp_supply_chain")
    if record.customer_tier == "enterprise":
        triggered.append("assign_dedicated_handler")
    if record.hours_elapsed >= 4:
        triggered.append("escalate_to_carrier_account_manager")
    if record.repeat_count_30d >= 3:
        triggered.append("carrier_performance_review")
    if record.type == "damage_temperature" or record.temperature_regulated:
        triggered.append("notify_quality_regulatory")
    if record.high_value_no_scan and record.value > 50000 and record.hours_elapsed >= 24:
        triggered.append("initiate_trace_protocol")
    if record.claim_denied and record.value > 10000:
        triggered.append("legal_review")
    return tuple(triggered)


# --- priority sequencing ---------------------------------------------

def priority_rank(record: ExceptionRecord) -> int:
    """Priority rank (1 = handle first) from the sequencing rules.

    1 safety/regulatory, 2 production shutdown, 3 perishable < 48h,
    4 everything else (then ordered by financial impact and age).
    """
    if record.temperature_regulated or record.type == "damage_temperature":
        return 1
    if record.customer_tier == "production":
        return 2
    if record.perishable_hours is not None and record.perishable_hours < 48:
        return 3
    return 4


def prioritize(records: List[ExceptionRecord]) -> List[ExceptionRecord]:
    """Order active exceptions by priority, then value (high first), then age.

    Within the same priority rank, higher financial impact comes first, and
    among equals the oldest unresolved exception (largest hours_elapsed) comes
    first to prevent aging past SLA.
    """
    return sorted(
        records,
        key=lambda r: (priority_rank(r), -r.value, -r.hours_elapsed),
    )
