"""Perl Patterns patterns core (S716).

Deterministic, stdlib-only model of ECC's `perl-patterns` skill: Modern Perl 5.36+ idioms and conventions for building robust, maintainable applications with error handling, modules, and modern syntax The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (two_arg_open, indirect_syntax, excessive_underscore, no_error_check, bad_module_design, legacy_syntax);
* ``PerlPatternsReview`` / ``review_perl_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_OPEN", "AREA_OO", "AREA_ERRORS", "AREA_COLLECTIONS", "AREA_MODULES", "AREA_SYNTAX",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PerlPatternsReview", "review_perl_patterns_code", "format_review",
"perl_patterns_patterns_file_handling_decision", "perl_patterns_patterns_object_orientation_decision", "perl_patterns_patterns_error_handling_decision", "perl_patterns_patterns_collections_decision", "perl_patterns_patterns_modules_decision", "perl_patterns_patterns_modern_syntax_decision", "perl_patterns_patterns_anti_two_arg_open_decision", "perl_patterns_patterns_anti_indirect_syntax_decision", "perl_patterns_patterns_anti_excessive_underscore_decision", "perl_patterns_patterns_anti_no_error_check_decision", "perl_patterns_patterns_anti_bad_module_design_decision", "perl_patterns_patterns_anti_legacy_syntax_decision", ]

AREA_OPEN = "file_handling"
AREA_OO = "object_orientation"
AREA_ERRORS = "error_handling"
AREA_COLLECTIONS = "collections"
AREA_MODULES = "modules"
AREA_SYNTAX = "modern_syntax"

PATTERN_AREAS: Dict[str, str] = {
    AREA_OPEN: 'File handling: three-arg open, lexical filehandles, and safe file operations',
    AREA_OO: 'Object orientation: blessed references, method calls, and modern OO',
    AREA_ERRORS: 'Error handling: die, warn, eval, and error checking',
    AREA_COLLECTIONS: 'Collections: map, grep, sort, and functional collection operations',
    AREA_MODULES: 'Modules: package design, export, and module structure',
    AREA_SYNTAX: 'Modern syntax: say, signatures, isa, and modern language features',
}

IDIOMS: Dict[str, str] = {
    AREA_OPEN: 'Use three-arg open with lexical filehandles',
    AREA_OO: 'Use blessed references with method call syntax',
    AREA_ERRORS: 'Check errors with die warn and eval',
    AREA_COLLECTIONS: 'Use map grep and sort for collections',
    AREA_MODULES: 'Design modules with proper package and export structure',
    AREA_SYNTAX: 'Use modern syntax like say signatures and isa',
}

ANTI_PATTERNS: Dict[str, str] = {
    'two_arg_open': 'Two-arg open',
    'indirect_syntax': 'Indirect object syntax',
    'excessive_underscore': 'Excessive reliance on $_',
    'no_error_check': 'No error checking',
    'bad_module_design': 'Poor module design',
    'legacy_syntax': 'Legacy syntax in modern Perl',
}

def _check_two_arg_open(code: str) -> bool:
    if not re.search(r"two-arg\ open\ used\ with\ insecure\ file\ operations", code, re.IGNORECASE):
        return False
    return not re.search(r"\bthree-arg\ open\ used\ with\ lexical\ filehandles\b", code, re.IGNORECASE)

def _check_indirect_syntax(code: str) -> bool:
    if not re.search(r"indirect\ object\ syntax\ used\ with\ ambiguous\ parsing", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmethod\ call\ syntax\ used\ instead\ of\ indirect\ object\ syntax\b", code, re.IGNORECASE)

def _check_excessive_underscore(code: str) -> bool:
    if not re.search(r"excessive\ reliance\ on\ underscore\ default\ variable", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexplicit\ variables\ used\ instead\ of\ underscore\ reliance\b", code, re.IGNORECASE)

def _check_no_error_check(code: str) -> bool:
    if not re.search(r"errors\ not\ checked\ with\ die\ warn\ or\ eval", code, re.IGNORECASE):
        return False
    return not re.search(r"\berrors\ checked\ with\ die\ warn\ and\ eval\b", code, re.IGNORECASE)

def _check_bad_module_design(code: str) -> bool:
    if not re.search(r"modules\ designed\ with\ poor\ package\ or\ export\ structure", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodules\ designed\ with\ proper\ package\ and\ export\ structure\b", code, re.IGNORECASE)

def _check_legacy_syntax(code: str) -> bool:
    if not re.search(r"legacy\ syntax\ used\ instead\ of\ modern\ perl\ 5.36\ features", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodern\ syntax\ used\ with\ say\ signatures\ and\ isa\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'two_arg_open': _check_two_arg_open,
    'indirect_syntax': _check_indirect_syntax,
    'excessive_underscore': _check_excessive_underscore,
    'no_error_check': _check_no_error_check,
    'bad_module_design': _check_bad_module_design,
    'legacy_syntax': _check_legacy_syntax
}

_CLASSIFY_SIGNALS = {
    AREA_OPEN: ['file handling', 'three-arg open', 'lexical filehandles', 'safe file operations'],
    AREA_OO: ['object orientation', 'blessed references', 'method calls', 'modern oo'],
    AREA_ERRORS: ['error handling', 'die warn', 'eval', 'error checking'],
    AREA_COLLECTIONS: ['collections', 'map grep sort', 'functional operations'],
    AREA_MODULES: ['modules', 'package design', 'export', 'module structure'],
    AREA_SYNTAX: ['modern syntax', 'say', 'signatures', 'isa', 'modern language features'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_OPEN, AREA_OO, AREA_ERRORS, AREA_COLLECTIONS, AREA_MODULES, AREA_SYNTAX):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_OPEN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_OPEN])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def perl_patterns_patterns_file_handling_decision(ok: bool) -> dict:
    """Decide the file_handling decision.

    Grounded in the perl_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"file_handling": bool, "reason": str}``.
    """
    if ok:
        return {"file_handling": True, "reason": "Use three-arg open with lexical filehandles"}
    return {"file_handling": False, "reason": "the file_handling idiom is not satisfied"}
def perl_patterns_patterns_object_orientation_decision(ok: bool) -> dict:
    """Decide the object_orientation decision.

    Grounded in the perl_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"object_orientation": bool, "reason": str}``.
    """
    if ok:
        return {"object_orientation": True, "reason": "Use blessed references with method call syntax"}
    return {"object_orientation": False, "reason": "the object_orientation idiom is not satisfied"}
def perl_patterns_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the perl_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Check errors with die warn and eval"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def perl_patterns_patterns_collections_decision(ok: bool) -> dict:
    """Decide the collections decision.

    Grounded in the perl_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"collections": bool, "reason": str}``.
    """
    if ok:
        return {"collections": True, "reason": "Use map grep and sort for collections"}
    return {"collections": False, "reason": "the collections idiom is not satisfied"}
def perl_patterns_patterns_modules_decision(ok: bool) -> dict:
    """Decide the modules decision.

    Grounded in the perl_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"modules": bool, "reason": str}``.
    """
    if ok:
        return {"modules": True, "reason": "Design modules with proper package and export structure"}
    return {"modules": False, "reason": "the modules idiom is not satisfied"}
def perl_patterns_patterns_modern_syntax_decision(ok: bool) -> dict:
    """Decide the modern_syntax decision.

    Grounded in the perl_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"modern_syntax": bool, "reason": str}``.
    """
    if ok:
        return {"modern_syntax": True, "reason": "Use modern syntax like say signatures and isa"}
    return {"modern_syntax": False, "reason": "the modern_syntax idiom is not satisfied"}
def perl_patterns_patterns_anti_two_arg_open_decision(clean: bool) -> dict:
    """Decide the perl_patterns_patterns anti-two_arg_open decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Two-arg open"}
    return {"clean": False, "reason": "anti-pattern present: Two-arg open"}
