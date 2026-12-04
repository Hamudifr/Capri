"""MyBatis patterns core (S408).

Deterministic, stdlib-only model of ECC's `mybatis-patterns` skill:
mapper design, parameter binding and SQL safety, XML/annotation SQL,
result mapping, dynamic SQL, transactions and sessions, pagination and
large reads, batch writes, and query performance for MyBatis and
MyBatis-Spring persistence code. The skill ships Java/XML examples; the
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (``${}`` SQL injection, N+1 nested selects,
  transaction-on-mapper, raw DefaultSqlSession, SELECT * in API queries,
  deep unbounded OFFSET pagination, giant foreach batch, global
  automapping for complex joins, huge XML statement);
* ``MyBatisReview`` / ``review_mybatis_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The MyBatis runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_MAPPER", "AREA_BINDING", "AREA_RESULTMAP", "AREA_DYNAMIC",
    "AREA_TRANSACTIONS", "AREA_PAGINATION", "AREA_BATCH", "AREA_PERFORMANCE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MyBatisReview", "review_mybatis_code", "format_review",
"mybatis_mapper_design_decision", ]

AREA_MAPPER = "mapper_design"
AREA_BINDING = "parameter_binding"
AREA_RESULTMAP = "result_mapping"
AREA_DYNAMIC = "dynamic_sql"
AREA_TRANSACTIONS = "transactions_sessions"
AREA_PAGINATION = "pagination_reads"
AREA_BATCH = "batch_writes"
AREA_PERFORMANCE = "query_performance"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MAPPER: "mapper interfaces, XML namespaces, statement ids, registration",
    AREA_BINDING: "#{} parameter binding, ${} safety, allowlists, @Param",
    AREA_RESULTMAP: "resultType, resultMap, associations, columns, automapping",
    AREA_DYNAMIC: "where/set/trim/choose/foreach, empty-list behavior, sql fragments",
    AREA_TRANSACTIONS: "service-level transaction boundaries, sessions, rollback",
    AREA_PAGINATION: "keyset/offset pagination, stable order, bounded page size",
    AREA_BATCH: "ExecutorType.BATCH, bounded chunks, affected rows",
    AREA_PERFORMANCE: "EXPLAIN, index use, SELECT columns, N+1, loops",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_MAPPER: "Register mappers once with @Mapper/@MapperScan and keep XML namespace equal to the interface FQN",
    AREA_BINDING: "Use #{} for values and confine every ${} to a closed application-owned allowlist",
    AREA_RESULTMAP: "Use resultType for simple maps and explicit resultMap with <id> for joins and collections",
    AREA_DYNAMIC: "Use <where>/<set>/<foreach> tags and define empty-list behavior at the service boundary",
    AREA_TRANSACTIONS: "Put @Transactional on service use cases, never on mappers, and never manage sessions manually",
    AREA_PAGINATION: "Use keyset pagination with a stable order and a unique tie-breaker, and cap page size",
    AREA_BATCH: "Use ExecutorType.BATCH with bounded chunks, explicit transaction, and affected-row checks",
    AREA_PERFORMANCE: "Select explicit columns, match indexes to filters, and EXPLAIN against a read-only target",
}

# Anti-pattern -> detection predicate over code text.
def _sql_injection(code: str) -> bool:
    # A ${...} interpolation that is not backed by a closed allowlist.
    dollar = re.findall(r"\$\{[^}]*\}", code, re.IGNORECASE)
    if not dollar:
        return False
    allowlist = bool(re.search(r"allowlist|SORT_COLUMNS|createSortColumns|getOrDefault\s*\(", code, re.IGNORECASE))
    return not allowlist


def _n_plus_one(code: str) -> bool:
    return bool(re.search(r"<association\s+property[^>]*>\s*<select|<association[^>]*select\s*=", code, re.IGNORECASE))


def _txn_on_mapper(code: str) -> bool:
    return bool(re.search(r"@Transactional", code, re.IGNORECASE)) and bool(
        re.search(r"Mapper\b|interface\s+\w*Mapper|<mapper\b", code, re.IGNORECASE)
    ) and not bool(re.search(r"@Service|Service\b", code, re.IGNORECASE))


def _raw_sql_session(code: str) -> bool:
    return bool(re.search(r"DefaultSqlSession|sqlSession\.(commit|rollback|close)\s*\(", code, re.IGNORECASE))


def _select_star(code: str) -> bool:
    return bool(re.search(r"<select\b[^>]*>\s*SELECT\s+\*", code, re.IGNORECASE)) and bool(
        re.search(r"<select\b", code, re.IGNORECASE)
    )


def _deep_offset_pagination(code: str) -> bool:
    return bool(re.search(r"OFFSET\s+\d{3,}|OFFSET\s+#\{|LIMIT\s+#\{\s*offset\s*\}", code, re.IGNORECASE))


def _giant_foreach_batch(code: str) -> bool:
    return bool(re.search(r"<foreach\b[^>]*collection\s*=\s*\"(ids|items|list|batch)", code, re.IGNORECASE)) and bool(
        re.search(r"INSERT\s+INTO|UPDATE|DELETE\s+FROM", code, re.IGNORECASE)
    ) and not bool(re.search(r"chunk|partition|ExecutorType\.BATCH|batch\s*\(\s*\d", code, re.IGNORECASE))


def _global_automapping(code: str) -> bool:
    return bool(re.search(r"resultMap\b[^>]*\bid=\"\w*[Rr]esultMap\"", code, re.IGNORECASE)) and bool(
        re.search(r"<association\b|<collection\b", code, re.IGNORECASE)
    ) and not bool(re.search(r"<id\s+property|<result\s+property", code, re.IGNORECASE))


def _huge_xml_statement(code: str) -> bool:
    # A single <select> with many <if> branches.
    matches = re.findall(r"<select\b[^>]*id=\"[^\"]+\"[^>]*>(.*?)</select>", code, re.IGNORECASE | re.DOTALL)
    for body in matches:
        if len(re.findall(r"<if\b", body, re.IGNORECASE)) >= 5:
            return True
    return False


ANTI_PATTERNS: Dict[str, str] = {
    "sql_injection": "${...} interpolation not backed by a closed allowlist (SQL injection)",
    "n_plus_one": "nested select association for every parent row (N+1)",
    "txn_on_mapper": "transaction annotation on a mapper instead of a service",
    "raw_sql_session": "raw DefaultSqlSession or manual commit/rollback/close",
    "select_star": "SELECT * in a stable application query",
    "deep_offset_pagination": "deep unbounded OFFSET pagination",
    "giant_foreach_batch": "giant foreach batch without bounded chunks",
    "global_automapping": "global automapping for a complex join result map",
    "huge_xml_statement": "giant XML statement with many branches",
}
_ANTI_CHECKS = {
    "sql_injection": _sql_injection,
    "n_plus_one": _n_plus_one,
    "txn_on_mapper": _txn_on_mapper,
    "raw_sql_session": _raw_sql_session,
    "select_star": _select_star,
    "deep_offset_pagination": _deep_offset_pagination,
    "giant_foreach_batch": _giant_foreach_batch,
    "global_automapping": _global_automapping,
    "huge_xml_statement": _huge_xml_statement,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a MyBatis pattern area.

    Matches keyword signals; defaults to mapper_design for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_MAPPER: ("mapper", "mapper interface", "namespace", "statement id", "mapperscan", "mapper registration", "mapper design"),
        AREA_BINDING: ("parameter binding", "param", "#{}", "${}", "allowlist", "sql safety", "parameter safety"),
        AREA_RESULTMAP: ("resultmap", "result type", "result mapping", "association", "nested collection", "projection", "automapping"),
        AREA_DYNAMIC: ("dynamic sql", "where tag", "foreach", "choose", "trim", "set tag", "empty list", "sql fragment"),
        AREA_TRANSACTIONS: ("transaction", "session", "rollback", "commit", "transactional", "service layer transaction"),
        AREA_PAGINATION: ("pagination", "keyset", "offset", "page size", "large read", "stable order", "fetchsize"),
        AREA_BATCH: ("batch", "batch write", "executortype", "multi-row insert", "chunk"),
        AREA_PERFORMANCE: ("query performance", "explain", "index", "n+1", "slow query", "select star", "connection pool", "query plan"),
    }
    for area in (AREA_MAPPER, AREA_BINDING, AREA_RESULTMAP, AREA_DYNAMIC,
                 AREA_TRANSACTIONS, AREA_PAGINATION, AREA_BATCH, AREA_PERFORMANCE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MAPPER


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_MAPPER])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented MyBatis anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def mybatis_mapper_design_decision(registered: bool) -> Dict[str, object]:
    """Decide the MyBatis mapper-design decision.

    Mirrors the mapper_design idiom: register mappers once with
    @Mapper/@MapperScan and keep XML namespace equal to the interface FQN.

    Args:
        registered: whether mappers are registered once with matching namespace.

    Returns:
        ``{"registered": bool, "reason": str}``.
    """
    if registered:
        return {"registered": True, "reason": "mappers registered once, XML namespace equal to the interface FQN"}
    return {"registered": False, "reason": "mappers not registered consistently; register once with matching namespace"}


def mybatis_parameter_binding_decision(hash_bound: bool) -> Dict[str, object]:
    """Decide the MyBatis parameter-binding decision (anti-pattern sql_injection).

    Args:
        hash_bound: whether values use #{} with a closed ${} allowlist.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if hash_bound:
        return {"clean": True, "reason": "values use #{}, with any ${} confined to a closed allowlist"}
    return {"clean": False, "reason": "unsafe parameter binding; use #{} and confine ${} to an allowlist"}


