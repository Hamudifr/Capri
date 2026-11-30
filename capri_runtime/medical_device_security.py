"""Medical device security (S154): clinical-device modeling,
DICOM/HL7 data-exchange checks, device patch posture, network
placement, and medical-device risk scoring.

A dependency-free reference model of the medical-device-security
layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Medical devices: clinical devices with class, criticality, and
  firmware
- DICOM exchanges: DICOM association and transfer validation
- HL7 exchanges: HL7 message flow and auth checks
- Patch posture: device update and patch-level checks
- Network placement: device network segmentation and exposure
- Medical-device risk scoring: device, exchange, and patch factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "MedicalDeviceError",
    "MedicalDevice",
    "DICOMExchange",
    "DicomVerdict",
    "check_dicom_exchange",
    "HL7Exchange",
    "HL7Verdict",
    "check_hl7_exchange",
    "PatchPosture",
    "PatchVerdict",
    "check_patch_posture",
    "NetworkPlacement",
    "PlacementVerdict",
    "check_placement",
    "DeviceRisk",
    "score_device_risk"
]


class MedicalDeviceError(Exception):
    """Raised on invalid medical-device-security inputs."""


@dataclass
class MedicalDevice:
    """A clinical medical device."""

    device_id: str
    device_class: str = "class-b"    # class-a, class-b, class-c
    criticality: str = "medium"      # low, medium, high
    firmware_version: str = "1.0"

    def __post_init__(self) -> None:
        if not self.device_id:
            raise MedicalDeviceError("device requires an id")
        if self.device_class not in ("class-a", "class-b", "class-c"):
            raise MedicalDeviceError(f"unknown class: {self.device_class}")
        if self.criticality not in ("low", "medium", "high"):
            raise MedicalDeviceError(f"unknown criticality: {self.criticality}")


@dataclass
class DICOMExchange:
    """A DICOM association/transfer."""

    peer_ae: str = ""               # Application Entity
    encrypted: bool = False
    authenticated: bool = False
    max_associations: int = 5


@dataclass
class DicomVerdict:
    """Result of a DICOM exchange check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_dicom_exchange(exchange: DICOMExchange) -> DicomVerdict:
    """Check DICOM association posture."""
    reasons: list[str] = []
    if not exchange.peer_ae:
        reasons.append("missing-peer-ae")
    if not exchange.encrypted:
        reasons.append("dicom-not-encrypted")
    if not exchange.authenticated:
        reasons.append("dicom-not-authenticated")
    return DicomVerdict(not reasons, reasons)


@dataclass
class HL7Exchange:
    """An HL7 message exchange."""

    message_type: str = "ADT"
    authenticated: bool = False
    integrity_checked: bool = False


@dataclass
class HL7Verdict:
    """Result of an HL7 exchange check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_hl7_exchange(exchange: HL7Exchange) -> HL7Verdict:
    """Check HL7 message exchange posture."""
    reasons: list[str] = []
    if not exchange.authenticated:
        reasons.append("hl7-not-authenticated")
    if not exchange.integrity_checked:
        reasons.append("hl7-integrity-not-checked")
    return HL7Verdict(not reasons, reasons)


@dataclass
class PatchPosture:
    """A device's patch posture."""

    patch_level: int = 0
    min_patch_level: int = 3
    update_channel_secure: bool = False


@dataclass
class PatchVerdict:
    """Result of a patch check."""

    current: bool
    reasons: list[str] = field(default_factory=list)


def check_patch_posture(posture: PatchPosture) -> PatchVerdict:
    """Check device patch posture."""
    reasons: list[str] = []
    if posture.patch_level < posture.min_patch_level:
        reasons.append("patch-below-minimum")
    if not posture.update_channel_secure:
        reasons.append("update-channel-insecure")
    return PatchVerdict(not reasons, reasons)


@dataclass
class NetworkPlacement:
    """A device's network placement."""

    vlan_id: str = "clinical"
    internet_exposed: bool = False
    isolated: bool = False


@dataclass
class PlacementVerdict:
    """Result of a placement check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_placement(placement: NetworkPlacement) -> PlacementVerdict:
    """Check device network placement."""
    reasons: list[str] = []
    if placement.internet_exposed:
        reasons.append("device-internet-exposed")
    if not placement.isolated and placement.vlan_id != "clinical":
        reasons.append("device-outside-clinical-vlan")
    return PlacementVerdict(not reasons, reasons)


@dataclass
class DeviceRisk:
    """A medical-device-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_device_risk(device: MedicalDevice,
                      dicom: DicomVerdict,
                      hl7: HL7Verdict,
                      patch: PatchVerdict,
                      placement: PlacementVerdict) -> DeviceRisk:
    """Score medical-device risk from exchange, patch, and placement."""
    score = 0.0
    factors: list[str] = []
    if not dicom.safe:
        score += 25.0
        factors.extend(dicom.reasons)
    if not hl7.safe:
        score += 20.0
        factors.extend(hl7.reasons)
    if not patch.current:
        score += 25.0
        factors.extend(patch.reasons)
    if not placement.safe:
        score += 20.0
        factors.extend(placement.reasons)
    if device.criticality == "high" and not patch.current:
        score += 10.0
        factors.append("high-criticality-unpatched")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return DeviceRisk(score, level, factors)
