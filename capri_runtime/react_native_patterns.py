"""React Native / Expo patterns core (S412).

Deterministic, stdlib-only model of ECC's `react-native-patterns` skill:
React Native and Expo app patterns — Expo Router navigation, state
separation (server/client/route/form), TanStack Query data fetching with
Zod, performant lists, NativeWind/StyleSheet styling, native APIs, and
secure storage. The skill ships TSX examples; the adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (unvirtualized lists, server state copied into a client
  store, tokens in AsyncStorage, unvalidated route params, inline style
  objects on hot paths, secrets shipped in the bundle);
* ``ReactNativeReview`` / ``review_reactnative_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The React Native runtime is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_NAVIGATION", "AREA_STATE", "AREA_DATA", "AREA_LISTS",
    "AREA_STYLING", "AREA_NATIVE", "AREA_SECURE", "AREA_FORMS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ReactNativeReview", "review_reactnative_code", "format_review",
]

AREA_NAVIGATION = "navigation"
AREA_STATE = "state_separation"
AREA_DATA = "data_fetching"
AREA_LISTS = "lists"
AREA_STYLING = "styling"
AREA_NATIVE = "native_apis"
AREA_SECURE = "secure_storage"
AREA_FORMS = "forms"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NAVIGATION: "Expo Router file-based routing, route params, navigation",
    AREA_STATE: "server/client/route/form state separation, stores",
    AREA_DATA: "TanStack Query data fetching, Zod validation at the boundary",
    AREA_LISTS: "FlatList/FlashList virtualization, memoized renderItem",
    AREA_STYLING: "StyleSheet.create, NativeWind utility classes",
    AREA_NATIVE: "expo-* native APIs, hooks, effect cleanup",
    AREA_SECURE: "expo-secure-store tokens, AsyncStorage for non-secrets",
    AREA_FORMS: "React Hook Form, Zod resolver, form state",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_NAVIGATION: "Keep route files thin and validate route params with Zod before use",
    AREA_STATE: "Keep each concern in its own home; let the server-cache library own remote data",
    AREA_DATA: "Use TanStack Query for server state and validate responses with Zod at the boundary",
    AREA_LISTS: "Virtualize long lists with FlatList/FlashList and memoize renderItem",
    AREA_STYLING: "Pick one styling system (StyleSheet.create or NativeWind) and stay consistent",
    AREA_NATIVE: "Wrap native API calls in use* hooks and always clean up effects",
    AREA_SECURE: "Store tokens in expo-secure-store; use AsyncStorage only for non-secrets",
    AREA_FORMS: "Use React Hook Form with a Zod resolver for validated form state",
}

# Anti-pattern -> detection predicate over code text.
def _unvirtualized_list(code: str) -> bool:
    return bool(re.search(r"<ScrollView\b[^>]*>\s*\{.*\.map\s*\(", code, re.IGNORECASE | re.DOTALL))


def _server_state_in_client_store(code: str) -> bool:
    return bool(re.search(r"(getUsers|fetch|api\.\w+|getOrders|loadData)\s*\(", code, re.IGNORECASE)) and bool(
        re.search(r"setUsers|setState|set\s*\(\s*\{[^}]*\}|create\s*\(\s*\(set", code, re.IGNORECASE)
    ) and not bool(re.search(r"useQuery|useMutation|queryFn|@tanstack", code, re.IGNORECASE))


def _token_in_asyncstorage(code: str) -> bool:
    return bool(re.search(r"AsyncStorage\.(setItem|getItem)\s*\(\s*['\"](auth_token|token|password|secret|api_key)", code, re.IGNORECASE))


def _unvalidated_route_params(code: str) -> bool:
    return bool(re.search(r"useLocalSearchParams\s*\(", code, re.IGNORECASE)) and not bool(
        re.search(r"safeParse|Zod|zod|parse\s*\(|Params\.", code, re.IGNORECASE)
    )


def _inline_style_hot_path(code: str) -> bool:
    return bool(re.search(r"style\s*=\s*\{\s*\{", code, re.IGNORECASE)) and bool(
        re.search(r"<View|<Text|<ScrollView|<FlatList", code, re.IGNORECASE)
    )


def _secret_in_bundle(code: str) -> bool:
    return bool(re.search(
        r"(STRIPE_SECRET|api_secret|api_key|secret_key|private_key)\s*=\s*['\"][A-Za-z0-9_\-]{12,}['\"]",
        code, re.IGNORECASE,
    ))


ANTI_PATTERNS: Dict[str, str] = {
    "unvirtualized_list": "large array mapped inside a ScrollView instead of a virtualized list",
    "server_state_in_client_store": "server data copied into a client store (two sources of truth)",
    "token_in_asyncstorage": "tokens stored in AsyncStorage instead of expo-secure-store",
    "unvalidated_route_params": "deep-link/route params used without Zod validation",
    "inline_style_hot_path": "inline style object recreated every render on a hot path",
    "secret_in_bundle": "a real secret shipped in the client bundle",
}
_ANTI_CHECKS = {
    "unvirtualized_list": _unvirtualized_list,
    "server_state_in_client_store": _server_state_in_client_store,
    "token_in_asyncstorage": _token_in_asyncstorage,
    "unvalidated_route_params": _unvalidated_route_params,
    "inline_style_hot_path": _inline_style_hot_path,
    "secret_in_bundle": _secret_in_bundle,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a React Native pattern area.

    Matches keyword signals; defaults to navigation for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_NAVIGATION: ("navigation", "expo router", "route", "route params", "deep link", "router", "app/"),
        AREA_STATE: ("state separation", "server state", "client state", "ui state", "local state", "zustand", "jotai", "context"),
        AREA_DATA: ("data fetching", "tanstack query", "usequery", "usemutation", "zod parse", "zod schema", "zod.infer", "api call", "api response", "api.get", "server cache"),
        AREA_LISTS: ("list", "flatlist", "flashlist", "virtualize", "renderitem", "scrollview"),
        AREA_STYLING: ("styling", "stylesheet", "nativewind", "className", "style", "utility class"),
        AREA_NATIVE: ("native api", "expo-location", "expo-camera", "useeffect", "subscription", "native module"),
        AREA_SECURE: ("secure storage", "secure-store", "expo-secure-store", "asyncstorage", "token storage", "keychain"),
        AREA_FORMS: ("form", "react hook form", "useform", "zod resolver", "form state", "controller"),
    }
    for area in (AREA_NAVIGATION, AREA_STATE, AREA_DATA, AREA_LISTS,
                 AREA_STYLING, AREA_NATIVE, AREA_SECURE, AREA_FORMS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_NAVIGATION


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_NAVIGATION])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented React Native anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ReactNativeReview:
    """A deterministic React Native code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_reactnative_code(code: str) -> ReactNativeReview:
    """Review React Native code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return ReactNativeReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ReactNativeReview) -> str:
    """Render the React Native code review report."""
    lines = ["# React Native Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