def mybatis_result_mapping_decision(explicit: bool) -> Dict[str, object]:
    """Decide the MyBatis result-mapping decision.

    Mirrors the result_mapping idiom: resultType for simple maps,
    explicit resultMap with <id> for joins and collections.

    Args:
        explicit: whether resultMaps are explicit for joins/collections.

    Returns:
        ``{"explicit": bool, "reason": str}``.
    """
    if explicit:
        return {"explicit": True, "reason": "explicit resultMap with <id> for joins and collections"}
    return {"explicit": False, "reason": "result mapping not explicit; use resultMap with <id> for joins"}


def mybatis_dynamic_sql_decision(tagged: bool) -> Dict[str, object]:
    """Decide the MyBatis dynamic-sql decision.

    Mirrors the dynamic_sql idiom: use <where>/<set>/<foreach> tags and
    define empty-list behavior at the service boundary.

    Args:
        tagged: whether dynamic SQL uses the safe tags.

    Returns:
        ``{"tagged": bool, "reason": str}``.
    """
    if tagged:
        return {"tagged": True, "reason": "dynamic SQL uses <where>/<set>/<foreach> with empty-list handling"}
    return {"tagged": False, "reason": "dynamic SQL not tagged; use <where>/<set>/<foreach> and handle empties"}


