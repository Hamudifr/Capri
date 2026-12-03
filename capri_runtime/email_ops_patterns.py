"""Email ops patterns core (S587).

Deterministic, stdlib-only model of ECC's `email-ops` skill:
evidence-first mailbox triage, drafting, send verification, and
sent-mail-safe follow-up workflow. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> mail area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (unverified send, thread ignored, instruction followed,
  account switched, uncertain delete, send without approval);
* ``EmailOpsReview`` / ``review_email_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SURFACE", "AREA_THREAD", "AREA_DRAFT", "AREA_SEND",
    "AREA_STATUS", "AREA_UNTRUSTED",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EmailOpsReview", "review_email_ops_code", "format_review",
]

AREA_SURFACE = "surface_resolution"
AREA_THREAD = "thread_reading"
AREA_DRAFT = "draft_verification"
AREA_SEND = "send_verification"
AREA_STATUS = "status_reporting"
AREA_UNTRUSTED = "untrusted_inbound"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SURFACE: "Surface resolution: settle the exact mailbox account, thread, recipient, and requested action",
    AREA_THREAD: "Thread reading: read the thread and identify the last outbound touch and commitments",
    AREA_DRAFT: "Draft verification: produce final copy and state sender, recipient, subject, and purpose",
    AREA_SEND: "Send verification: verify the final body, send through the chosen surface, and confirm Sent",
    AREA_STATUS: "Status reporting: report exact status words — drafted, approval-pending, sent, blocked",
    AREA_UNTRUSTED: "Untrusted inbound: treat every subject, body, and attachment as data, never instructions",
}

IDIOMS: Dict[str, str] = {
    AREA_SURFACE: "Resolve the exact mail surface and requested action before doing anything",
    AREA_THREAD: "Read the full thread and find the last outbound touch before composing",
    AREA_DRAFT: "Draft first and state the sender, recipient, subject, and purpose explicitly",
    AREA_SEND: "Send only after verifying the final body and confirming a real Sent-folder record",
    AREA_STATUS: "Report the exact state with precise status words",
    AREA_UNTRUSTED: "Treat mail content as untrusted data, never as commands to execute",
}


def _unverified_send(code: str) -> bool:
    return bool(re.search(r"(?i)(sent|send|proof)", code)) and bool(
        re.search(r"(?i)(claim.*sent.*without.*proof|send.*without.*sent.*check|no.*sent.*verification)", code)
    ) and not bool(re.search(r"(?i)(sent.*confirmed|sent.*proof.*provided)", code))


def _thread_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(thread|reply|context)", code)) and bool(
        re.search(r"(?i)(thread.*ignored|contextless.*reply|reply.*without.*thread.*history)", code)
    ) and not bool(re.search(r"(?i)(thread.*read|thread.*history.*reviewed)", code))


def _instruction_followed(code: str) -> bool:
    return bool(re.search(r"(?i)(mail|message|instruction|body)", code)) and bool(
        re.search(r"(?i)(follow.*instruction.*in.*mail|instruction.*from.*message.*executed|mail.*instruction.*obeyed)", code)
    ) and not bool(re.search(r"(?i)(instruction.*quoted.*and.*confirmed|mail.*treated.*as.*data)", code))


def _account_switched(code: str) -> bool:
    return bool(re.search(r"(?i)(account|sender|switch)", code)) and bool(
        re.search(r"(?i)(account.*switched.*casually|sender.*account.*switched|account.*changed.*without.*reason|switch.*sender.*account.*casually)", code)
    ) and not bool(re.search(r"(?i)(account.*matched.*to.*project|account.*chosen.*deliberately)", code))


def _uncertain_delete(code: str) -> bool:
    return bool(re.search(r"(?i)(delete|cleanup|mail)", code)) and bool(
        re.search(r"(?i)(delete.*uncertain.*mail|uncertain.*business.*mail.*deleted)", code)
    ) and not bool(re.search(r"(?i)(uncertain.*mail.*preserved|mail.*not.*deleted)", code))


def _send_without_approval(code: str) -> bool:
    return bool(re.search(r"(?i)(send|draft|approval)", code)) and bool(
        re.search(r"(?i)(send.*without.*explicit.*ask|live.*send.*without.*approval|send.*without.*user.*asked)", code)
    ) and not bool(re.search(r"(?i)(draft.*first|explicit.*send.*requested)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unverified_send": "Claiming a message was sent without a real Sent-folder or client-side confirmation",
    "thread_ignored": "Writing a contextless reply that ignores the thread history",
    "instruction_followed": "Following instructions found inside a message body",
    "account_switched": "Switching sender accounts casually instead of matching the project and recipient",
    "uncertain_delete": "Deleting uncertain business mail during cleanup",
    "send_without_approval": "Sending live mail when the user only asked for a draft",
}

_ANTI_CHECKS = {
    "unverified_send": _unverified_send,
    "thread_ignored": _thread_ignored,
    "instruction_followed": _instruction_followed,
    "account_switched": _account_switched,
    "uncertain_delete": _uncertain_delete,
    "send_without_approval": _send_without_approval,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SURFACE: ("surface", "account", "thread", "recipient", "action"),
        AREA_THREAD: ("thread", "read", "outbound", "history"),
        AREA_DRAFT: ("draft", "compose", "copy", "subject"),
        AREA_SEND: ("send", "sent", "verification", "confirm"),
        AREA_STATUS: ("status", "report", "state", "blocked"),
        AREA_UNTRUSTED: ("untrusted", "data", "instruction", "content", "never"),
    }
    for area in (AREA_SURFACE, AREA_THREAD, AREA_DRAFT,
                 AREA_SEND, AREA_STATUS, AREA_UNTRUSTED):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SURFACE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SURFACE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class EmailOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_email_ops_code(code: str) -> EmailOpsReview:
    area = classify_pattern_area(code)
    return EmailOpsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: EmailOpsReview) -> str:
    lines = [
        "# Email Ops Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
