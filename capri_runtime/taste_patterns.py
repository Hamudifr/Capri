"""Deterministic pattern rules for the taste skill (S642).

Adopts the taste ECC skill: a creative-direction layer for music videos
and short-form edits — a named-genre aesthetic vocabulary, mood + color
+ light system, beat-synced editing grammar, and the pipeline chaining
ECC's video skills from b-roll generation to distribution.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_GENRE", "AREA_MOOD", "AREA_PALETTE", "AREA_GRAMMAR",
    "AREA_BEAT", "AREA_PIPELINE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TasteReview", "review_taste_code", "format_review",
]

AREA_GENRE = "genre_selection"
AREA_MOOD = "mood_system"
AREA_PALETTE = "palette_light"
AREA_GRAMMAR = "editing_grammar"
AREA_BEAT = "beat_math"
AREA_PIPELINE = "pipeline_chain"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GENRE: "Genre selection: pick one primary family and at most one accent before the first generation",
    AREA_MOOD: "Mood system: the concrete grade distilled from the strongest reference reels",
    AREA_PALETTE: "Palette and light: one accent per shot, gold in dark frames, iridescence in light frames",
    AREA_GRAMMAR: "Editing grammar: beat-locked cuts, hero-on-black macros, bloom reveals, color-pop, speed-ramps",
    AREA_BEAT: "Beat math: snap every cut to the song's waveform with beat-to-frame constants",
    AREA_PIPELINE: "Pipeline chain: taste decides first, then structure, generate, cut, compose, motion, audio, polish, distribute",
}

IDIOMS: Dict[str, str] = {
    AREA_GENRE: "Pick one primary genre family and at most one accent before rendering",
    AREA_MOOD: "Distill the mood system from the strongest reference reels",
    AREA_PALETTE: "Hold one accent color per shot with gold in dark frames and iridescence in light frames",
    AREA_GRAMMAR: "Apply the editing grammar: beat-locked cuts, hero macros, bloom reveals, color-pop",
    AREA_BEAT: "Snap every hard cut to the beat with the beat math constants",
    AREA_PIPELINE: "Chain the pipeline: taste first, then structure, generate, cut, compose, motion, audio, polish, distribute",
}


def _taste_decided_last(code: str) -> bool:
    return bool(re.search(r"(?i)(taste|direction)", code)) and bool(
        re.search(r"(?i)(taste.*decided.*at.*the.*end|direction.*chosen.*after.*generations|taste.*only.*at.*the.*end)", code)
    ) and not bool(re.search(r"(?i)(taste.*decided.*first|direction.*before.*first.*prompt)", code))


def _coherence_broken(code: str) -> bool:
    return bool(re.search(r"(?i)(coherence|genre|look)", code)) and bool(
        re.search(r"(?i)(coherence.*broken|many.*looks.*instead.*of.*one|incoherent.*mix.*of.*genres)", code)
    ) and not bool(re.search(r"(?i)(one.*look.*across|coherence.*preserved)", code))


def _cut_not_on_beat(code: str) -> bool:
    return bool(re.search(r"(?i)(cut|tempo|beat)", code)) and bool(
        re.search(r"(?i)(cuts.*not.*on.*the.*beat|cut.*lands.*off.*beat|tempo.*section.*without.*beat.*cuts)", code)
    ) and not bool(re.search(r"(?i)(cuts.*on.*the.*beat|beat.*locked)", code))


def _generate_not_edit(code: str) -> bool:
    return bool(re.search(r"(?i)(generate|edit|select)", code)) and bool(
        re.search(r"(?i)(generate.*everything.*instead.*of.*editing|keep.*every.*generation|generate.*not.*thrown.*away)", code)
    ) and not bool(re.search(r"(?i)(generate.*selectively|edit.*ruthlessly|throw.*away.*80)", code))


def _chrome_uncropped(code: str) -> bool:
    return bool(re.search(r"(?i)(chrome|ui|status)", code)) and bool(
        re.search(r"(?i)(ui.*chrome.*uncropped|status.*bar.*left.*in|chrome.*not.*cropped)", code)
    ) and not bool(re.search(r"(?i)(chrome.*cropped|ui.*removed)", code))


def _mixed_aspect(code: str) -> bool:
    return bool(re.search(r"(?i)(aspect|ratio|timeline)", code)) and bool(
        re.search(r"(?i)(mixed.*aspect.*ratios|aspect.*ratios.*mixed.*in.*timeline)", code)
    ) and not bool(re.search(r"(?i)(consistent.*aspect|single.*aspect.*ratio)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "taste_decided_last": "Taste or direction is decided only at the end, after generations and cuts",
    "coherence_broken": "Many looks are mixed instead of one look executed across all shots",
    "cut_not_on_beat": "Cuts do not land on the beat in tempo sections",
    "generate_not_edit": "Everything is generated and kept instead of generating selectively and editing ruthlessly",
    "chrome_uncropped": "UI chrome or status bars are left in the final frame",
    "mixed_aspect": "Mixed aspect ratios are used in one timeline",
}

_ANTI_CHECKS = {
    "taste_decided_last": _taste_decided_last,
    "coherence_broken": _coherence_broken,
    "cut_not_on_beat": _cut_not_on_beat,
    "generate_not_edit": _generate_not_edit,
    "chrome_uncropped": _chrome_uncropped,
    "mixed_aspect": _mixed_aspect,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GENRE: ("genre", "family", "accent"),
        AREA_MOOD: ("mood", "grade", "reference reel"),
        AREA_PALETTE: ("palette", "color", "light", "accent color"),
        AREA_GRAMMAR: ("grammar", "cut", "macro", "bloom", "transition"),
        AREA_BEAT: ("beat", "bpm", "tempo", "frames"),
        AREA_PIPELINE: ("pipeline", "chain", "workflow", "distribution"),
    }
    for area in (AREA_GENRE, AREA_MOOD, AREA_PALETTE, AREA_GRAMMAR,
                 AREA_BEAT, AREA_PIPELINE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GENRE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GENRE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class TasteReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_taste_code(code: str) -> TasteReview:
    area = classify_pattern_area(code)
    return TasteReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: TasteReview) -> str:
    lines = [
        "# Taste Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
