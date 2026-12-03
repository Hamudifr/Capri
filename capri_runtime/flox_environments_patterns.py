"""Flox environments patterns core (S594).

Deterministic, stdlib-only model of ECC's `flox-environments` skill:
creating reproducible, cross-platform (macOS/Linux) development
environments with Flox, a declarative Nix-based environment manager —
manifest structure, package installation, hooks, profile, services, and
environment sharing. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> environment area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (absolute paths, exit in hook, secrets in manifest,
  slow hook, user command in hook, env not committed);
* ``FloxEnvironmentsReview`` / ``review_flox_environments_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_MANIFEST", "AREA_PACKAGES", "AREA_HOOKS", "AREA_PROFILE",
    "AREA_SERVICES", "AREA_SHARING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FloxEnvironmentsReview", "review_flox_environments_code",
    "format_review",
]

AREA_MANIFEST = "manifest_structure"
AREA_PACKAGES = "package_installation"
AREA_HOOKS = "hooks"
AREA_PROFILE = "profile"
AREA_SERVICES = "services"
AREA_SHARING = "environment_sharing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MANIFEST: "Manifest structure: .flox/env/manifest.toml with install, vars, hook, profile, and options sections",
    AREA_PACKAGES: "Package installation: search, version pinning, platform-specific packages, and conflict resolution",
    AREA_HOOKS: "Hooks: non-interactive, fast, idempotent on-activate setup scripts",
    AREA_PROFILE: "Profile: interactive shell functions and aliases for user-invokable commands",
    AREA_SERVICES: "Services: local services like PostgreSQL and Redis declared in the manifest",
    AREA_SHARING: "Sharing: commit .flox/ to git, push to FloxHub, and compose with includes",
}

IDIOMS: Dict[str, str] = {
    AREA_MANIFEST: "Define the environment in a single manifest and commit it to the repo",
    AREA_PACKAGES: "Pin versions and use priority or pkg-group when packages conflict",
    AREA_HOOKS: "Keep hooks fast and idempotent, using return instead of exit",
    AREA_PROFILE: "Put user-invokable functions in the profile, not in hooks",
    AREA_SERVICES: "Declare local services in the manifest and start them explicitly",
    AREA_SHARING: "Share environments through git and FloxHub, composing with includes",
}


def _absolute_paths(code: str) -> bool:
    return bool(re.search(r"(?i)(path|var|manifest)", code)) and bool(
        re.search(r"(?i)(absolute.*path.*in.*vars|hardcoded.*absolute.*path|user.*path.*in.*manifest)", code)
    ) and not bool(re.search(r"(?i)(flox.*env.*variables.*used|project.*root.*variable)", code))


def _exit_in_hook(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|exit|return)", code)) and bool(
        re.search(r"(?i)(exit.*in.*hook|hook.*uses.*exit|exit.*kills.*shell)", code)
    ) and not bool(re.search(r"(?i)(return.*used.*in.*hook|hook.*returns)", code))


def _secrets_in_manifest(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|key|manifest|commit)", code)) and bool(
        re.search(r"(?i)(secrets.*in.*manifest|api.*key.*in.*manifest|secret.*committed.*to.*git)", code)
    ) and not bool(re.search(r"(?i)(secrets.*passed.*at.*runtime|manifest.*free.*of.*secrets)", code))


def _slow_hook(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|slow|idempot)", code)) and bool(
        re.search(r"(?i)(slow.*hook.*without.*idempotency|hook.*reinstalls.*every.*activation|no.*idempotency.*guard)", code)
    ) and not bool(re.search(r"(?i)(idempotency.*guard.*used|hook.*guarded)", code))


def _user_cmd_in_hook(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|profile|command|user)", code)) and bool(
        re.search(r"(?i)(user.*command.*in.*hook|command.*in.*hook.*not.*profile)", code)
    ) and not bool(re.search(r"(?i)(profile.*used.*for.*user.*commands|hook.*setup.*only)", code))


def _env_not_committed(code: str) -> bool:
    return bool(re.search(r"(?i)(commit|git|share|manifest)", code)) and bool(
        re.search(r"(?i)(environment.*not.*committed|manifest.*not.*committed.*to.*git|flox.*not.*tracked)", code)
    ) and not bool(re.search(r"(?i)(.flox.*committed|manifest.*tracked.*in.*git)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "absolute_paths": "Storing absolute user paths in manifest vars instead of Flox environment variables",
    "exit_in_hook": "Using exit in an on-activate hook, killing the shell",
    "secrets_in_manifest": "Storing API keys or secrets in the manifest, which is committed to git",
    "slow_hook": "Running slow hooks without idempotency guards, reinstalling every activation",
    "user_cmd_in_hook": "Putting user-invokable commands in hooks instead of the profile",
    "env_not_committed": "Creating a Flox environment without committing .flox/ so it does not reproduce",
}

_ANTI_CHECKS = {
    "absolute_paths": _absolute_paths,
    "exit_in_hook": _exit_in_hook,
    "secrets_in_manifest": _secrets_in_manifest,
    "slow_hook": _slow_hook,
    "user_cmd_in_hook": _user_cmd_in_hook,
    "env_not_committed": _env_not_committed,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_MANIFEST: ("manifest", "structure", "toml", "section", "options"),
        AREA_PACKAGES: ("package", "install", "pin", "version", "conflict", "priority"),
        AREA_HOOKS: ("hook", "on-activate", "setup", "idempotent"),
        AREA_PROFILE: ("profile", "alias", "function", "shell", "interactive"),
        AREA_SERVICES: ("service", "postgres", "redis", "database", "start-services"),
        AREA_SHARING: ("share", "floxhub", "commit", "include", "push"),
    }
    for area in (AREA_MANIFEST, AREA_PACKAGES, AREA_HOOKS,
                 AREA_PROFILE, AREA_SERVICES, AREA_SHARING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MANIFEST


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MANIFEST])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class FloxEnvironmentsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_flox_environments_code(code: str) -> FloxEnvironmentsReview:
    area = classify_pattern_area(code)
    return FloxEnvironmentsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FloxEnvironmentsReview) -> str:
    lines = [
        "# Flox Environments Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
