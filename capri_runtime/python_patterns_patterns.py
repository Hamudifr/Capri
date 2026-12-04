"""Python Patterns patterns core (S721).

Deterministic, stdlib-only model of ECC's `python-patterns` skill: Pythonic idioms, PEP 8 standards, type hints, error handling, context managers, comprehensions, and memory practices for robust Python applications The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (mutable_default, type_equality, none_equality, star_imports, bare_except, string_concat_loop);
* ``PythonPatternsReview`` / ``review_python_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_READABILITY", "AREA_TYPING", "AREA_ERRORS", "AREA_CONTEXT", "AREA_COMPREHENSIONS", "AREA_MEMORY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PythonPatternsReview", "review_python_patterns_code", "format_review",
"python_patterns_patterns_readability_decision", "python_patterns_patterns_type_hints_decision", "python_patterns_patterns_error_handling_decision", "python_patterns_patterns_context_managers_decision", "python_patterns_patterns_comprehensions_decision", "python_patterns_patterns_memory_performance_decision", "python_patterns_patterns_anti_mutable_default_decision", "python_patterns_patterns_anti_type_equality_decision", "python_patterns_patterns_anti_none_equality_decision", "python_patterns_patterns_anti_star_imports_decision", "python_patterns_patterns_anti_bare_except_decision", "python_patterns_patterns_anti_string_concat_loop_decision", ]

AREA_READABILITY = "readability"
AREA_TYPING = "type_hints"
AREA_ERRORS = "error_handling"
AREA_CONTEXT = "context_managers"
AREA_COMPREHENSIONS = "comprehensions"
AREA_MEMORY = "memory_performance"

PATTERN_AREAS: Dict[str, str] = {
    AREA_READABILITY: 'Readability: explicit code, EAFP style, and clarity over cleverness',
    AREA_TYPING: 'Type hints: annotations, modern built-in generics, type aliases, and protocols',
    AREA_ERRORS: 'Error handling: specific exceptions, exception chaining, and custom hierarchies',
    AREA_CONTEXT: 'Context managers: with-statement resource management and custom context managers',
    AREA_COMPREHENSIONS: 'Comprehensions: list, generator, and dict comprehensions with lazy evaluation',
    AREA_MEMORY: 'Memory and performance: slots, generators for large data, and efficient string building',
}

IDIOMS: Dict[str, str] = {
    AREA_READABILITY: 'Prefer readable explicit code and EAFP over LBYL cleverness',
    AREA_TYPING: 'Annotate signatures with modern type hints and use protocols for duck typing',
    AREA_ERRORS: 'Catch specific exceptions chain them with raise from and build a custom hierarchy',
    AREA_CONTEXT: 'Manage resources with with statements and context managers',
    AREA_COMPREHENSIONS: 'Use comprehensions for simple transforms and generators for lazy large data',
    AREA_MEMORY: 'Use slots for memory and join instead of loop concatenation',
}

ANTI_PATTERNS: Dict[str, str] = {
    'mutable_default': 'Mutable default arguments',
    'type_equality': 'type() equality checks',
    'none_equality': '== None comparisons',
    'star_imports': 'from module import *',
    'bare_except': 'Bare except clauses',
    'string_concat_loop': 'String concatenation in loops',
}

def _check_mutable_default(code: str) -> bool:
    if not re.search(r"mutable\ default\ arguments\ used\ in\ function\ signatures", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdefault\ arguments\ initialized\ to\ None\ in\ function\ signatures\b", code, re.IGNORECASE)

def _check_type_equality(code: str) -> bool:
    if not re.search(r"type\ comparison\ with\ type\ equality\ instead\ of\ isinstance", code, re.IGNORECASE):
        return False
    return not re.search(r"\bisinstance\ checks\ used\ instead\ of\ type\ equality\b", code, re.IGNORECASE)

def _check_none_equality(code: str) -> bool:
    if not re.search(r"value\ compared\ to\ none\ with\ equality\ operator", code, re.IGNORECASE):
        return False
    return not re.search(r"\bvalue\ checked\ with\ is\ none\b", code, re.IGNORECASE)

def _check_star_imports(code: str) -> bool:
    if not re.search(r"star\ imports\ from\ modules\ instead\ of\ explicit\ imports", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexplicit\ imports\ used\ instead\ of\ star\ imports\b", code, re.IGNORECASE)

def _check_bare_except(code: str) -> bool:
    if not re.search(r"bare\ except\ clauses\ swallowing\ errors\ silently", code, re.IGNORECASE):
        return False
    return not re.search(r"\bspecific\ exceptions\ caught\ instead\ of\ bare\ except\b", code, re.IGNORECASE)

def _check_string_concat_loop(code: str) -> bool:
    if not re.search(r"string\ concatenation\ built\ in\ loops\ instead\ of\ join", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstrings\ joined\ instead\ of\ concatenated\ in\ loops\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'mutable_default': _check_mutable_default,
    'type_equality': _check_type_equality,
    'none_equality': _check_none_equality,
    'star_imports': _check_star_imports,
    'bare_except': _check_bare_except,
    'string_concat_loop': _check_string_concat_loop
}

_CLASSIFY_SIGNALS = {
    AREA_READABILITY: ['readability', 'explicit code', 'eafp'],
    AREA_TYPING: ['type hints', 'annotations', 'type aliases'],
    AREA_ERRORS: ['error handling', 'specific exceptions', 'exception chaining'],
    AREA_CONTEXT: ['context managers', 'with statements', 'custom managers'],
    AREA_COMPREHENSIONS: ['comprehensions', 'generator expressions', 'lazy evaluation'],
    AREA_MEMORY: ['memory and performance', 'slots', 'string concatenation'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_READABILITY, AREA_TYPING, AREA_ERRORS, AREA_CONTEXT, AREA_COMPREHENSIONS, AREA_MEMORY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_READABILITY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_READABILITY])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def python_patterns_patterns_readability_decision(ok: bool) -> dict:
    """Decide the readability decision.

    Grounded in the python_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"readability": bool, "reason": str}``.
    """
    if ok:
        return {"readability": True, "reason": "Prefer readable explicit code and EAFP over LBYL cleverness"}
    return {"readability": False, "reason": "the readability idiom is not satisfied"}
def python_patterns_patterns_type_hints_decision(ok: bool) -> dict:
    """Decide the type_hints decision.

    Grounded in the python_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"type_hints": bool, "reason": str}``.
    """
    if ok:
        return {"type_hints": True, "reason": "Annotate signatures with modern type hints and use protocols for duck typing"}
    return {"type_hints": False, "reason": "the type_hints idiom is not satisfied"}
def python_patterns_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the python_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Catch specific exceptions chain them with raise from and build a custom hierarchy"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def python_patterns_patterns_context_managers_decision(ok: bool) -> dict:
    """Decide the context_managers decision.

    Grounded in the python_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"context_managers": bool, "reason": str}``.
    """
    if ok:
        return {"context_managers": True, "reason": "Manage resources with with statements and context managers"}
    return {"context_managers": False, "reason": "the context_managers idiom is not satisfied"}
def python_patterns_patterns_comprehensions_decision(ok: bool) -> dict:
    """Decide the comprehensions decision.

    Grounded in the python_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"comprehensions": bool, "reason": str}``.
    """
    if ok:
        return {"comprehensions": True, "reason": "Use comprehensions for simple transforms and generators for lazy large data"}
    return {"comprehensions": False, "reason": "the comprehensions idiom is not satisfied"}
def python_patterns_patterns_memory_performance_decision(ok: bool) -> dict:
    """Decide the memory_performance decision.

    Grounded in the python_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory_performance": bool, "reason": str}``.
    """
    if ok:
        return {"memory_performance": True, "reason": "Use slots for memory and join instead of loop concatenation"}
    return {"memory_performance": False, "reason": "the memory_performance idiom is not satisfied"}
def python_patterns_patterns_anti_mutable_default_decision(clean: bool) -> dict:
    """Decide the python_patterns_patterns anti-mutable_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutable default arguments"}
    return {"clean": False, "reason": "anti-pattern present: Mutable default arguments"}
