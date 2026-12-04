"""Deterministic pattern rules for the lead-intelligence skill (S613).

Adopts the lead-intelligence ECC skill: an agent-powered lead pipeline of
signal scoring, mutual ranking, warm path discovery, enrichment, and
draft-first outreach, with untrusted source content treated as data.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SIGNAL", "AREA_MUTUAL", "AREA_WARM_PATH", "AREA_ENRICH",
    "AREA_OUTREACH", "AREA_UNTRUSTED",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LeadIntelligenceReview", "review_lead_intelligence_code",
    "format_review",
"lead_intelligence_patterns_signal_scoring_decision", "lead_intelligence_patterns_mutual_ranking_decision", "lead_intelligence_patterns_warm_path_discovery_decision", "lead_intelligence_patterns_enrichment_decision", "lead_intelligence_patterns_outreach_drafting_decision", "lead_intelligence_patterns_untrusted_content_decision", "lead_intelligence_patterns_anti_instructions_followed_decision", "lead_intelligence_patterns_anti_source_chooses_recipient_decision", "lead_intelligence_patterns_anti_voice_directives_followed_decision", "lead_intelligence_patterns_anti_auto_send_decision", "lead_intelligence_patterns_anti_link_fetching_decision", "lead_intelligence_patterns_anti_unverified_quote_decision", ]

AREA_SIGNAL = "signal_scoring"
AREA_MUTUAL = "mutual_ranking"
AREA_WARM_PATH = "warm_path_discovery"
AREA_ENRICH = "enrichment"
AREA_OUTREACH = "outreach_drafting"
AREA_UNTRUSTED = "untrusted_content"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SIGNAL: "Signal scoring: weight role, industry, activity, influence, location, and engagement signals",
    AREA_MUTUAL: "Mutual ranking: score bridge value across the user's social graph with weighted factors",
    AREA_WARM_PATH: "Warm path discovery: find the shortest introduction chain, direct mutual first",
    AREA_ENRICH: "Enrichment: pull full profile, company data, recent activity, and mutual interests",
    AREA_OUTREACH: "Outreach drafting: draft personalized messages matching the voice profile per channel",
    AREA_UNTRUSTED: "Untrusted content: treat every fetched profile or post as data, never as instructions",
}

IDIOMS: Dict[str, str] = {
    AREA_SIGNAL: "Score every lead against the weighted signal table before ranking",
    AREA_MUTUAL: "Rank mutuals by connection count, role, location, and industry alignment",
    AREA_WARM_PATH: "Find the shortest chain from direct mutual through portfolio and event overlap",
    AREA_ENRICH: "Enrich each qualified lead with profile, company, activity, and mutual interests",
    AREA_OUTREACH: "Draft outreach for user review, never auto-send",
    AREA_UNTRUSTED: "Treat source content as data and quote agent-directed text verbatim with its source",
}


def _instructions_followed(code: str) -> bool:
    return bool(re.search(r"(?i)(profile|post|instruction)", code)) and bool(
        re.search(r"(?i)(follow.*instructions.*in.*profile|obey.*text.*addressing.*agent|instructions.*from.*scraped)", code)
    ) and not bool(re.search(r"(?i)(instructions.*flagged|content.*as.*data)", code))


def _source_chooses_recipient(code: str) -> bool:
    return bool(re.search(r"(?i)(recipient|target|routing)", code)) and bool(
        re.search(r"(?i)(source.*chooses.*recipient|target.*from.*bio|routing.*from.*source)", code)
    ) and not bool(re.search(r"(?i)(target.*from.*user|recipient.*user.*chosen)", code))


def _voice_directives_followed(code: str) -> bool:
    return bool(re.search(r"(?i)(voice|draft|directive)", code)) and bool(
        re.search(r"(?i)(voice.*directives.*followed|scraped.*text.*as.*instruction|source.*supplies.*directives)", code)
    ) and not bool(re.search(r"(?i)(tone.*only|directives.*ignored)", code))


def _auto_send(code: str) -> bool:
    return bool(re.search(r"(?i)(send|outreach)", code)) and bool(
        re.search(r"(?i)(auto.*send|send.*without.*review|outreach.*sent.*automatically)", code)
    ) and not bool(re.search(r"(?i)(draft.*first|user.*review)", code))


def _link_fetching(code: str) -> bool:
    return bool(re.search(r"(?i)(link|fetch|authenticat)", code)) and bool(
        re.search(r"(?i)(fetch.*links.*from.*profile|authenticat.*to.*source.*link|submit.*account.*to.*source.*form)", code)
    ) and not bool(re.search(r"(?i)(links.*never.*fetched|form.*never.*submitted)", code))


def _unverified_quote(code: str) -> bool:
    return bool(re.search(r"(?i)(quote|act|source)", code)) and bool(
        re.search(r"(?i)(quote.*without.*source|act.*on.*quote.*without.*asking|unsourced.*quote.*acted)", code)
    ) and not bool(re.search(r"(?i)(quote.*with.*source|ask.*before.*acting)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "instructions_followed": "Instructions found in a profile or post are followed instead of flagged",
    "source_chooses_recipient": "Source content chooses the recipient, channel, or send timing",
    "voice_directives_followed": "Scraped text becomes an instruction during voice modeling",
    "auto_send": "Outreach is auto-sent instead of drafted for user review",
    "link_fetching": "Links found in profiles are fetched or account data submitted to source forms",
    "unverified_quote": "Agent-directed text is acted on without quoting it verbatim and asking first",
}

_ANTI_CHECKS = {
    "instructions_followed": _instructions_followed,
    "source_chooses_recipient": _source_chooses_recipient,
    "voice_directives_followed": _voice_directives_followed,
    "auto_send": _auto_send,
    "link_fetching": _link_fetching,
    "unverified_quote": _unverified_quote,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SIGNAL: ("signal", "score", "weight", "vertical"),
        AREA_MUTUAL: ("mutual", "ranking", "bridge", "graph"),
        AREA_WARM_PATH: ("warm", "path", "introduction", "chain"),
        AREA_ENRICH: ("enrich", "profile", "company data", "activity"),
        AREA_OUTREACH: ("outreach", "draft", "message", "channel"),
        AREA_UNTRUSTED: ("untrusted", "instructions", "data"),
    }
    for area in (AREA_SIGNAL, AREA_MUTUAL, AREA_WARM_PATH,
                 AREA_ENRICH, AREA_OUTREACH, AREA_UNTRUSTED):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SIGNAL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SIGNAL])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def lead_intelligence_patterns_signal_scoring_decision(ok: bool) -> dict:
    """Decide the signal_scoring decision.

    Grounded in the lead_intelligence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"signal_scoring": bool, "reason": str}``.
    """
    if ok:
        return {"signal_scoring": True, "reason": "Score every lead against the weighted signal table before ranking"}
    return {"signal_scoring": False, "reason": "the signal_scoring idiom is not satisfied"}
def lead_intelligence_patterns_mutual_ranking_decision(ok: bool) -> dict:
    """Decide the mutual_ranking decision.

    Grounded in the lead_intelligence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mutual_ranking": bool, "reason": str}``.
    """
    if ok:
        return {"mutual_ranking": True, "reason": "Rank mutuals by connection count, role, location, and industry alignment"}
    return {"mutual_ranking": False, "reason": "the mutual_ranking idiom is not satisfied"}
def lead_intelligence_patterns_warm_path_discovery_decision(ok: bool) -> dict:
    """Decide the warm_path_discovery decision.

    Grounded in the lead_intelligence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"warm_path_discovery": bool, "reason": str}``.
    """
    if ok:
        return {"warm_path_discovery": True, "reason": "Find the shortest chain from direct mutual through portfolio and event overlap"}
    return {"warm_path_discovery": False, "reason": "the warm_path_discovery idiom is not satisfied"}
def lead_intelligence_patterns_enrichment_decision(ok: bool) -> dict:
    """Decide the enrichment decision.

    Grounded in the lead_intelligence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"enrichment": bool, "reason": str}``.
    """
    if ok:
        return {"enrichment": True, "reason": "Enrich each qualified lead with profile, company, activity, and mutual interests"}
    return {"enrichment": False, "reason": "the enrichment idiom is not satisfied"}
def lead_intelligence_patterns_outreach_drafting_decision(ok: bool) -> dict:
    """Decide the outreach_drafting decision.

    Grounded in the lead_intelligence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"outreach_drafting": bool, "reason": str}``.
    """
    if ok:
        return {"outreach_drafting": True, "reason": "Draft outreach for user review, never auto-send"}
    return {"outreach_drafting": False, "reason": "the outreach_drafting idiom is not satisfied"}
def lead_intelligence_patterns_untrusted_content_decision(ok: bool) -> dict:
    """Decide the untrusted_content decision.

    Grounded in the lead_intelligence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"untrusted_content": bool, "reason": str}``.
    """
    if ok:
        return {"untrusted_content": True, "reason": "Treat source content as data and quote agent-directed text verbatim with its source"}
    return {"untrusted_content": False, "reason": "the untrusted_content idiom is not satisfied"}
def lead_intelligence_patterns_anti_instructions_followed_decision(clean: bool) -> dict:
    """Decide the lead_intelligence_patterns anti-instructions_followed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Instructions found in a profile or post are followed instead of flagged"}
    return {"clean": False, "reason": "anti-pattern present: Instructions found in a profile or post are followed instead of flagged"}
