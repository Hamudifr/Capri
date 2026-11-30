"""S164: energy and smart-grid / EV-charging security.

Encodes the energy-domain object model: grid substations, smart
meters, EV charging stations, command-channel authorization, grid
market-data integrity, and energy risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "GridSubstation",
    "SmartMeter",
    "EVChargingStation",
    "EnergyError",
    "SubstationVerdict",
    "MeterVerdict",
    "ChargerVerdict",
    "EnergyRisk",
    "check_substation",
    "check_meter",
    "check_charger",
    "score_energy_risk",
]


class EnergyError(ValueError):
    """Raised on invalid energy-model input."""


@dataclass(frozen=True)
class GridSubstation:
    station_id: str
    remote_control_enabled: bool
    command_encrypted: bool
    command_authenticated: bool
    patch_level: int = 3

    def __post_init__(self) -> None:
        if not self.station_id:
            raise EnergyError("station_id is required")


@dataclass(frozen=True)
class SmartMeter:
    meter_id: str
    firmware_patched: bool
    encryption_enabled: bool
    firmware_signed: bool
    last_read_days: float = 0.0

    def __post_init__(self) -> None:
        if not self.meter_id:
            raise EnergyError("meter_id is required")


@dataclass(frozen=True)
class EVChargingStation:
    charger_id: str
    firmware_patched: bool
    charging_auth_required: bool
    ocpp_secured: bool
    connected_to_internet: bool = False

    def __post_init__(self) -> None:
        if not self.charger_id:
            raise EnergyError("charger_id is required")


@dataclass(frozen=True)
class SubstationVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class MeterVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ChargerVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class EnergyRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_substation(station: GridSubstation) -> SubstationVerdict:
    """Check a grid substation's remote-control channel posture."""
    reasons: List[str] = []
    if station.remote_control_enabled:
        if not station.command_encrypted:
            reasons.append("substation-command-unencrypted")
        if not station.command_authenticated:
            reasons.append("substation-command-unauthenticated")
    if station.patch_level < 2:
        reasons.append("substation-patch-low")
    return SubstationVerdict(safe=not reasons, reasons=tuple(reasons))


def check_meter(meter: SmartMeter) -> MeterVerdict:
    """Check a smart meter's firmware and data-confidentiality
    posture."""
    reasons: List[str] = []
    if not meter.firmware_patched:
        reasons.append("meter-firmware-unpatched")
    if not meter.firmware_signed:
        reasons.append("meter-firmware-unsigned")
    if not meter.encryption_enabled:
        reasons.append("meter-data-unencrypted")
    if meter.last_read_days > 90.0:
        reasons.append("meter-read-stale")
    return MeterVerdict(safe=not reasons, reasons=tuple(reasons))


def check_charger(charger: EVChargingStation) -> ChargerVerdict:
    """Check an EV charging station's firmware and protocol posture."""
    reasons: List[str] = []
    if not charger.firmware_patched:
        reasons.append("charger-firmware-unpatched")
    if not charger.charging_auth_required:
        reasons.append("charger-no-auth")
    if not charger.ocpp_secured:
        reasons.append("charger-ocpp-unsecured")
    return ChargerVerdict(safe=not reasons, reasons=tuple(reasons))


def score_energy_risk(substation: SubstationVerdict,
                      meter: MeterVerdict,
                      charger: ChargerVerdict,
                      meter_compromised: bool) -> EnergyRisk:
    """Score energy-domain risk from substation, meter, charger, and
    meter-compromise posture."""
    score = 0.0
    factors: List[str] = []
    if meter_compromised:
        score += 30.0
        factors.append("meter-compromised")
    if not substation.safe:
        score += 25.0
        factors.extend(substation.reasons)
    if not meter.safe:
        score += 20.0
        factors.extend(meter.reasons)
    if not charger.safe:
        score += 15.0
        factors.extend(charger.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return EnergyRisk(score, level, tuple(factors))
