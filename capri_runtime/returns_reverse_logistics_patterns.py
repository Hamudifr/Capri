"""Deterministic pattern rules for the returns-reverse-logistics skill (S633).

Adopts the returns-reverse-logistics ECC skill: codified expertise for
returns authorization, receipt and inspection, disposition decisions,
refund processing, fraud detection, and warranty claims management.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_RMA", "AREA_GRADING", "AREA_DISPOSITION", "AREA_FRAUD",
    "AREA_VENDOR", "AREA_WARRANTY",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ReturnsReverseLogisticsReview", "review_returns_reverse_logistics_code",
    "format_review",
]

AREA_RMA = "rma_eligibility"
AREA_GRADING = "inspection_grading"
AREA_DISPOSITION = "disposition_routing"
AREA_FRAUD = "fraud_detection"
AREA_VENDOR = "vendor_recovery"
AREA_WARRANTY = "warranty_management"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RMA: "RMA eligibility: validate return requests against policy and issue authorization",
    AREA_GRADING: "Inspection grading: assign condition grades A through D with category-specific standards",
    AREA_DISPOSITION: "Disposition routing: restock, refurbish, liquidate, donate, or destroy on economics",
    AREA_FRAUD: "Fraud detection: score returns, flag anomalies, and route holds without customer friction",
    AREA_VENDOR: "Vendor recovery: RTV claims, defect claims, and chargebacks against the vendor",
    AREA_WARRANTY: "Warranty management: keep warranty claims distinct from return processing",
}

IDIOMS: Dict[str, str] = {
    AREA_RMA: "Validate eligibility against policy and issue RMA with clear instructions",
    AREA_GRADING: "Grade returns A through D with category-specific inspection standards",
    AREA_DISPOSITION: "Route disposition on recovery economics, never by default",
    AREA_FRAUD: "Score returns and hold refunds on thresholds without leaking fraud language to customers",
    AREA_VENDOR: "Pursue vendor recovery when expected credit exceeds the recovery cost",
    AREA_WARRANTY: "Treat warranty claims as distinct from returns with their own workflow",
}


def _eligibility_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(rma|eligibility|policy)", code)) and bool(
        re.search(r"(?i)(eligibility.*skipped|rma.*without.*policy.*check|policy.*check.*skipped)", code)
    ) and not bool(re.search(r"(?i)(eligibility.*validated|policy.*checked)", code))


def _grade_by_speed(code: str) -> bool:
    return bool(re.search(r"(?i)(grade|inspection|speed)", code)) and bool(
        re.search(r"(?i)(grade.*by.*speed|inspection.*rushed|grade.*assigned.*without.*inspection)", code)
    ) and not bool(re.search(r"(?i)(grade.*inspected|inspection.*standards.*followed)", code))


def _disposition_without_economics(code: str) -> bool:
    return bool(re.search(r"(?i)(disposition|restock|liquidat|scrap)", code)) and bool(
        re.search(r"(?i)(disposition.*without.*economics|route.*without.*recovery.*math|disposition.*defaulted)", code)
    ) and not bool(re.search(r"(?i)(economics.*considered|recovery.*math.*used)", code))


def _fraud_friction_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(fraud|hold|friction)", code)) and bool(
        re.search(r"(?i)(fraud.*friction.*ignored|hold.*leaks.*fraud.*language|friction.*not.*considered)", code)
    ) and not bool(re.search(r"(?i)(fraud.*language.*avoided|friction.*balanced)", code))


def _rtv_window_missed(code: str) -> bool:
    return bool(re.search(r"(?i)(rtv|vendor|claim.?window)", code)) and bool(
        re.search(r"(?i)(rtv.*window.*missed|claim.*window.*exceeded|vendor.*claim.*window.*ignored)", code)
    ) and not bool(re.search(r"(?i)(claim.*window.*tracked|rtv.*before.*window)", code))


def _warranty_return_confused(code: str) -> bool:
    return bool(re.search(r"(?i)(warranty|return|claim)", code)) and bool(
        re.search(r"(?i)(warranty.*and.*return.*confused|warranty.*processed.*as.*return|return.*as.*warranty)", code)
    ) and not bool(re.search(r"(?i)(warranty.*separated|distinct.*workflow)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "eligibility_skipped": "RMA eligibility is not validated against policy",
    "grade_by_speed": "Grades are assigned by inspection speed instead of inspection standards",
    "disposition_without_economics": "Disposition is routed without recovery economics",
    "fraud_friction_ignored": "Fraud handling leaks fraud language to customers or ignores customer friction",
    "rtv_window_missed": "The vendor claim or RTV window is missed",
    "warranty_return_confused": "Warranty claims and returns are processed through the same workflow",
}

_ANTI_CHECKS = {
    "eligibility_skipped": _eligibility_skipped,
    "grade_by_speed": _grade_by_speed,
    "disposition_without_economics": _disposition_without_economics,
    "fraud_friction_ignored": _fraud_friction_ignored,
    "rtv_window_missed": _rtv_window_missed,
    "warranty_return_confused": _warranty_return_confused,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RMA: ("rma", "eligibility", "authorization", "return request"),
        AREA_GRADING: ("grade", "inspection", "condition"),
        AREA_DISPOSITION: ("disposition", "restock", "refurb", "liquidat", "scrap"),
        AREA_FRAUD: ("fraud", "scoring", "anomaly", "hold"),
        AREA_VENDOR: ("vendor", "rtv", "recovery", "chargeback"),
        AREA_WARRANTY: ("warranty", "claim"),
    }
    for area in (AREA_RMA, AREA_GRADING, AREA_DISPOSITION, AREA_FRAUD,
                 AREA_VENDOR, AREA_WARRANTY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RMA


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RMA])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class ReturnsReverseLogisticsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_returns_reverse_logistics_code(code: str) -> ReturnsReverseLogisticsReview:
    area = classify_pattern_area(code)
    return ReturnsReverseLogisticsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: ReturnsReverseLogisticsReview) -> str:
    lines = [
        "# Returns & Reverse Logistics Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
