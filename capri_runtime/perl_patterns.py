"""Modern Perl 5.36+ patterns core (S384).

Deterministic, stdlib-only model of ECC's perl-patterns skill: idiomatic,
robust, maintainable modern Perl. The skill ships code examples, an idiom
reference table, and anti-patterns; the adoptable deterministic core is the
**classification, idiom (legacy-to-modern) selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Perl pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended modern idiom for an
  area (the "what replaces the legacy pattern" guidance);
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (two-arg open, indirect object syntax, disabled strict refs,
  string eval, mutable globals, excessive ``$_`` reliance);
* ``PerlReview`` / ``review_perl_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The perl/perltidy/perlcritic execution is external; classification and
detection are fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PREAMBLE", "AREA_SIGNATURES", "AREA_CONTEXT", "AREA_DEREF",
    "AREA_TYPE_CHECK", "AREA_ERROR_HANDLING", "AREA_OO", "AREA_REGEX",
    "AREA_DATA_STRUCTURES", "AREA_FILE_IO", "AREA_MODULE_ORG", "AREA_TOOLING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PerlReview", "review_perl_code", "format_review",
]

AREA_PREAMBLE = "preamble"
AREA_SIGNATURES = "signatures"
AREA_CONTEXT = "context"
AREA_DEREF = "dereferencing"
AREA_TYPE_CHECK = "type_check"
AREA_ERROR_HANDLING = "error_handling"
AREA_OO = "object_orientation"
AREA_REGEX = "regex"
AREA_DATA_STRUCTURES = "data_structures"
AREA_FILE_IO = "file_io"
AREA_MODULE_ORG = "module_org"
AREA_TOOLING = "tooling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PREAMBLE: "use v5.36 pragma, strict/warnings/say",
    AREA_SIGNATURES: "subroutine signatures, defaults, slurpy params",
    AREA_CONTEXT: "scalar vs list context",
    AREA_DEREF: "postfix dereference ->@* / ->%*",
    AREA_TYPE_CHECK: "the isa operator (5.32+)",
    AREA_ERROR_HANDLING: "eval/die, Try::Tiny, native try/catch (5.40+)",
    AREA_OO: "Moo classes, roles, native class (Corinna)",
    AREA_REGEX: "named captures, /x flag, precompiled patterns",
    AREA_DATA_STRUCTURES: "references, safe deep access, slices",
    AREA_FILE_IO: "three-arg open, Path::Tiny",
    AREA_MODULE_ORG: "project layout, Exporter patterns",
    AREA_TOOLING: "perltidy, perlcritic, cpanfile/carton",
}

# Recommended modern idiom per area.
IDIOMS: Dict[str, str] = {
    AREA_PREAMBLE: "use v5.36; to enable strict, warnings, say, and signatures in one line",
    AREA_SIGNATURES: "Declare sub signatures with defaults and slurpy params instead of manual @_ unpacking",
    AREA_CONTEXT: "Understand scalar vs list context; force scalar context with scalar",
    AREA_DEREF: "Use postfix dereference ->@* and ->%* for readable nested access",
    AREA_TYPE_CHECK: "Use the infix isa operator instead of blessed($o) && $o->isa('X')",
    AREA_ERROR_HANDLING: "Use eval/die, Try::Tiny, or native try/catch (5.40+) for reliable error handling",
    AREA_OO: "Prefer Moo for lightweight OO with types; roles with Moo::Role; native class (Corinna) on 5.38+",
    AREA_REGEX: "Use named captures with /x and precompile patterns with qr/",
    AREA_DATA_STRUCTURES: "Use references with safe deep access and hash/array slices",
    AREA_FILE_IO: "Use three-arg open with autodie or Path::Tiny for file operations",
    AREA_MODULE_ORG: "Use the standard lib/bin/t layout and Exporter 'import' with @EXPORT_OK",
    AREA_TOOLING: "Configure perltidy and perlcritic; manage deps with cpanfile + carton",
}

# Anti-pattern -> detection predicate over code text.
def _two_arg_open(code: str) -> bool:
    # Two-arg open: "open FH," or "open FH," with a bare mode-in-string, not three-arg.
    return re.search(r"(?m)^\s*open\s+(?!my\b)[A-Za-z_]\w*\s*,", code) is not None


def _indirect_object(code: str) -> bool:
    return re.search(r"(?<!->)\bnew\s+[A-Z][A-Za-z0-9_]*\s*\(", code) is not None


def _disabled_strict_refs(code: str) -> bool:
    return "no strict 'refs'" in code or "no strict qw(refs)" in code


def _string_eval(code: str) -> bool:
    return re.search(r'eval\s*"\s*(require|use)\s', code) is not None


def _global_config(code: str) -> bool:
    return re.search(r"(?m)^\s*our\s+\$[A-Z_]", code) is not None


def _excessive_underscore(code: str) -> bool:
    # map/grep chains that each reference $_ inline.
    return bool(re.search(r"map\s*\{\s*[^}]*\$_", code)) and bool(
        re.search(r"grep\s*\{\s*[^}]*\$_", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "two_arg_open": "two-arg open (shell-injection / mode-string risk)",
    "indirect_object": "indirect object syntax new Foo(...)",
    "disabled_strict_refs": "no strict 'refs'",
    "string_eval": "string eval for module loading (code-injection risk)",
    "global_config": "mutable global variables as configuration",
    "excessive_underscore": "excessive reliance on $_ in map/grep chains",
}
_ANTI_CHECKS = {
    "two_arg_open": _two_arg_open,
    "indirect_object": _indirect_object,
    "disabled_strict_refs": _disabled_strict_refs,
    "string_eval": _string_eval,
    "global_config": _global_config,
    "excessive_underscore": _excessive_underscore,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Perl pattern area.

    Matches keyword signals; defaults to preamble for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_PREAMBLE: ("v5.36", "pragma", "strict", "warnings", "say", "preamble"),
        AREA_SIGNATURES: ("signature", "sub signature", "slurpy", "arity", "@_"),
        AREA_CONTEXT: ("context", "scalar context", "list context", "scalar @"),
        AREA_DEREF: ("postfix deref", "deref", "->@*", "->%*", "circumfix"),
        AREA_TYPE_CHECK: ("isa", "type check", "blessed"),
        AREA_ERROR_HANDLING: ("error", "eval", "die", "try::tiny", "try/catch", "exception", "$@"),
        AREA_OO: ("moo", "moose", "class", "object", "role", "corinna", "attribute"),
        AREA_REGEX: ("regex", "named capture", "qr/", "/x flag", "precompiled"),
        AREA_DATA_STRUCTURES: ("reference", "hash", "array", "slice", "deep access"),
        AREA_FILE_IO: ("open", "file io", "path::tiny", "slurp", "spew", "three-arg"),
        AREA_MODULE_ORG: ("module", "project layout", "exporter", "lib/", "cpanfile layout"),
        AREA_TOOLING: ("perltidy", "perlcritic", "carton", "cpanfile", "lint", "build"),
    }
    for area in (AREA_PREAMBLE, AREA_SIGNATURES, AREA_CONTEXT, AREA_DEREF,
                 AREA_TYPE_CHECK, AREA_ERROR_HANDLING, AREA_OO, AREA_REGEX,
                 AREA_DATA_STRUCTURES, AREA_FILE_IO, AREA_MODULE_ORG, AREA_TOOLING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PREAMBLE


def select_idiom(area: str) -> str:
    """Return the recommended modern idiom for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_PREAMBLE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Perl anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class PerlReview:
    """A deterministic Perl code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_perl_code(code: str) -> PerlReview:
    """Review Perl code: classify the area, detect anti-patterns,
    recommend an idiom."""
    area = classify_pattern_area(code)
    return PerlReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PerlReview) -> str:
    """Render the Perl code review report."""
    lines = ["# Perl Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
