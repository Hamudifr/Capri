"""Deterministic pattern rules for the generating-python-installer skill (S601).

Adopts the generating-python-installer ECC skill: commercial-grade Python
installer packaging with Nuitka optimization, dist slimming, and Inno Setup.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_PARAMS", "AREA_BUILD_CHECK", "AREA_COMPILE", "AREA_EXCLUSION",
    "AREA_SLIM", "AREA_PACKAGING",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GeneratingPythonInstallerReview", "review_generating_python_installer_code",
    "format_review",
"generating_python_installer_patterns_param_confirmation_decision", "generating_python_installer_patterns_build_check_decision", "generating_python_installer_patterns_compile_optimization_decision", "generating_python_installer_patterns_module_exclusion_decision", "generating_python_installer_patterns_dist_slimming_decision", "generating_python_installer_patterns_installer_packaging_decision", "generating_python_installer_patterns_anti_default_params_used_decision", "generating_python_installer_patterns_anti_black_window_kept_decision", "generating_python_installer_patterns_anti_bloat_included_decision", "generating_python_installer_patterns_anti_upx_compression_decision", "generating_python_installer_patterns_anti_arch_mismatch_decision", "generating_python_installer_patterns_anti_dll_unchecked_decision", ]

AREA_PARAMS = "param_confirmation"
AREA_BUILD_CHECK = "build_check"
AREA_COMPILE = "compile_optimization"
AREA_EXCLUSION = "module_exclusion"
AREA_SLIM = "dist_slimming"
AREA_PACKAGING = "installer_packaging"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PARAMS: "Param confirmation: confirm every packaging parameter with the user, never auto-fill",
    AREA_BUILD_CHECK: "Build check: verify console mode, LTO, and VC++ runtime before packaging",
    AREA_COMPILE: "Compile optimization: Nuitka flags like lto, anti-bloat plugin, and 32-bit choice",
    AREA_EXCLUSION: "Module exclusion: exclude unneeded GUI/heavy modules from the bundle",
    AREA_SLIM: "Dist slimming: strip debug symbols, type hints, caches, and tests from dist",
    AREA_PACKAGING: "Packaging: Inno Setup installer with full metadata, compression, and cleanup",
}

IDIOMS: Dict[str, str] = {
    AREA_PARAMS: "Ask for each packaging parameter and wait for explicit confirmation before proceeding",
    AREA_BUILD_CHECK: "Confirm the dist was built with console disabled, LTO, and runtime libraries included",
    AREA_COMPILE: "Apply lto, anti-bloat, and the right bitness to shrink the bundle",
    AREA_EXCLUSION: "Exclude WebEngine, 3D, and Charts modules the app never uses",
    AREA_SLIM: "Strip debug symbols, pyi, caches, and tests from the dist folder",
    AREA_PACKAGING: "Package with Inno Setup metadata, LZMA2 compression, and clean uninstall",
}


def _default_params_used(code: str) -> bool:
    return bool(re.search(r"(?i)(param|app name|version|publisher)", code)) and bool(
        re.search(r"(?i)(default.*param|auto.*fill.*param|param.*without.*confirm|skip.*confirmation)", code)
    ) and not bool(re.search(r"(?i)(param.*confirmed|user.*confirmed.*each)", code))


def _black_window_kept(code: str) -> bool:
    return bool(re.search(r"(?i)(console|window|nuitka)", code)) and bool(
        re.search(r"(?i)(console.*not.*disabled|black.*window|windows-console.*missing)", code)
    ) and not bool(re.search(r"(?i)(console-mode.*disable|console.*disabled)", code))


def _bloat_included(code: str) -> bool:
    return bool(re.search(r"(?i)(bundle|dist|module)", code)) and bool(
        re.search(r"(?i)(include.*webengine|include.*3d.*module|bloat.*included|no.*exclusion)", code)
    ) and not bool(re.search(r"(?i)(module.*excluded|webengine.*excluded|anti-bloat.*enabled)", code))


def _upx_compression(code: str) -> bool:
    return bool(re.search(r"(?i)(upx|compress)", code)) and bool(
        re.search(r"(?i)(upx.*enabled|upx.*compression|upx.*flag)", code)
    ) and not bool(re.search(r"(?i)(upx.*avoid|no.*upx)", code))


def _arch_mismatch(code: str) -> bool:
    return bool(re.search(r"(?i)(arch|bit|install)", code)) and bool(
        re.search(r"(?i)(arch.*mismatch|64.*bit.*installer.*32.*build|wrong.*arch)", code)
    ) and not bool(re.search(r"(?i)(arch.*matched|arch.*verified)", code))


def _dll_unchecked(code: str) -> bool:
    return bool(re.search(r"(?i)(dll|runtime|dependency)", code)) and bool(
        re.search(r"(?i)(dll.*not.*analyzed|runtime.*missing.*check|dll.*skipped)", code)
    ) and not bool(re.search(r"(?i)(dll.*analyzed|runtime.*verified)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "default_params_used": "Packaging parameters are auto-filled with defaults instead of confirmed with the user",
    "black_window_kept": "Dist was built without disabling the console window",
    "bloat_included": "Heavy modules like WebEngine or 3D are bundled without exclusion",
    "upx_compression": "UPX compression is used, risking antivirus false positives",
    "arch_mismatch": "Installer architecture does not match the built application bitness",
    "dll_unchecked": "DLL and runtime dependencies are shipped without analysis",
}

_ANTI_CHECKS = {
    "default_params_used": _default_params_used,
    "black_window_kept": _black_window_kept,
    "bloat_included": _bloat_included,
    "upx_compression": _upx_compression,
    "arch_mismatch": _arch_mismatch,
    "dll_unchecked": _dll_unchecked,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PARAMS: ("param", "confirm", "app name", "version", "publisher"),
        AREA_BUILD_CHECK: ("build check", "console", "lto", "runtime"),
        AREA_COMPILE: ("compile", "nuitka", "lto", "anti-bloat", "32-bit"),
        AREA_EXCLUSION: ("exclu", "webengine", "module", "qt"),
        AREA_SLIM: ("slim", "strip", "pdb", "pycache", "dist cleanup"),
        AREA_PACKAGING: ("inno", "installer", "package", "setup"),
    }
    for area in (AREA_PARAMS, AREA_BUILD_CHECK, AREA_COMPILE,
                 AREA_EXCLUSION, AREA_SLIM, AREA_PACKAGING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PARAMS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PARAMS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def generating_python_installer_patterns_param_confirmation_decision(ok: bool) -> dict:
    """Decide the param_confirmation decision.

    Grounded in the generating_python_installer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"param_confirmation": bool, "reason": str}``.
    """
    if ok:
        return {"param_confirmation": True, "reason": "Ask for each packaging parameter and wait for explicit confirmation before proceeding"}
    return {"param_confirmation": False, "reason": "the param_confirmation idiom is not satisfied"}
def generating_python_installer_patterns_build_check_decision(ok: bool) -> dict:
    """Decide the build_check decision.

    Grounded in the generating_python_installer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"build_check": bool, "reason": str}``.
    """
    if ok:
        return {"build_check": True, "reason": "Confirm the dist was built with console disabled, LTO, and runtime libraries included"}
    return {"build_check": False, "reason": "the build_check idiom is not satisfied"}
def generating_python_installer_patterns_compile_optimization_decision(ok: bool) -> dict:
    """Decide the compile_optimization decision.

    Grounded in the generating_python_installer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compile_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"compile_optimization": True, "reason": "Apply lto, anti-bloat, and the right bitness to shrink the bundle"}
    return {"compile_optimization": False, "reason": "the compile_optimization idiom is not satisfied"}
