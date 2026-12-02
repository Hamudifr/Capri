"""Vite build-tool patterns core (S389).

Deterministic, stdlib-only model of ECC's `vite-patterns` skill: Vite
configuration, plugins, HMR, environment variables, proxy setup, build
optimization, library mode, SSR externals, and dependency pre-bundling. The
skill ships config examples, tables, and anti-patterns; the adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Vite pattern
  area a concern or config snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (empty envPrefix, require() in ESM source, chunk-per-package
  splitting, missing peer externals in library mode, deprecated esbuild
  minifier, reassigning import.meta.hot.data);
* ``ViteReview`` / ``review_vite_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Vite build is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONFIG", "AREA_PLUGINS", "AREA_HMR", "AREA_ENV", "AREA_PROXY",
    "AREA_BUILD", "AREA_LIB", "AREA_SSR", "AREA_OPTDEPS", "AREA_PERFORMANCE",
    "AREA_SECURITY", "AREA_PITFALLS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ViteReview", "review_vite_code", "format_review",
]

AREA_CONFIG = "config"
AREA_PLUGINS = "plugins"
AREA_HMR = "hmr"
AREA_ENV = "environment_variables"
AREA_PROXY = "server_proxy"
AREA_BUILD = "build_optimization"
AREA_LIB = "library_mode"
AREA_SSR = "ssr"
AREA_OPTDEPS = "dependency_prebundling"
AREA_PERFORMANCE = "performance"
AREA_SECURITY = "security"
AREA_PITFALLS = "common_pitfalls"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONFIG: "vite.config.ts structure, defineConfig, conditional config",
    AREA_PLUGINS: "essential and custom plugins, hooks, virtual modules",
    AREA_HMR: "import.meta.hot, hot.data persistence, dispose",
    AREA_ENV: ".env files, VITE_ prefix, loadEnv, client-side access",
    AREA_PROXY: "server.proxy for API backends, WebSocket proxying",
    AREA_BUILD: "manual chunks, minification, sourcemaps, output",
    AREA_LIB: "build.lib, externals, type emission for npm packages",
    AREA_SSR: "ssr.external/noExternal/target for SSR bundles",
    AREA_OPTDEPS: "optimizeDeps include/exclude/force pre-bundling",
    AREA_PERFORMANCE: "barrel files, import extensions, warmup, profiling",
    AREA_SECURITY: "VITE_ is not a security boundary, sourcemaps, gitignore",
    AREA_PITFALLS: "dev vs build, stale chunks, Docker, monorepo fs.allow",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_CONFIG: "Use defineConfig with loadEnv for conditional config and resolve.alias via tsconfig paths",
    AREA_PLUGINS: "Reach for well-maintained plugins first; add vite-plugin-checker for type-checking and keep custom plugins inline until reused",
    AREA_HMR: "Persist HMR state by mutating import.meta.hot.data (never reassign) and clean up with hot.dispose",
    AREA_ENV: "Expose only VITE_-prefixed public vars to clients; use loadEnv with an explicit prefix list in config",
    AREA_PROXY: "Configure server.proxy with changeOrigin and rewrite for backend routing; add ws:true for WebSockets",
    AREA_BUILD: "Split vendor bundles with object-form manualChunks; keep sourcemap off in production",
    AREA_LIB: "Use build.lib with every peer dependency externalized and emit types via vite-plugin-dts",
    AREA_SSR: "Set ssr.external/noExternal to fix SSR dep breakage; prefer a framework over bare createServer",
    AREA_OPTDEPS: "Use optimizeDeps.include for CJS interop deps and force re-optimize only for temporary debugging",
    AREA_PERFORMANCE: "Avoid barrel files, use explicit import extensions, warm up hot-path routes, profile with vite --profile",
    AREA_SECURITY: "Never put secrets in VITE_ vars; disable production sourcemaps; gitignore .env.local and dist",
    AREA_PITFALLS: "Verify with vite build && vite preview, keep old dist assets during rollouts, bind host:true in containers",
}

# Anti-pattern -> detection predicate over code text.
def _empty_envprefix(code: str) -> bool:
    return bool(re.search(r"envPrefix\s*:\s*['\"]\s*['\"]", code))


def _require_in_esm(code: str) -> bool:
    return bool(re.search(r"(?<![\w.])require\s*\(", code))


def _chunk_per_package(code: str) -> bool:
    return "manualChunks" in code and bool(
        re.search(r"id\.split\s*\(\s*['\"]node_modules", code)
    )


def _missing_peer_external(code: str) -> bool:
    has_lib = "build.lib" in code or bool(re.search(r"lib\s*:\s*\{", code))
    return has_lib and "external" not in code


def _deprecated_esbuild_minify(code: str) -> bool:
    return bool(re.search(r"minify\s*:\s*['\"]esbuild['\"]", code))


def _reassign_hot_data(code: str) -> bool:
    return bool(re.search(r"import\.meta\.hot\.data\s*=", code))


ANTI_PATTERNS: Dict[str, str] = {
    "empty_envprefix": "envPrefix set to '' exposing all env vars (including secrets) to the client",
    "require_in_esm": "require() used in application source (Vite is ESM-first)",
    "chunk_per_package": "manualChunks splitting every node_module into its own chunk",
    "missing_peer_external": "build.lib without externalizing peer dependencies",
    "deprecated_esbuild_minify": "deprecated esbuild minifier instead of oxc/terser",
    "reassign_hot_data": "reassigning import.meta.hot.data instead of mutating properties",
}
_ANTI_CHECKS = {
    "empty_envprefix": _empty_envprefix,
    "require_in_esm": _require_in_esm,
    "chunk_per_package": _chunk_per_package,
    "missing_peer_external": _missing_peer_external,
    "deprecated_esbuild_minify": _deprecated_esbuild_minify,
    "reassign_hot_data": _reassign_hot_data,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or config snippet into a Vite pattern area.

    Matches keyword signals; defaults to config for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_CONFIG: ("config", "vite.config", "defineconfig", "conditional config", "resolve.alias", "root"),
        AREA_PLUGINS: ("plugin", "vite-plugin", "hooks", "virtual module", "transform", "enforce"),
        AREA_HMR: ("hmr", "hot update", "import.meta.hot", "hot.data", "dispose"),
        AREA_ENV: ("environment variable", "env var", ".env", "vite_", "loadenv", "import.meta.env"),
        AREA_PROXY: ("proxy", "server.proxy", "changeorigin", "rewrite", "websocket"),
        AREA_BUILD: ("build optimization", "manualchunks", "minify", "sourcemap", "outdir"),
        AREA_LIB: ("library mode", "build.lib", "npm package", "fileName", "emit declaration"),
        AREA_SSR: ("ssr", "ssr.external", "noexternal", "createServer", "middlewareMode"),
        AREA_OPTDEPS: ("pre-bundling", "prebundling", "optimizedeps", "optimize deps", "cjs interop"),
        AREA_PERFORMANCE: ("performance", "barrel file", "import extension", "warmup", "profiling", "slow dev"),
        AREA_SECURITY: ("security", "secret", "vite_ is not", "source map leak", "gitignore"),
        AREA_PITFALLS: ("pitfall", "dev does not match build", "stale chunk", "docker", "container", "monorepo", "fs.allow"),
    }
    for area in (AREA_CONFIG, AREA_PLUGINS, AREA_HMR, AREA_ENV, AREA_PROXY,
                 AREA_BUILD, AREA_LIB, AREA_SSR, AREA_OPTDEPS, AREA_PERFORMANCE,
                 AREA_SECURITY, AREA_PITFALLS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONFIG


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_CONFIG])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Vite anti-patterns in config/code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ViteReview:
    """A deterministic Vite config/code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_vite_code(code: str) -> ViteReview:
    """Review Vite config/code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return ViteReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ViteReview) -> str:
    """Render the Vite review report."""
    lines = ["# Vite Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
