"""Deterministic pattern rules for the perl-security skill (S628).

Adopts the perl-security ECC skill: security patterns for Perl — taint
mode, input validation, safe regular expressions, safe file operations,
safe process execution, and SQL injection prevention.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_TAINT", "AREA_VALIDATION", "AREA_REGEX", "AREA_FILES",
    "AREA_PROCESS", "AREA_SQL",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PerlSecurityReview", "review_perl_security_code", "format_review",
"perl_security_patterns_taint_mode_decision", "perl_security_patterns_input_validation_decision", "perl_security_patterns_safe_regex_decision", "perl_security_patterns_safe_file_ops_decision", "perl_security_patterns_safe_process_exec_decision", "perl_security_patterns_safe_sql_output_decision", "perl_security_patterns_anti_permissive_untaint_decision", "perl_security_patterns_anti_blocklist_validation_decision", "perl_security_patterns_anti_regex_backtracking_decision", "perl_security_patterns_anti_shell_interpolation_decision", "perl_security_patterns_anti_string_interpolated_sql_decision", "perl_security_patterns_anti_unescaped_output_decision", ]

AREA_TAINT = "taint_mode"
AREA_VALIDATION = "input_validation"
AREA_REGEX = "safe_regex"
AREA_FILES = "safe_file_ops"
AREA_PROCESS = "safe_process_exec"
AREA_SQL = "safe_sql_output"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TAINT: "Taint mode: enable -T and untaint external input with specific patterns",
    AREA_VALIDATION: "Input validation: allowlists over blocklists with length constraints",
    AREA_REGEX: "Safe regular expressions: prevent ReDoS with bounded patterns and timeouts",
    AREA_FILES: "Safe file operations: three-argument open, lexical handles, and path-traversal checks",
    AREA_PROCESS: "Safe process execution: list-form system/exec and safe output capture",
    AREA_SQL: "Safe SQL and output: DBI placeholders, allowlisted identifiers, and context-correct encoding",
}

IDIOMS: Dict[str, str] = {
    AREA_TAINT: "Run with -T and untaint every external value with a specific pattern",
    AREA_VALIDATION: "Validate with allowlists and length limits, never blocklists",
    AREA_REGEX: "Keep regexes bounded against ReDoS with timeouts on untrusted patterns",
    AREA_FILES: "Open with three-argument form and validate paths stay within the allowed directory",
    AREA_PROCESS: "Execute processes with list form, never shell interpolation",
    AREA_SQL: "Use DBI placeholders and encode output for its context",
}


def _permissive_untaint(code: str) -> bool:
    return bool(re.search(r"(?i)(untaint|taint)", code)) and bool(
        re.search(r"(?i)(overly.*permissive.*untaint|untaint.*without.*pattern|taint.*bypassed)", code)
    ) and not bool(re.search(r"(?i)(specific.*untaint|untaint.*with.*pattern)", code))


def _blocklist_validation(code: str) -> bool:
    return bool(re.search(r"(?i)(blocklist|blacklist|validation)", code)) and bool(
        re.search(r"(?i)(blocklist.*used|blacklist.*validation|blocklist.*always.*incomplete)", code)
    ) and not bool(re.search(r"(?i)(allowlist.*used|allowlist.*validation)", code))


def _regex_backtracking(code: str) -> bool:
    return bool(re.search(r"(?i)(regex|redos|pattern)", code)) and bool(
        re.search(r"(?i)(regex.*backtracking|redos.*vulnerable|nested.*quantifier.*kept)", code)
    ) and not bool(re.search(r"(?i)(redos.*prevented|bounded.*pattern)", code))


def _shell_interpolation(code: str) -> bool:
    return bool(re.search(r"(?i)(shell|system|exec|backtick)", code)) and bool(
        re.search(r"(?i)(shell.*interpolation|string.*form.*system|backtick.*with.*interpolation)", code)
    ) and not bool(re.search(r"(?i)(list.*form|list.*form.*system)", code))


def _string_interpolated_sql(code: str) -> bool:
    return bool(re.search(r"(?i)(sql|query|prepare)", code)) and bool(
        re.search(r"(?i)(string.*interpolated.*sql|sql.*built.*with.*interpolation|sql.*without.*placeholder)", code)
    ) and not bool(re.search(r"(?i)(placeholder.*used|parameterized.*query)", code))


def _unescaped_output(code: str) -> bool:
    return bool(re.search(r"(?i)(html|url|json|output)", code)) and bool(
        re.search(r"(?i)(unescaped.*output|output.*not.*encoded|xss.*in.*output)", code)
    ) and not bool(re.search(r"(?i)(output.*encoded|encode.*for.*context)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "permissive_untaint": "External input is untainted with an overly permissive pattern",
    "blocklist_validation": "Input validation uses a blocklist instead of an allowlist",
    "regex_backtracking": "A regex is vulnerable to ReDoS backtracking",
    "shell_interpolation": "Process execution uses shell interpolation instead of list form",
    "string_interpolated_sql": "SQL is built with string interpolation instead of placeholders",
    "unescaped_output": "Output is emitted without encoding for its context",
}

_ANTI_CHECKS = {
    "permissive_untaint": _permissive_untaint,
    "blocklist_validation": _blocklist_validation,
    "regex_backtracking": _regex_backtracking,
    "shell_interpolation": _shell_interpolation,
    "string_interpolated_sql": _string_interpolated_sql,
    "unescaped_output": _unescaped_output,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TAINT: ("taint", "untaint", "-t flag"),
        AREA_VALIDATION: ("validation", "allowlist", "length", "blocklist"),
        AREA_REGEX: ("regex", "redos", "backtracking"),
        AREA_FILES: ("file", "open", "path traversal", "toctou"),
        AREA_PROCESS: ("process", "system", "exec", "shell"),
        AREA_SQL: ("sql", "dbi", "query", "injection", "encoding"),
    }
    for area in (AREA_TAINT, AREA_VALIDATION, AREA_REGEX, AREA_FILES,
                 AREA_PROCESS, AREA_SQL):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TAINT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TAINT])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def perl_security_patterns_taint_mode_decision(ok: bool) -> dict:
    """Decide the taint_mode decision.

    Grounded in the perl_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"taint_mode": bool, "reason": str}``.
    """
    if ok:
        return {"taint_mode": True, "reason": "Run with -T and untaint every external value with a specific pattern"}
    return {"taint_mode": False, "reason": "the taint_mode idiom is not satisfied"}
def perl_security_patterns_input_validation_decision(ok: bool) -> dict:
    """Decide the input_validation decision.

    Grounded in the perl_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"input_validation": bool, "reason": str}``.
    """
    if ok:
        return {"input_validation": True, "reason": "Validate with allowlists and length limits, never blocklists"}
    return {"input_validation": False, "reason": "the input_validation idiom is not satisfied"}
def perl_security_patterns_safe_regex_decision(ok: bool) -> dict:
    """Decide the safe_regex decision.

    Grounded in the perl_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safe_regex": bool, "reason": str}``.
    """
    if ok:
        return {"safe_regex": True, "reason": "Keep regexes bounded against ReDoS with timeouts on untrusted patterns"}
    return {"safe_regex": False, "reason": "the safe_regex idiom is not satisfied"}
def perl_security_patterns_safe_file_ops_decision(ok: bool) -> dict:
    """Decide the safe_file_ops decision.

    Grounded in the perl_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safe_file_ops": bool, "reason": str}``.
    """
    if ok:
        return {"safe_file_ops": True, "reason": "Open with three-argument form and validate paths stay within the allowed directory"}
    return {"safe_file_ops": False, "reason": "the safe_file_ops idiom is not satisfied"}
def perl_security_patterns_safe_process_exec_decision(ok: bool) -> dict:
    """Decide the safe_process_exec decision.

    Grounded in the perl_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safe_process_exec": bool, "reason": str}``.
    """
    if ok:
        return {"safe_process_exec": True, "reason": "Execute processes with list form, never shell interpolation"}
    return {"safe_process_exec": False, "reason": "the safe_process_exec idiom is not satisfied"}
def perl_security_patterns_safe_sql_output_decision(ok: bool) -> dict:
    """Decide the safe_sql_output decision.

    Grounded in the perl_security_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safe_sql_output": bool, "reason": str}``.
    """
    if ok:
        return {"safe_sql_output": True, "reason": "Use DBI placeholders and encode output for its context"}
    return {"safe_sql_output": False, "reason": "the safe_sql_output idiom is not satisfied"}
def perl_security_patterns_anti_permissive_untaint_decision(clean: bool) -> dict:
    """Decide the perl_security_patterns anti-permissive_untaint decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: External input is untainted with an overly permissive pattern"}
    return {"clean": False, "reason": "anti-pattern present: External input is untainted with an overly permissive pattern"}
