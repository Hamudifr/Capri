"""Foundation models on device patterns core (S596).

Deterministic, stdlib-only model of ECC's `foundation-models-on-device`
skill: Apple's FoundationModels framework for on-device LLM — text
generation, guided generation with @Generable, tool calling, and
snapshot streaming in iOS 26+. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> on-device area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no availability check, context overflow, concurrent
  session, wrong output access, raw string parse, giant prompt);
* ``FoundationModelsOnDeviceReview`` / ``review_foundation_models_on_device_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_AVAILABILITY", "AREA_SESSION", "AREA_GUIDED", "AREA_TOOLS",
    "AREA_STREAMING", "AREA_CONTEXT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FoundationModelsOnDeviceReview", "review_foundation_models_on_device_code",
    "format_review",
]

AREA_AVAILABILITY = "availability_check"
AREA_SESSION = "session_management"
AREA_GUIDED = "guided_generation"
AREA_TOOLS = "tool_calling"
AREA_STREAMING = "snapshot_streaming"
AREA_CONTEXT = "context_budget"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AVAILABILITY: "Availability: check model.availability and handle all unavailability cases before creating a session",
    AREA_SESSION: "Session management: single-turn and multi-turn sessions with instructions",
    AREA_GUIDED: "Guided generation: @Generable types and @Guide constraints for structured output",
    AREA_TOOLS: "Tool calling: Tool protocol with Generable arguments and error handling",
    AREA_STREAMING: "Snapshot streaming: PartiallyGenerated types for real-time structured UI updates",
    AREA_CONTEXT: "Context budget: the 4,096-token limit across instructions, prompt, and output",
}

IDIOMS: Dict[str, str] = {
    AREA_AVAILABILITY: "Always check model.availability and branch on every unavailability case",
    AREA_SESSION: "Reuse sessions for conversation context and set instructions that guide behavior",
    AREA_GUIDED: "Generate @Generable Swift types for structured output instead of raw strings",
    AREA_TOOLS: "Define tools with @Generable arguments and handle ToolCallError cases",
    AREA_STREAMING: "Stream PartiallyGenerated snapshots for real-time UI updates",
    AREA_CONTEXT: "Chunk large inputs to respect the 4,096-token context window",
}


def _no_availability_check(code: str) -> bool:
    return bool(re.search(r"(?i)(session|model|availability|eligible)", code)) and bool(
        re.search(r"(?i)(session.*created.*without.*availability|availability.*check.*skipped|no.*availability.*check|without.*checking.*availability)", code)
    ) and not bool(re.search(r"(?i)(availability.*checked|model.availability.*branch)", code))


def _context_overflow(code: str) -> bool:
    return bool(re.search(r"(?i)(context|token|window|input|4096)", code)) and bool(
        re.search(r"(?i)(context.*overflow|input.*exceeds.*4096|token.*limit.*exceeded|context.*window.*exceed|window.*exceed)", code)
    ) and not bool(re.search(r"(?i)(input.*chunked|token.*budget.*respected)", code))


def _concurrent_session(code: str) -> bool:
    return bool(re.search(r"(?i)(session|request|concurrent|isresponding)", code)) and bool(
        re.search(r"(?i)(concurrent.*request.*on.*session|single.*session.*concurrent|isresponding.*ignored|multiple.*sessions|sessions.*sharing.*one)", code)
    ) and not bool(re.search(r"(?i)(isresponding.*checked|session.*serialized)", code))


def _wrong_output_access(code: str) -> bool:
    return bool(re.search(r"(?i)(response|output|content|access)", code)) and bool(
        re.search(r"(?i)(output.*used.*instead.*of.*content|wrong.*output.*access|.output.*accessed|access.*wrong.*output|wrong.*output.*stream)", code)
    ) and not bool(re.search(r"(?i)(response.content.*used|content.*accessed)", code))


def _raw_string_parse(code: str) -> bool:
    return bool(re.search(r"(?i)(parse|generable|string|structured)", code)) and bool(
        re.search(r"(?i)(raw.*string.*parsed|string.*parsed.*instead.*of.*generable|no.*generable.*used|raw.*string.*parse\b)", code)
    ) and not bool(re.search(r"(?i)(generable.*used|structured.*generation.*used)", code))


def _giant_prompt(code: str) -> bool:
    return bool(re.search(r"(?i)(prompt|multi.?step|logic|chunk)", code)) and bool(
        re.search(r"(?i)(giant.*prompt|multi.?step.*logic.*in.*single.*prompt|one.*huge.*prompt)", code)
    ) and not bool(re.search(r"(?i)(prompts.*split|focused.*prompts.*used)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_availability_check": "Creating a LanguageModelSession without checking model.availability first",
    "context_overflow": "Sending inputs that exceed the 4,096-token context window",
    "concurrent_session": "Sending concurrent requests on a single session without checking isResponding",
    "wrong_output_access": "Accessing response.output instead of response.content",
    "raw_string_parse": "Parsing raw string responses when @Generable structured output applies",
    "giant_prompt": "Building complex multi-step logic into a single prompt instead of focused prompts",
}

_ANTI_CHECKS = {
    "no_availability_check": _no_availability_check,
    "context_overflow": _context_overflow,
    "concurrent_session": _concurrent_session,
    "wrong_output_access": _wrong_output_access,
    "raw_string_parse": _raw_string_parse,
    "giant_prompt": _giant_prompt,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_AVAILABILITY: ("availability", "eligible", "model not ready", "apple intelligence enabled"),
        AREA_SESSION: ("session", "instructions", "multi-turn", "single-turn", "respond"),
        AREA_GUIDED: ("generable", "guide", "structured", "range", "count"),
        AREA_TOOLS: ("tool", "toolcall", "call(arguments", "toolcallerror"),
        AREA_STREAMING: ("stream", "partiallygenerated", "snapshot", "real-time"),
        AREA_CONTEXT: ("context", "token", "4096", "budget", "window"),
    }
    for area in (AREA_AVAILABILITY, AREA_SESSION, AREA_GUIDED,
                 AREA_TOOLS, AREA_STREAMING, AREA_CONTEXT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_AVAILABILITY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_AVAILABILITY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class FoundationModelsOnDeviceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_foundation_models_on_device_code(code: str) -> FoundationModelsOnDeviceReview:
    area = classify_pattern_area(code)
    return FoundationModelsOnDeviceReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FoundationModelsOnDeviceReview) -> str:
    lines = [
        "# Foundation Models On Device Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
