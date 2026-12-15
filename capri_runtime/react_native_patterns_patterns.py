"""React Native Patterns patterns core (S726).

Deterministic, stdlib-only model of ECC's `react-native-patterns` skill: React Native and Expo app patterns covering Expo Router navigation, state separation, TanStack Query with Zod, virtualized lists, styling, and native APIs The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (web_patterns_in_rn, unvalidated_params, duplicated_server_state, effect_fetching, map_in_scrollview, inline_style_objects);
* ``ReactNativePatternsReview`` / ``review_react_native_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_NAV", "AREA_STATE", "AREA_DATA", "AREA_LISTS", "AREA_STYLING", "AREA_NATIVE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ReactNativePatternsReview", "review_react_native_patterns_code", "format_review",
"react_native_patterns_patterns_navigation_decision", "react_native_patterns_patterns_state_separation_decision", "react_native_patterns_patterns_data_fetching_decision", "react_native_patterns_patterns_lists_performance_decision", "react_native_patterns_patterns_styling_system_decision", "react_native_patterns_patterns_native_apis_decision", "react_native_patterns_patterns_anti_web_patterns_in_rn_decision", "react_native_patterns_patterns_anti_unvalidated_params_decision", "react_native_patterns_patterns_anti_duplicated_server_state_decision", "react_native_patterns_patterns_anti_effect_fetching_decision", "react_native_patterns_patterns_anti_map_in_scrollview_decision", "react_native_patterns_patterns_anti_inline_style_objects_decision", ]

AREA_NAV = "navigation"
AREA_STATE = "state_separation"
AREA_DATA = "data_fetching"
AREA_LISTS = "lists_performance"
AREA_STYLING = "styling_system"
AREA_NATIVE = "native_apis"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NAV: 'Navigation: Expo Router file-based routes with validated route params',
    AREA_STATE: 'State separation: server cache, client store, route params, and form state in their own homes',
    AREA_DATA: 'Data fetching: TanStack Query with Zod validation at the boundary',
    AREA_LISTS: 'Lists performance: FlatList and FlashList virtualization for long lists',
    AREA_STYLING: 'Styling system: StyleSheet or NativeWind picked once and applied consistently',
    AREA_NATIVE: 'Native APIs: expo modules, secure storage, and native device access',
}

IDIOMS: Dict[str, str] = {
    AREA_NAV: 'Keep route files thin and validate route params with Zod before use',
    AREA_STATE: 'Give each state concern its own home and avoid duplicating server data in client stores',
    AREA_DATA: 'Fetch with a cache library and validate responses with Zod at the boundary',
    AREA_LISTS: 'Virtualize long lists with FlatList or FlashList and memoize render items',
    AREA_STYLING: 'Pick one styling system and use StyleSheet.create or utility classes consistently',
    AREA_NATIVE: 'Use expo modules for device APIs and expo-secure-store for secrets',
}

ANTI_PATTERNS: Dict[str, str] = {
    'web_patterns_in_rn': 'Web DOM patterns in React Native',
    'unvalidated_params': 'Unvalidated route params',
    'duplicated_server_state': 'Server data duplicated into client stores',
    'effect_fetching': 'Fetch inside useEffect',
    'map_in_scrollview': 'Mapping big arrays in ScrollView',
    'inline_style_objects': 'Inline style objects on hot paths',
}

def _check_web_patterns_in_rn(code: str) -> bool:
    if not re.search(r"web\ dom\ patterns\ like\ div\ and\ url\ state\ used\ in\ react\ native", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnative\ primitives\ and\ expo\ router\ used\ instead\ of\ web\ dom\ patterns\b", code, re.IGNORECASE)

def _check_unvalidated_params(code: str) -> bool:
    if not re.search(r"route\ params\ used\ without\ validation", code, re.IGNORECASE):
        return False
    return not re.search(r"\broute\ params\ validated\ with\ zod\ before\ use\b", code, re.IGNORECASE)

def _check_duplicated_server_state(code: str) -> bool:
    if not re.search(r"server\ data\ duplicated\ into\ client\ state\ stores", code, re.IGNORECASE):
        return False
    return not re.search(r"\bserver\ data\ kept\ in\ the\ cache\ library\ without\ client\ duplication\b", code, re.IGNORECASE)

def _check_effect_fetching(code: str) -> bool:
    if not re.search(r"data\ fetching\ performed\ inside\ use\ effect\ instead\ of\ a\ cache\ library", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdata\ fetching\ performed\ through\ a\ cache\ library\b", code, re.IGNORECASE)

def _check_map_in_scrollview(code: str) -> bool:
    if not re.search(r"large\ arrays\ mapped\ inside\ a\ scrollview\ instead\ of\ virtualized", code, re.IGNORECASE):
        return False
    return not re.search(r"\blarge\ arrays\ virtualized\ with\ flatlist\ instead\ of\ mapped\ in\ a\ scrollview\b", code, re.IGNORECASE)

def _check_inline_style_objects(code: str) -> bool:
    if not re.search(r"inline\ style\ objects\ built\ in\ jsx\ on\ hot\ paths", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstyles\ defined\ once\ in\ stylesheet\ create\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'web_patterns_in_rn': _check_web_patterns_in_rn,
    'unvalidated_params': _check_unvalidated_params,
    'duplicated_server_state': _check_duplicated_server_state,
    'effect_fetching': _check_effect_fetching,
    'map_in_scrollview': _check_map_in_scrollview,
    'inline_style_objects': _check_inline_style_objects
}

_CLASSIFY_SIGNALS = {
    AREA_NAV: ['navigation', 'expo router', 'route params'],
    AREA_STATE: ['state separation', 'server state', 'client state'],
    AREA_DATA: ['data fetching', 'tanstack query', 'zod validation'],
    AREA_LISTS: ['lists performance', 'flatlist', 'virtualized lists'],
    AREA_STYLING: ['styling system', 'stylesheet', 'nativewind'],
    AREA_NATIVE: ['native apis', 'expo modules', 'secure store'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_NAV, AREA_STATE, AREA_DATA, AREA_LISTS, AREA_STYLING, AREA_NATIVE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_NAV


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_NAV])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def react_native_patterns_patterns_navigation_decision(ok: bool) -> dict:
    """Decide the navigation decision.

    Grounded in the react_native_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"navigation": bool, "reason": str}``.
    """
    if ok:
        return {"navigation": True, "reason": "Keep route files thin and validate route params with Zod before use"}
    return {"navigation": False, "reason": "the navigation idiom is not satisfied"}
def react_native_patterns_patterns_state_separation_decision(ok: bool) -> dict:
    """Decide the state_separation decision.

    Grounded in the react_native_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_separation": bool, "reason": str}``.
    """
    if ok:
        return {"state_separation": True, "reason": "Give each state concern its own home and avoid duplicating server data in client stores"}
    return {"state_separation": False, "reason": "the state_separation idiom is not satisfied"}
def react_native_patterns_patterns_data_fetching_decision(ok: bool) -> dict:
    """Decide the data_fetching decision.

    Grounded in the react_native_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_fetching": bool, "reason": str}``.
    """
    if ok:
        return {"data_fetching": True, "reason": "Fetch with a cache library and validate responses with Zod at the boundary"}
    return {"data_fetching": False, "reason": "the data_fetching idiom is not satisfied"}
def react_native_patterns_patterns_lists_performance_decision(ok: bool) -> dict:
    """Decide the lists_performance decision.

    Grounded in the react_native_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lists_performance": bool, "reason": str}``.
    """
    if ok:
        return {"lists_performance": True, "reason": "Virtualize long lists with FlatList or FlashList and memoize render items"}
    return {"lists_performance": False, "reason": "the lists_performance idiom is not satisfied"}
def react_native_patterns_patterns_styling_system_decision(ok: bool) -> dict:
    """Decide the styling_system decision.

    Grounded in the react_native_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"styling_system": bool, "reason": str}``.
    """
    if ok:
        return {"styling_system": True, "reason": "Pick one styling system and use StyleSheet.create or utility classes consistently"}
    return {"styling_system": False, "reason": "the styling_system idiom is not satisfied"}
def react_native_patterns_patterns_native_apis_decision(ok: bool) -> dict:
    """Decide the native_apis decision.

    Grounded in the react_native_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"native_apis": bool, "reason": str}``.
    """
    if ok:
        return {"native_apis": True, "reason": "Use expo modules for device APIs and expo-secure-store for secrets"}
    return {"native_apis": False, "reason": "the native_apis idiom is not satisfied"}
def react_native_patterns_patterns_anti_web_patterns_in_rn_decision(clean: bool) -> dict:
    """Decide the react_native_patterns_patterns anti-web_patterns_in_rn decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Web DOM patterns in React Native"}
    return {"clean": False, "reason": "anti-pattern present: Web DOM patterns in React Native"}
