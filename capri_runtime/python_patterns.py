"""Python development patterns core (S378).

Deterministic, stdlib-only model of ECC's python-patterns skill: Pythonic
idioms, PEP 8 standards, type hints, and best practices for robust, efficient,
maintainable Python. The skill ships code examples, an idiom table, and
anti-patterns; the adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Python pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended idiom for an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (mutable default args, type() checks, == None, import *,
  bare except);
* ``PythonReview`` / ``review_python_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The linter/type-checker execution is external; classification and detection
are fully deterministic and testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_EXCEPTIONS", "AREA_RESOURCES", "AREA_COMPREHENSIONS", "AREA_TYPING",
    "AREA_DATA", "AREA_CONCURRENCY", "AREA_PACKAGE", "AREA_MEMORY",
    "AREA_READABILITY",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "detect_anti_pattern",
    "PythonReview",
    "review_python_code",
    "format_review",
"python_patterns_exceptions_decision", "python_patterns_resource_management_decision", "python_patterns_comprehensions_decision", "python_patterns_typing_decision", "python_patterns_data_classes_decision", "python_patterns_concurrency_decision", "python_patterns_package_organization_decision", "python_patterns_memory_decision", "python_patterns_readability_decision", "python_patterns_anti_mutable_default_arg_decision", "python_patterns_anti_type_check_with_type_decision", "python_patterns_anti_compare_none_with_eq_decision", "python_patterns_anti_star_import_decision", "python_patterns_anti_bare_except_decision", ]

AREA_EXCEPTIONS = "exceptions"
AREA_RESOURCES = "resource_management"
AREA_COMPREHENSIONS = "comprehensions"
AREA_TYPING = "typing"
AREA_DATA = "data_classes"
AREA_CONCURRENCY = "concurrency"
AREA_PACKAGE = "package_organization"
AREA_MEMORY = "memory"
AREA_READABILITY = "readability"

PATTERN_AREAS: Dict[str, str] = {
    AREA_EXCEPTIONS: "EAFP exception handling",
    AREA_RESOURCES: "context managers and resource management",
    AREA_COMPREHENSIONS: "comprehensions and generators",
    AREA_TYPING: "type hints and annotations",
    AREA_DATA: "dataclasses and named tuples",
    AREA_CONCURRENCY: "threading/multiprocessing/async concurrency",
    AREA_PACKAGE: "package organization and imports",
    AREA_MEMORY: "memory and performance",
    AREA_READABILITY: "readability and explicit style",
}

# Recommended idiom per area (from the Quick Reference table and sections).
IDIOMS: Dict[str, str] = {
    AREA_EXCEPTIONS: "EAFP: Easier to Ask Forgiveness than Permission (catch specific exceptions, never bare except)",
    AREA_RESOURCES: "Context managers: use `with` for resource management",
    AREA_COMPREHENSIONS: "List comprehensions for simple transforms; generators for lazy/large data",
    AREA_TYPING: "Type hints: annotate function signatures with built-in/typing types",
    AREA_DATA: "Dataclasses for data containers with auto-generated methods",
    AREA_CONCURRENCY: "Threads for I/O-bound, processes for CPU-bound, async/await for concurrent I/O",
    AREA_PACKAGE: "Standard layout; import order stdlib/third-party/local; explicit __init__ exports",
    AREA_MEMORY: "__slots__ for memory efficiency; generators for large data; str.join over concatenation",
    AREA_READABILITY: "Readability counts; explicit over implicit; f-strings and pathlib.Path",
}

# Anti-pattern -> detection signal (substring in code).
ANTI_PATTERNS: Dict[str, str] = {
    "mutable_default_arg": "=[]",
    "type_check_with_type": "type(",
    "compare_none_with_eq": "== None",
    "star_import": "import *",
    "bare_except": "except:",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Python pattern area.

    Matches keyword signals; defaults to readability for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_EXCEPTIONS: ("exception", "eafp", "try", "except", "raise", "error"),
        AREA_RESOURCES: ("context manager", "with open", "resource", "__enter__", "__exit__"),
        AREA_COMPREHENSIONS: ("comprehension", "generator", "yield", "lazy", "list comp"),
        AREA_TYPING: ("type hint", "annotation", "mypy", "typing", "protocol", "typevar"),
        AREA_DATA: ("dataclass", "namedtuple", "data class", "__post_init__"),
        AREA_CONCURRENCY: ("thread", "multiprocessing", "async", "await", "concurrent", "pool"),
        AREA_PACKAGE: ("package", "import", "__init__", "layout", "module organization"),
        AREA_MEMORY: ("__slots__", "memory", "performance", "stringio", "join"),
        AREA_READABILITY: ("readability", "explicit", "f-string", "pathlib", "style", "pep 8"),
    }
    # Order matters: check more specific areas first.
    for area in (AREA_EXCEPTIONS, AREA_RESOURCES, AREA_COMPREHENSIONS,
                 AREA_TYPING, AREA_DATA, AREA_CONCURRENCY, AREA_PACKAGE,
                 AREA_MEMORY, AREA_READABILITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_READABILITY


def select_idiom(area: str) -> str:
    """Return the recommended idiom for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_READABILITY])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Python anti-patterns in code text."""
    found: List[str] = []
    for name, signal in ANTI_PATTERNS.items():
        if signal in code:
            found.append(name)
    return found


def python_patterns_exceptions_decision(ok: bool) -> dict:
    """Decide the exceptions decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"exceptions": bool, "reason": str}``.
    """
    if ok:
        return {"exceptions": True, "reason": "EAFP: Easier to Ask Forgiveness than Permission (catch specific exceptions, never bare except)"}
    return {"exceptions": False, "reason": "the exceptions idiom is not satisfied"}
def python_patterns_resource_management_decision(ok: bool) -> dict:
    """Decide the resource_management decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resource_management": bool, "reason": str}``.
    """
    if ok:
        return {"resource_management": True, "reason": "Context managers: use `with` for resource management"}
    return {"resource_management": False, "reason": "the resource_management idiom is not satisfied"}
def python_patterns_comprehensions_decision(ok: bool) -> dict:
    """Decide the comprehensions decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"comprehensions": bool, "reason": str}``.
    """
    if ok:
        return {"comprehensions": True, "reason": "List comprehensions for simple transforms; generators for lazy/large data"}
    return {"comprehensions": False, "reason": "the comprehensions idiom is not satisfied"}
def python_patterns_typing_decision(ok: bool) -> dict:
    """Decide the typing decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"typing": bool, "reason": str}``.
    """
    if ok:
        return {"typing": True, "reason": "Type hints: annotate function signatures with built-in/typing types"}
    return {"typing": False, "reason": "the typing idiom is not satisfied"}
def python_patterns_data_classes_decision(ok: bool) -> dict:
    """Decide the data_classes decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_classes": bool, "reason": str}``.
    """
    if ok:
        return {"data_classes": True, "reason": "Dataclasses for data containers with auto-generated methods"}
    return {"data_classes": False, "reason": "the data_classes idiom is not satisfied"}
def python_patterns_concurrency_decision(ok: bool) -> dict:
    """Decide the concurrency decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"concurrency": bool, "reason": str}``.
    """
    if ok:
        return {"concurrency": True, "reason": "Threads for I/O-bound, processes for CPU-bound, async/await for concurrent I/O"}
    return {"concurrency": False, "reason": "the concurrency idiom is not satisfied"}
def python_patterns_package_organization_decision(ok: bool) -> dict:
    """Decide the package_organization decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"package_organization": bool, "reason": str}``.
    """
    if ok:
        return {"package_organization": True, "reason": "Standard layout; import order stdlib/third-party/local; explicit __init__ exports"}
    return {"package_organization": False, "reason": "the package_organization idiom is not satisfied"}
def python_patterns_memory_decision(ok: bool) -> dict:
    """Decide the memory decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"memory": bool, "reason": str}``.
    """
    if ok:
        return {"memory": True, "reason": "__slots__ for memory efficiency; generators for large data; str.join over concatenation"}
    return {"memory": False, "reason": "the memory idiom is not satisfied"}
def python_patterns_readability_decision(ok: bool) -> dict:
    """Decide the readability decision.

    Grounded in the python_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"readability": bool, "reason": str}``.
    """
    if ok:
        return {"readability": True, "reason": "Readability counts; explicit over implicit; f-strings and pathlib.Path"}
    return {"readability": False, "reason": "the readability idiom is not satisfied"}
def python_patterns_anti_mutable_default_arg_decision(clean: bool) -> dict:
    """Decide the python_patterns anti-mutable_default_arg decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: =[]"}
    return {"clean": False, "reason": "anti-pattern present: =[]"}
def python_patterns_anti_type_check_with_type_decision(clean: bool) -> dict:
    """Decide the python_patterns anti-type_check_with_type decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: type("}
    return {"clean": False, "reason": "anti-pattern present: type("}
def python_patterns_anti_compare_none_with_eq_decision(clean: bool) -> dict:
    """Decide the python_patterns anti-compare_none_with_eq decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: == None"}
    return {"clean": False, "reason": "anti-pattern present: == None"}
def python_patterns_anti_star_import_decision(clean: bool) -> dict:
    """Decide the python_patterns anti-star_import decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: import *"}
    return {"clean": False, "reason": "anti-pattern present: import *"}
def python_patterns_anti_bare_except_decision(clean: bool) -> dict:
    """Decide the python_patterns anti-bare_except decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: except:"}
    return {"clean": False, "reason": "anti-pattern present: except:"}


@dataclass(frozen=True)
class PythonReview:
    """A deterministic Python code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_python_code(code: str) -> PythonReview:
    """Review Python code: classify the area, detect anti-patterns, recommend
    an idiom."""
    area = classify_pattern_area(code)
    return PythonReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PythonReview) -> str:
    """Render the Python code review report."""
    lines = ["# Python Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