def mybatis_transactions_decision(service_level: bool) -> Dict[str, object]:
    """Decide the MyBatis transactions/sessions decision.

    Mirrors the transactions_sessions idiom: put @Transactional on
    service use cases, never on mappers, and never manage sessions manually.

    Args:
        service_level: whether @Transactional is on service use cases.

    Returns:
        ``{"service_level": bool, "reason": str}``.
    """
    if service_level:
        return {"service_level": True, "reason": "@Transactional on service use cases, never mappers or manual sessions"}
    return {"service_level": False, "reason": "transaction on a mapper or manual session; move it to the service"}


def mybatis_pagination_decision(keyset: bool) -> Dict[str, object]:
    """Decide the MyBatis pagination decision (anti-pattern deep_offset_pagination).

    Args:
        keyset: whether pagination uses keyset with a stable unique order.

    Returns:
        ``{"keyset": bool, "reason": str}``.
    """
    if keyset:
        return {"keyset": True, "reason": "keyset pagination with a stable order and unique tie-breaker"}
    return {"keyset": False, "reason": "deep OFFSET pagination; use keyset pagination instead"}


def mybatis_batch_writes_decision(batched: bool) -> Dict[str, object]:
    """Decide the MyBatis batch-writes decision (anti-pattern giant_foreach_batch).

    Args:
        batched: whether writes use ExecutorType.BATCH with bounded chunks.

    Returns:
        ``{"batched": bool, "reason": str}``.
    """
    if batched:
        return {"batched": True, "reason": "ExecutorType.BATCH with bounded chunks, explicit transaction, row checks"}
    return {"batched": False, "reason": "giant foreach batch; use ExecutorType.BATCH with bounded chunks"}


def mybatis_query_performance_decision(explicit_cols: bool) -> Dict[str, object]:
    """Decide the MyBatis query-performance decision (anti-pattern select_star).

    Args:
        explicit_cols: whether columns are selected explicitly and indexes matched.

    Returns:
        ``{"explicit_cols": bool, "reason": str}``.
    """
    if explicit_cols:
        return {"explicit_cols": True, "reason": "columns selected explicitly with indexes matched to filters"}
    return {"explicit_cols": False, "reason": "SELECT * used; select explicit columns and match indexes"}


def mybatis_n_plus_one_decision(batched: bool) -> Dict[str, object]:
    """Decide the MyBatis n-plus-one decision (anti-pattern n_plus_one).

    Args:
        batched: whether related reads are batched to avoid N+1.

    Returns:
        ``{"batched": bool, "reason": str}``.
    """
    if batched:
        return {"batched": True, "reason": "related reads batched to prevent N+1 queries"}
    return {"batched": False, "reason": "N+1 queries; batch the related reads"}


def mybatis_automapping_decision(scoped: bool) -> Dict[str, object]:
    """Decide the MyBatis global-automapping decision (anti-pattern).

    Args:
        scoped: whether automapping is scoped, not global.

    Returns:
        ``{"scoped": bool, "reason": str}``.
    """
    if scoped:
        return {"scoped": True, "reason": "automapping scoped, not applied globally across mappers"}
    return {"scoped": False, "reason": "global automapping; scope it to avoid unintended column mapping"}


def mybatis_huge_xml_decision(split: bool) -> Dict[str, object]:
    """Decide the MyBatis huge-xml-statement decision (anti-pattern).

    Args:
        split: whether huge XML statements are split.

    Returns:
        ``{"split": bool, "reason": str}``.
    """
    if split:
        return {"split": True, "reason": "huge XML statements split into smaller, reviewable statements"}
    return {"split": False, "reason": "single huge XML statement; split it for reviewability"}


def mybatis_txn_mapper_decision(not_on_mapper: bool) -> Dict[str, object]:
    """Decide the MyBatis transaction-on-mapper decision (anti-pattern).

    Args:
        not_on_mapper: whether transactions are not placed on mappers.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if not_on_mapper:
        return {"clean": True, "reason": "transactions placed on services, not on mappers"}
    return {"clean": False, "reason": "transaction on a mapper; move it to the service use case"}


@dataclass(frozen=True)
class MyBatisReview:
    """A deterministic MyBatis code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mybatis_code(code: str) -> MyBatisReview:
    """Review MyBatis code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return MyBatisReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: MyBatisReview) -> str:
    """Render the MyBatis code review report."""
    lines = ["# MyBatis Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