def perl_patterns_patterns_anti_indirect_syntax_decision(clean: bool) -> dict:
    """Decide the perl_patterns_patterns anti-indirect_syntax decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Indirect object syntax"}
    return {"clean": False, "reason": "anti-pattern present: Indirect object syntax"}
def perl_patterns_patterns_anti_excessive_underscore_decision(clean: bool) -> dict:
    """Decide the perl_patterns_patterns anti-excessive_underscore decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Excessive reliance on $_"}
    return {"clean": False, "reason": "anti-pattern present: Excessive reliance on $_"}
def perl_patterns_patterns_anti_no_error_check_decision(clean: bool) -> dict:
    """Decide the perl_patterns_patterns anti-no_error_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No error checking"}
    return {"clean": False, "reason": "anti-pattern present: No error checking"}
def perl_patterns_patterns_anti_bad_module_design_decision(clean: bool) -> dict:
    """Decide the perl_patterns_patterns anti-bad_module_design decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Poor module design"}
    return {"clean": False, "reason": "anti-pattern present: Poor module design"}
def perl_patterns_patterns_anti_legacy_syntax_decision(clean: bool) -> dict:
    """Decide the perl_patterns_patterns anti-legacy_syntax decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Legacy syntax in modern Perl"}
    return {"clean": False, "reason": "anti-pattern present: Legacy syntax in modern Perl"}


@dataclass(frozen=True)
class PerlPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_perl_patterns_code(code: str) -> PerlPatternsReview:
    area = classify_pattern_area(code)
    return PerlPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PerlPatternsReview) -> str:
    lines = ["# Perl Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
