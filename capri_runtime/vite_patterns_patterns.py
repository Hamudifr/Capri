"""Vite Patterns patterns core (S749).

Deterministic, stdlib-only model of ECC's `vite-patterns` skill: Vite build tool patterns for config structure, plugins, environment variables, proxy setup, build optimization, and dependency pre-bundling The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (env_exposed, build_no_typecheck, legacy_bloat, alias_duplication, unexternalized_peers, hot_data_reassign);
* ``VitePatternsReview`` / ``review_vite_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_CONFIG", "AREA_PLUGINS", "AREA_ENV", "AREA_PROXY", "AREA_BUILD", "AREA_PREBUNDLE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "VitePatternsReview", "review_vite_patterns_code", "format_review",
]

AREA_CONFIG = "config_structure"
AREA_PLUGINS = "plugin_management"
AREA_ENV = "env_variables"
AREA_PROXY = "proxy_setup"
AREA_BUILD = "build_optimization"
AREA_PREBUNDLE = "dependency_prebundling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONFIG: 'Config structure: vite.config.ts with loadEnv, conditional config, and key options',
    AREA_PLUGINS: 'Plugin management: essential plugins, custom plugin authoring, and hooks',
    AREA_ENV: 'Environment variables: VITE_ prefix, static inlining, and envPrefix safety',
    AREA_PROXY: 'Proxy setup: the dev server proxy for API backends',
    AREA_BUILD: 'Build optimization: chunks, minification, library mode, and externals',
    AREA_PREBUNDLE: 'Dependency pre-bundling: CJS to ESM conversion, .vite cache, and HMR',
}

IDIOMS: Dict[str, str] = {
    AREA_CONFIG: 'Write a conditional vite.config.ts that loads env by mode and key options',
    AREA_PLUGINS: 'Reach for essential plugins before authoring a custom one',
    AREA_ENV: 'Inline only VITE_ prefixed env vars and never expose unprefixed ones',
    AREA_PROXY: 'Proxy API backends through the Vite dev server',
    AREA_BUILD: 'Optimize the build with code splitting and library mode externals',
    AREA_PREBUNDLE: 'Let dependency pre-bundling convert CJS deps to ESM with a warm cache',
}

ANTI_PATTERNS: Dict[str, str] = {
    'env_exposed': 'All env vars exposed to the client',
    'build_no_typecheck': 'Build assumed to type-check',
    'legacy_bloat': 'Legacy plugin shipped by default',
    'alias_duplication': 'Alias entries duplicating tsconfig paths',
    'unexternalized_peers': 'Peer deps not externalized in library mode',
    'hot_data_reassign': 'HMR data reassigned instead of mutated',
}

def _check_env_exposed(code: str) -> bool:
    if not re.search(r"envPrefix set to empty string exposing all env vars to the client", code, re.IGNORECASE):
        return False
    return not re.search(r"envPrefix set to VITE_ so only prefixed vars reach the client", code, re.IGNORECASE)

def _check_build_no_typecheck(code: str) -> bool:
    if not re.search(r"build assumed to type-check when it only transpiles", code, re.IGNORECASE):
        return False
    return not re.search(r"type checking added through vite-plugin-checker or tsc", code, re.IGNORECASE)

def _check_legacy_bloat(code: str) -> bool:
    if not re.search(r"legacy plugin shipped by default bloating the bundle", code, re.IGNORECASE):
        return False
    return not re.search(r"legacy plugin gated on real analytics", code, re.IGNORECASE)

def _check_alias_duplication(code: str) -> bool:
    if not re.search(r"hand-rolled alias entries duplicating tsconfig.json paths", code, re.IGNORECASE):
        return False
    return not re.search(r"vite-tsconfig-paths used instead of duplicated aliases", code, re.IGNORECASE)

def _check_unexternalized_peers(code: str) -> bool:
    if not re.search(r"peer dependencies not externalized in library mode build", code, re.IGNORECASE):
        return False
    return not re.search(r"peer dependencies externalized in library mode build", code, re.IGNORECASE)

def _check_hot_data_reassign(code: str) -> bool:
    if not re.search(r"import.meta.hot.data reassigned instead of mutated", code, re.IGNORECASE):
        return False
    return not re.search(r"import.meta.hot.data mutated in place for HMR state", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'env_exposed': _check_env_exposed,
    'build_no_typecheck': _check_build_no_typecheck,
    'legacy_bloat': _check_legacy_bloat,
    'alias_duplication': _check_alias_duplication,
    'unexternalized_peers': _check_unexternalized_peers,
    'hot_data_reassign': _check_hot_data_reassign
}

_CLASSIFY_SIGNALS = {
    AREA_CONFIG: ['config structure', 'vite.config', 'loadenv'],
    AREA_PLUGINS: ['plugin management', 'essential plugins', 'custom plugin'],
    AREA_ENV: ['env variables', 'vite_ prefix', 'static inlining'],
    AREA_PROXY: ['proxy setup', 'dev server proxy', 'api backends'],
    AREA_BUILD: ['build optimization', 'code splitting', 'library mode'],
    AREA_PREBUNDLE: ['dependency pre-bundling', 'cjs to esm', 'vite cache'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_CONFIG, AREA_PLUGINS, AREA_ENV, AREA_PROXY, AREA_BUILD, AREA_PREBUNDLE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_CONFIG


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONFIG])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class VitePatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_vite_patterns_code(code: str) -> VitePatternsReview:
    area = classify_pattern_area(code)
    return VitePatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: VitePatternsReview) -> str:
    lines = ["# Vite Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
