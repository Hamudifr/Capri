"""Deterministic pattern rules for the seo skill (S635).

Adopts the seo ECC skill: a learnable, LLM-validated, sequential SEO
workflow — research, intent, structure, optimisation, validation, and
analytics — optimized for one source of truth (MDX content).
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_RESEARCH", "AREA_INTENT", "AREA_STRUCTURE", "AREA_OPTIMISE",
    "AREA_VALIDATE", "AREA_ANALYTICS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SeoReview", "review_seo_code", "format_review",
]

AREA_RESEARCH = "keyword_research"
AREA_INTENT = "intent_mapping"
AREA_STRUCTURE = "content_structure"
AREA_OPTIMISE = "on_page_optimisation"
AREA_VALIDATE = "technical_validation"
AREA_ANALYTICS = "analytics_measurement"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RESEARCH: "Keyword research: cluster topics by authority and relevance before writing",
    AREA_INTENT: "Intent mapping: map the primary intent type — informational, navigational, transactional",
    AREA_STRUCTURE: "Content structure: document, page, or anchor-nav blueprints for MDX content",
    AREA_OPTIMISE: "On-page optimisation: primary keyword in title, H1, first 100 words, and internal links",
    AREA_VALIDATE: "Technical validation: schema, page experience, and deploy checks before publishing",
    AREA_ANALYTICS: "Analytics measurement: tracking, dashboards, and data-driven iteration loops",
}

IDIOMS: Dict[str, str] = {
    AREA_RESEARCH: "Cluster topics by authority and relevance before writing anything",
    AREA_INTENT: "Map the primary search intent before choosing keywords",
    AREA_STRUCTURE: "Design a document or page blueprint that matches the intent",
    AREA_OPTIMISE: "Place the primary keyword in title, H1, first words, and internal links",
    AREA_VALIDATE: "Validate schema, page experience, and technical checks before publishing",
    AREA_ANALYTICS: "Measure with analytics and iterate on the data loop",
}


def _keyword_stuffing(code: str) -> bool:
    return bool(re.search(r"(?i)(keyword|optimis|seo)", code)) and bool(
        re.search(r"(?i)(keyword.*stuffing|keyword.*repeated.*beyond.*limit|keyword.*density.*forced)", code)
    ) and not bool(re.search(r"(?i)(natural.*keyword.*use|semantic.*usage)", code))


def _content_not_mapped_to_intent(code: str) -> bool:
    return bool(re.search(r"(?i)(content|intent|keyword)", code)) and bool(
        re.search(r"(?i)(content.*not.*mapped.*to.*intent|intent.*mapping.*skipped|keywords.*without.*intent)", code)
    ) and not bool(re.search(r"(?i)(intent.*mapped|content.*mapped.*to.*intent)", code))


def _hashed_metrics(code: str) -> bool:
    return bool(re.search(r"(?i)(metric|analytics|rank)", code)) and bool(
        re.search(r"(?i)(hashed.*metrics|metric.*buckets.*hidden|metric.*label.*discarded)", code)
    ) and not bool(re.search(r"(?i)(metric.*label.*preserved|metrics.*visible)", code))


def _thin_content_padded(code: str) -> bool:
    return bool(re.search(r"(?i)(content|padding|length)", code)) and bool(
        re.search(r"(?i)(thin.*content.*padded|content.*padded.*to.*hit.*length|padding.*for.*length)", code)
    ) and not bool(re.search(r"(?i)(substantive.*content|substance.*prioritized)", code))


def _schema_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(schema|validat|structured)", code)) and bool(
        re.search(r"(?i)(schema.*skipped|structured.*data.*ignored|technical.*validation.*skipped)", code)
    ) and not bool(re.search(r"(?i)(schema.*validated|structured.*data.*checked)", code))


def _rank_chasing_priority(code: str) -> bool:
    return bool(re.search(r"(?i)(rank|traffic|strategy)", code)) and bool(
        re.search(r"(?i)(rank.*chasing.*as.*priority|traffic.*count.*as.*sole.*goal|rankings.*prioritized.*over.*conversion)", code)
    ) and not bool(re.search(r"(?i)(intent.*and.*quality.*first|quality.*prioritized)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "keyword_stuffing": "The primary keyword is repeated beyond a natural usage density",
    "content_not_mapped_to_intent": "Content is produced without mapping it to search intent",
    "hashed_metrics": "Ranking and traffic metrics are bucketed or hashed so labels are lost",
    "thin_content_padded": "Thin content is padded to hit length targets",
    "schema_skipped": "Structured data and technical validation are skipped before publishing",
    "rank_chasing_priority": "Rankings or raw traffic are prioritized over intent and quality",
}

_ANTI_CHECKS = {
    "keyword_stuffing": _keyword_stuffing,
    "content_not_mapped_to_intent": _content_not_mapped_to_intent,
    "hashed_metrics": _hashed_metrics,
    "thin_content_padded": _thin_content_padded,
    "schema_skipped": _schema_skipped,
    "rank_chasing_priority": _rank_chasing_priority,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RESEARCH: ("research", "keyword", "cluster"),
        AREA_INTENT: ("intent", "mapping", "transactional", "informational"),
        AREA_STRUCTURE: ("structure", "blueprint", "mdx", "architecture"),
        AREA_OPTIMISE: ("optimis", "optimization", "on.page", "h1", "title"),
        AREA_VALIDATE: ("validat", "schema", "technical", "check"),
        AREA_ANALYTICS: ("analytics", "measurement", "dashboard", "tracking"),
    }
    for area in (AREA_RESEARCH, AREA_INTENT, AREA_STRUCTURE, AREA_OPTIMISE,
                 AREA_VALIDATE, AREA_ANALYTICS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RESEARCH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RESEARCH])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class SeoReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_seo_code(code: str) -> SeoReview:
    area = classify_pattern_area(code)
    return SeoReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: SeoReview) -> str:
    lines = [
        "# SEO Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