def perl_security_patterns_anti_blocklist_validation_decision(clean: bool) -> dict:
    """Decide the perl_security_patterns anti-blocklist_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Input validation uses a blocklist instead of an allowlist"}
    return {"clean": False, "reason": "anti-pattern present: Input validation uses a blocklist instead of an allowlist"}
def perl_security_patterns_anti_regex_backtracking_decision(clean: bool) -> dict:
    """Decide the perl_security_patterns anti-regex_backtracking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A regex is vulnerable to ReDoS backtracking"}
    return {"clean": False, "reason": "anti-pattern present: A regex is vulnerable to ReDoS backtracking"}
def perl_security_patterns_anti_shell_interpolation_decision(clean: bool) -> dict:
    """Decide the perl_security_patterns anti-shell_interpolation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Process execution uses shell interpolation instead of list form"}
    return {"clean": False, "reason": "anti-pattern present: Process execution uses shell interpolation instead of list form"}
def perl_security_patterns_anti_string_interpolated_sql_decision(clean: bool) -> dict:
    """Decide the perl_security_patterns anti-string_interpolated_sql decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SQL is built with string interpolation instead of placeholders"}
    return {"clean": False, "reason": "anti-pattern present: SQL is built with string interpolation instead of placeholders"}
def perl_security_patterns_anti_unescaped_output_decision(clean: bool) -> dict:
    """Decide the perl_security_patterns anti-unescaped_output decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Output is emitted without encoding for its context"}
    return {"clean": False, "reason": "anti-pattern present: Output is emitted without encoding for its context"}


@dataclass(frozen=True)
class PerlSecurityReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_perl_security_code(code: str) -> PerlSecurityReview:
    area = classify_pattern_area(code)
    return PerlSecurityReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: PerlSecurityReview) -> str:
    lines = [
        "# Perl Security Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
