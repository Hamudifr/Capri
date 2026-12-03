"""Deterministic pattern rules for the terminal-opener skill (S646).

Adopts the terminal-opener ECC skill: opening an executable and its
argument array in a visible terminal window through a reusable,
shell-free launch plan with dry-run, JSON, capability detection,
detached fallback, and standalone recovery modes.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_PLAN", "AREA_SPAWN", "AREA_DRYRUN", "AREA_DETECT",
    "AREA_FALLBACK", "AREA_RECOVERY",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TerminalOpenerReview", "review_terminal_opener_code", "format_review",
]

AREA_PLAN = "launch_plan"
AREA_SPAWN = "shell_free_spawn"
AREA_DRYRUN = "dry_run_json"
AREA_DETECT = "capability_detect"
AREA_FALLBACK = "detached_fallback"
AREA_RECOVERY = "recovery_mode"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PLAN: "Launch plan: a reusable plan preserving the executable and every argument as separate entries",
    AREA_SPAWN: "Shell-free spawn: every spawn keeps shell: false and never interpolates a shell command string",
    AREA_DRYRUN: "Dry-run JSON: inspect the exact executable, argv, cwd, and adapter without opening a window",
    AREA_DETECT: "Capability detection: probe terminal availability and follow the returned action",
    AREA_FALLBACK: "Detached fallback: fall back to a detached start process when the mux is unavailable",
    AREA_RECOVERY: "Recovery mode: standalone recovery with skip-config when user config or mux state interferes",
}

IDIOMS: Dict[str, str] = {
    AREA_PLAN: "Preserve the executable and arguments as separate entries in a reusable launch plan",
    AREA_SPAWN: "Spawn with shell: false and never interpolate a shell command string",
    AREA_DRYRUN: "Inspect the exact plan with dry-run JSON before opening anything",
    AREA_DETECT: "Probe terminal availability and follow the returned action",
    AREA_FALLBACK: "Fall back to a detached start process when the mux is unavailable",
    AREA_RECOVERY: "Use standalone recovery mode when user config or mux state interferes",
}


def _shell_interpolation_launch(code: str) -> bool:
    return bool(re.search(r"(?i)(spawn|launch|command)", code)) and bool(
        re.search(r"(?i)(shell.*interpolation|command.*string.*interpolated|shell.?true.*spawn)", code)
    ) and not bool(re.search(r"(?i)(shell.*false|shell.free)", code))


def _launch_without_review(code: str) -> bool:
    return bool(re.search(r"(?i)(launch|argv|review)", code)) and bool(
        re.search(r"(?i)(launch.*without.*review|launch.*before.*argv.*reviewed|real.*window.*without.*request)", code)
    ) and not bool(re.search(r"(?i)(argv.*reviewed|--launch.*after.*review)", code))


def _env_filter_assumed(code: str) -> bool:
    return bool(re.search(r"(?i)(environment|secret|filter)", code)) and bool(
        re.search(r"(?i)(environment.*filter.*assumed|secrets.*filtered.*assumed|env.*filtered.*by.*launcher)", code)
    ) and not bool(re.search(r"(?i)(environment.*not.*filtered|launcher.*does.*not.*filter)", code))


def _unsupported_terminal_exec(code: str) -> bool:
    return bool(re.search(r"(?i)(terminal|adapter|unsupported)", code)) and bool(
        re.search(r"(?i)(unsupported.*terminal.*executed|unsupported.*adapter.*run|terminal.*executed.*despite.*unsupported)", code)
    ) and not bool(re.search(r"(?i)(unsupported.*as.*plan|unsupported.*not.*executed)", code))


def _mux_failure_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(mux|fallback)", code)) and bool(
        re.search(r"(?i)(mux.*failure.*ignored|mux.*failure.*not.*diagnosed|fallback.*without.*diagnosis)", code)
    ) and not bool(re.search(r"(?i)(mux.*failure.*read|fallback.*diagnosed)", code))


def _plan_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(plan|dry.?run|inspect)", code)) and bool(
        re.search(r"(?i)(plan.*skipped|dry.?run.*skipped|inspection.*skipped.*before.*launch)", code)
    ) and not bool(re.search(r"(?i)(plan.*inspected|dry.?run.*used)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "shell_interpolation_launch": "A shell command string is interpolated instead of a shell-free spawn",
    "launch_without_review": "A real window is launched without the argv being reviewed",
    "env_filter_assumed": "The launcher's environment filtering is assumed when it does not filter",
    "unsupported_terminal_exec": "An unsupported terminal adapter is executed instead of planned",
    "mux_failure_ignored": "The mux failure is ignored without diagnosing why the mux path failed",
    "plan_skipped": "The dry-run plan and inspection are skipped before launch",
}

_ANTI_CHECKS = {
    "shell_interpolation_launch": _shell_interpolation_launch,
    "launch_without_review": _launch_without_review,
    "env_filter_assumed": _env_filter_assumed,
    "unsupported_terminal_exec": _unsupported_terminal_exec,
    "mux_failure_ignored": _mux_failure_ignored,
    "plan_skipped": _plan_skipped,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PLAN: ("plan", "launch", "argv", "argument"),
        AREA_SPAWN: ("spawn", "shell", "process"),
        AREA_DRYRUN: ("dry.run", "json", "inspect"),
        AREA_DETECT: ("detect", "capability", "probe", "availability"),
        AREA_FALLBACK: ("fallback", "detached", "mux"),
        AREA_RECOVERY: ("recovery", "recover", "standalone", "skip.config"),
    }
    for area in (AREA_PLAN, AREA_SPAWN, AREA_DRYRUN, AREA_DETECT,
                 AREA_FALLBACK, AREA_RECOVERY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PLAN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PLAN])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class TerminalOpenerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_terminal_opener_code(code: str) -> TerminalOpenerReview:
    area = classify_pattern_area(code)
    return TerminalOpenerReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: TerminalOpenerReview) -> str:
    lines = [
        "# Terminal Opener Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