def react_native_patterns_patterns_anti_unvalidated_params_decision(clean: bool) -> dict:
    """Decide the react_native_patterns_patterns anti-unvalidated_params decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unvalidated route params"}
    return {"clean": False, "reason": "anti-pattern present: Unvalidated route params"}
def react_native_patterns_patterns_anti_duplicated_server_state_decision(clean: bool) -> dict:
    """Decide the react_native_patterns_patterns anti-duplicated_server_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Server data duplicated into client stores"}
    return {"clean": False, "reason": "anti-pattern present: Server data duplicated into client stores"}
def react_native_patterns_patterns_anti_effect_fetching_decision(clean: bool) -> dict:
    """Decide the react_native_patterns_patterns anti-effect_fetching decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Fetch inside useEffect"}
    return {"clean": False, "reason": "anti-pattern present: Fetch inside useEffect"}
def react_native_patterns_patterns_anti_map_in_scrollview_decision(clean: bool) -> dict:
    """Decide the react_native_patterns_patterns anti-map_in_scrollview decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mapping big arrays in ScrollView"}
    return {"clean": False, "reason": "anti-pattern present: Mapping big arrays in ScrollView"}
def react_native_patterns_patterns_anti_inline_style_objects_decision(clean: bool) -> dict:
    """Decide the react_native_patterns_patterns anti-inline_style_objects decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inline style objects on hot paths"}
    return {"clean": False, "reason": "anti-pattern present: Inline style objects on hot paths"}


@dataclass(frozen=True)
class ReactNativePatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_react_native_patterns_code(code: str) -> ReactNativePatternsReview:
    area = classify_pattern_area(code)
    return ReactNativePatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ReactNativePatternsReview) -> str:
    lines = ["# React Native Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