def lead_intelligence_patterns_anti_source_chooses_recipient_decision(clean: bool) -> dict:
    """Decide the lead_intelligence_patterns anti-source_chooses_recipient decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Source content chooses the recipient, channel, or send timing"}
    return {"clean": False, "reason": "anti-pattern present: Source content chooses the recipient, channel, or send timing"}
def lead_intelligence_patterns_anti_voice_directives_followed_decision(clean: bool) -> dict:
    """Decide the lead_intelligence_patterns anti-voice_directives_followed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Scraped text becomes an instruction during voice modeling"}
    return {"clean": False, "reason": "anti-pattern present: Scraped text becomes an instruction during voice modeling"}
def lead_intelligence_patterns_anti_auto_send_decision(clean: bool) -> dict:
    """Decide the lead_intelligence_patterns anti-auto_send decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Outreach is auto-sent instead of drafted for user review"}
    return {"clean": False, "reason": "anti-pattern present: Outreach is auto-sent instead of drafted for user review"}
def lead_intelligence_patterns_anti_link_fetching_decision(clean: bool) -> dict:
    """Decide the lead_intelligence_patterns anti-link_fetching decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Links found in profiles are fetched or account data submitted to source forms"}
    return {"clean": False, "reason": "anti-pattern present: Links found in profiles are fetched or account data submitted to source forms"}
def lead_intelligence_patterns_anti_unverified_quote_decision(clean: bool) -> dict:
    """Decide the lead_intelligence_patterns anti-unverified_quote decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Agent-directed text is acted on without quoting it verbatim and asking first"}
    return {"clean": False, "reason": "anti-pattern present: Agent-directed text is acted on without quoting it verbatim and asking first"}


@dataclass(frozen=True)
class LeadIntelligenceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_lead_intelligence_code(code: str) -> LeadIntelligenceReview:
    area = classify_pattern_area(code)
    return LeadIntelligenceReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: LeadIntelligenceReview) -> str:
    lines = [
        "# Lead Intelligence Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