def python_patterns_patterns_anti_type_equality_decision(clean: bool) -> dict:
    """Decide the python_patterns_patterns anti-type_equality decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: type() equality checks"}
    return {"clean": False, "reason": "anti-pattern present: type() equality checks"}
def python_patterns_patterns_anti_none_equality_decision(clean: bool) -> dict:
    """Decide the python_patterns_patterns anti-none_equality decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: == None comparisons"}
    return {"clean": False, "reason": "anti-pattern present: == None comparisons"}
def python_patterns_patterns_anti_star_imports_decision(clean: bool) -> dict:
    """Decide the python_patterns_patterns anti-star_imports decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: from module import *"}
    return {"clean": False, "reason": "anti-pattern present: from module import *"}
def python_patterns_patterns_anti_bare_except_decision(clean: bool) -> dict:
    """Decide the python_patterns_patterns anti-bare_except decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Bare except clauses"}
    return {"clean": False, "reason": "anti-pattern present: Bare except clauses"}
def python_patterns_patterns_anti_string_concat_loop_decision(clean: bool) -> dict:
    """Decide the python_patterns_patterns anti-string_concat_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: String concatenation in loops"}
    return {"clean": False, "reason": "anti-pattern present: String concatenation in loops"}


@dataclass(frozen=True)
class PythonPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_python_patterns_code(code: str) -> PythonPatternsReview:
    area = classify_pattern_area(code)
    return PythonPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PythonPatternsReview) -> str:
    lines = ["# Python Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