def generating_python_installer_patterns_module_exclusion_decision(ok: bool) -> dict:
    """Decide the module_exclusion decision.

    Grounded in the generating_python_installer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"module_exclusion": bool, "reason": str}``.
    """
    if ok:
        return {"module_exclusion": True, "reason": "Exclude WebEngine, 3D, and Charts modules the app never uses"}
    return {"module_exclusion": False, "reason": "the module_exclusion idiom is not satisfied"}
def generating_python_installer_patterns_dist_slimming_decision(ok: bool) -> dict:
    """Decide the dist_slimming decision.

    Grounded in the generating_python_installer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dist_slimming": bool, "reason": str}``.
    """
    if ok:
        return {"dist_slimming": True, "reason": "Strip debug symbols, pyi, caches, and tests from the dist folder"}
    return {"dist_slimming": False, "reason": "the dist_slimming idiom is not satisfied"}
def generating_python_installer_patterns_installer_packaging_decision(ok: bool) -> dict:
    """Decide the installer_packaging decision.

    Grounded in the generating_python_installer_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"installer_packaging": bool, "reason": str}``.
    """
    if ok:
        return {"installer_packaging": True, "reason": "Package with Inno Setup metadata, LZMA2 compression, and clean uninstall"}
    return {"installer_packaging": False, "reason": "the installer_packaging idiom is not satisfied"}
def generating_python_installer_patterns_anti_default_params_used_decision(clean: bool) -> dict:
    """Decide the generating_python_installer_patterns anti-default_params_used decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Packaging parameters are auto-filled with defaults instead of confirmed with the user"}
    return {"clean": False, "reason": "anti-pattern present: Packaging parameters are auto-filled with defaults instead of confirmed with the user"}
def generating_python_installer_patterns_anti_black_window_kept_decision(clean: bool) -> dict:
    """Decide the generating_python_installer_patterns anti-black_window_kept decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dist was built without disabling the console window"}
    return {"clean": False, "reason": "anti-pattern present: Dist was built without disabling the console window"}
def generating_python_installer_patterns_anti_bloat_included_decision(clean: bool) -> dict:
    """Decide the generating_python_installer_patterns anti-bloat_included decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Heavy modules like WebEngine or 3D are bundled without exclusion"}
    return {"clean": False, "reason": "anti-pattern present: Heavy modules like WebEngine or 3D are bundled without exclusion"}
def generating_python_installer_patterns_anti_upx_compression_decision(clean: bool) -> dict:
    """Decide the generating_python_installer_patterns anti-upx_compression decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: UPX compression is used, risking antivirus false positives"}
    return {"clean": False, "reason": "anti-pattern present: UPX compression is used, risking antivirus false positives"}
def generating_python_installer_patterns_anti_arch_mismatch_decision(clean: bool) -> dict:
    """Decide the generating_python_installer_patterns anti-arch_mismatch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Installer architecture does not match the built application bitness"}
    return {"clean": False, "reason": "anti-pattern present: Installer architecture does not match the built application bitness"}
def generating_python_installer_patterns_anti_dll_unchecked_decision(clean: bool) -> dict:
    """Decide the generating_python_installer_patterns anti-dll_unchecked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: DLL and runtime dependencies are shipped without analysis"}
    return {"clean": False, "reason": "anti-pattern present: DLL and runtime dependencies are shipped without analysis"}


@dataclass(frozen=True)
class GeneratingPythonInstallerReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_generating_python_installer_code(code: str) -> GeneratingPythonInstallerReview:
    area = classify_pattern_area(code)
    return GeneratingPythonInstallerReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: GeneratingPythonInstallerReview) -> str:
    lines = [
        "# Generating Python Installer Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
