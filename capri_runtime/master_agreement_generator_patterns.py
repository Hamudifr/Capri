"""Deterministic pattern rules for the master-agreement-generator skill (S622).

Adopts the master-agreement-generator ECC skill: reproducible draft builds
from one template plus a JSON spec, with role-selected clauses and a
Schedule A workflow bounded to the executed agreement's notice authority.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_TEMPLATE", "AREA_SPEC", "AREA_BUILD", "AREA_ROLE",
    "AREA_SCHEDULE", "AREA_EXECUTION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MasterAgreementGeneratorReview", "review_master_agreement_generator_code",
    "format_review",
]

AREA_TEMPLATE = "template_spec_setup"
AREA_SPEC = "spec_validation"
AREA_BUILD = "draft_build"
AREA_ROLE = "role_clause_selection"
AREA_SCHEDULE = "schedule_a_workflow"
AREA_EXECUTION = "execution_review"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TEMPLATE: "Template setup: one markdown template with placeholder fields plus a JSON spec per counterparty",
    AREA_SPEC: "Spec validation: reject invalid file names, malformed schedule cells, and unknown roles",
    AREA_BUILD: "Draft build: fill placeholders, render the schedule, label output DRAFT, and require DOCX",
    AREA_ROLE: "Role clause selection: select the standing clause, fee title, and fee clause from the role table",
    AREA_SCHEDULE: "Schedule A workflow: use the executed agreement's notice authority, internal approval, and evidence",
    AREA_EXECUTION: "Execution review: separate reviewed execution copies, no execution-copy mode",
}

IDIOMS: Dict[str, str] = {
    AREA_TEMPLATE: "Keep one template and one spec per counterparty, all reproducible from tracked source",
    AREA_SPEC: "Validate the spec fully before any artifact write or converter run",
    AREA_BUILD: "Label every build DRAFT and never leave a partial or stale artifact",
    AREA_ROLE: "Select clauses strictly from the role table",
    AREA_SCHEDULE: "Gate Schedule A entries on the executed agreement's notice authority and approval",
    AREA_EXECUTION: "Keep the draft and the reviewed execution copy as distinct records",
}


def _non_draft_label(code: str) -> bool:
    return bool(re.search(r"(?i)(draft|output|document)", code)) and bool(
        re.search(r"(?i)(output.*not.*labeled.*draft|draft.*label.*missing|final.*label.*on.*generation)", code)
    ) and not bool(re.search(r"(?i)(draft.*labeled|label.*draft.*present)", code))


def _invalid_spec_accepted(code: str) -> bool:
    return bool(re.search(r"(?i)(spec|schedule|cell)", code)) and bool(
        re.search(r"(?i)(invalid.*spec.*accepted|malformed.*cell.*accepted|bad.*schedule.*passed)", code)
    ) and not bool(re.search(r"(?i)(spec.*rejected|invalid.*input.*rejected)", code))


def _schedule_authority_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(schedule|authority|notice)", code)) and bool(
        re.search(r"(?i)(schedule.*authority.*ignored|notice.*without.*authority|schedule.*a.*outside.*authority)", code)
    ) and not bool(re.search(r"(?i)(authority.*confirmed|notice.*within.*authority)", code))


def _execution_copy_mode(code: str) -> bool:
    return bool(re.search(r"(?i)(execution|copy|mode)", code)) and bool(
        re.search(r"(?i)(execution.*copy.*mode|draft.*as.*execution|execution.*copy.*generated)", code)
    ) and not bool(re.search(r"(?i)(no.*execution.*copy|execution.*separate)", code))


def _direct_file_write(code: str) -> bool:
    return bool(re.search(r"(?i)(file|write|ledger|output)", code)) and bool(
        re.search(r"(?i)(write.*files.*directly|bypass.*ledger.*helper|direct.*file.*write)", code)
    ) and not bool(re.search(r"(?i)(writes.*through.*helper|ledger.*helper.*used)", code))


def _missing_review(code: str) -> bool:
    return bool(re.search(r"(?i)(review|execution|approval)", code)) and bool(
        re.search(r"(?i)(missing.*review|no.*separate.*review|approval.*skipped.*before.*send)", code)
    ) and not bool(re.search(r"(?i)(review.*obtained|separate.*review.*done)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "non_draft_label": "Generated output is not labelled DRAFT",
    "invalid_spec_accepted": "An invalid spec or malformed schedule cell is accepted instead of rejected",
    "schedule_authority_ignored": "A Schedule A entry is added outside the executed agreement's notice authority",
    "execution_copy_mode": "A draft is used as an execution copy instead of a separately reviewed record",
    "direct_file_write": "Files are written directly instead of through the approved helper",
    "missing_review": "A clause or execution document ships without separate review",
}

_ANTI_CHECKS = {
    "non_draft_label": _non_draft_label,
    "invalid_spec_accepted": _invalid_spec_accepted,
    "schedule_authority_ignored": _schedule_authority_ignored,
    "execution_copy_mode": _execution_copy_mode,
    "direct_file_write": _direct_file_write,
    "missing_review": _missing_review,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TEMPLATE: ("template", "spec", "placeholder", "skeleton"),
        AREA_SPEC: ("validate", "spec", "schedule", "cell"),
        AREA_BUILD: ("build", "draft", "pandoc", "docx"),
        AREA_ROLE: ("role", "clause", "fee", "buyer", "supplier"),
        AREA_SCHEDULE: ("schedule a", "notice", "authority", "approval"),
        AREA_EXECUTION: ("execution", "review", "sign", "esign"),
    }
    for area in (AREA_TEMPLATE, AREA_SPEC, AREA_BUILD, AREA_ROLE,
                 AREA_SCHEDULE, AREA_EXECUTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TEMPLATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TEMPLATE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class MasterAgreementGeneratorReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_master_agreement_generator_code(code: str) -> MasterAgreementGeneratorReview:
    area = classify_pattern_area(code)
    return MasterAgreementGeneratorReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: MasterAgreementGeneratorReview) -> str:
    lines = [
        "# Master Agreement Generator Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
