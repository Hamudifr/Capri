"""Firecrawl patterns core (S805).

Deterministic, stdlib-only model of firecrawl/firecrawl — the web-data
platform that turns any URL into clean Markdown/structured data: a crawl
engine that follows links within a resolved scope, a scrape pipeline that
selects a scrape engine (fetch/playwright/pdf/document/wikipedia) by
feature scoring and waterfalls through fallbacks with a bounded retry
budget, a search layer that plans and enforces query operators, and a
service hook system that lets extensions observe/transform every stage.
The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (scope_leak, pattern_over_budget, operator_misapplied,
  engine_fallback_broken, retry_unbounded, injection_unchecked);
* the crawl-scope, path-pattern, search-operator, engine-selection,
  retry-tracker, robots, concurrency, hook, prompt-injection and sitemap
  distillations below;
* ``FirecrawlReview`` / ``review_firecrawl_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/firecrawl/``):
apps/api/src/lib/crawl-scope.ts, crawl-regex.ts, search-query-builder.ts,
concurrency-limit.ts, robots-txt.ts, search/operators.ts, search/plan-hook.ts,
scraper/scrapeURL/engines/index.ts, shouldCheckRobots.ts, retryTracker.ts,
transformers/promptInjectionGuard.ts, scraper/crawler/sitemap.ts,
service/hooks.ts, service/engines.ts, README.md.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCOPE", "AREA_PATTERNS", "AREA_SEARCH", "AREA_ENGINES",
    "AREA_RETRIES", "AREA_POLICY", "AREA_HOOKS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "SEARCH_CATEGORIES", "ENGINE_NAMES", "HOOK_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "crawl_scope_decision", "within_crawl_scope_decision",
    "path_pattern_budget_decision",
    "operator_plan_decision", "search_syntax_decision", "search_category_decision",
    "engine_selection_decision", "engine_policy_decision",
    "retry_tracker_decision",
    "robots_check_decision", "concurrency_limit_decision",
    "hook_kind_decision", "prompt_injection_guard_decision", "sitemap_decision",
    "FirecrawlReview", "review_firecrawl_code", "format_review",
]

AREA_SCOPE = "scope"
AREA_PATTERNS = "patterns"
AREA_SEARCH = "search"
AREA_ENGINES = "engines"
AREA_RETRIES = "retries"
AREA_POLICY = "policy"
AREA_HOOKS = "hooks"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCOPE: "Scope: resolving the crawl prefix/exact boundary and checking whether a path is within it",
    AREA_PATTERNS: "Patterns: includePaths/excludePaths path-regex budgeting and validation",
    AREA_SEARCH: "Search: query-operator planning, search-syntax detection and category filters",
    AREA_ENGINES: "Engines: feature-scored scrape-engine selection, policy gating and waterfall fallback",
    AREA_RETRIES: "Retries: the bounded ScrapeRetryTracker that caps feature toggles and prefetch attempts",
    AREA_POLICY: "Policy: robots.txt lockdown, concurrency limits and engine policy gating",
    AREA_HOOKS: "Hooks: the observe/await/transform hook points that extensions use to take part in a stage",
}

IDIOMS: Dict[str, str] = {
    AREA_SCOPE: "Resolve the crawl prefix/exact boundary from the start URL and gate every discovered path against it.",
    AREA_PATTERNS: "Validate includePaths/excludePaths as a unit against the per-field and request-wide budgets before compiling.",
    AREA_SEARCH: "Plan the query operators, relax inurl/intitle to result-side enforcement, and filter by category.",
    AREA_ENGINES: "Score engines by requested features and waterfall through fallbacks within the retry budget.",
    AREA_RETRIES: "Cap retries per reason with shared budgets so a scrape cannot loop on feature toggles or prefetches.",
    AREA_POLICY: "Hold the lockdown invariant, enforce concurrency limits, and gate engines by profile and cache policy.",
    AREA_HOOKS: "Route every stage through the hook points so extensions can observe or transform without coupling.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "scope_leak": {
        "description": "A discovered path outside the resolved crawl scope is followed, so the crawl escapes its boundary",
        "affirm": r"path outside the crawl scope is followed|crawl escapes the scope|out-of-scope path followed",
        "guard": r"path checked against the crawl scope|within the crawl scope|scope boundary enforced",
    },
    "pattern_over_budget": {
        "description": "Path patterns exceed the per-field or request-wide budget, so compile work is unbounded",
        "affirm": r"path patterns exceed the budget|patterns over the per-field cap|unbounded pattern compile work",
        "guard": r"patterns within the budget|budget enforced before compiling|patterns validated against the cap",
    },
    "operator_misapplied": {
        "description": "A search operator is not enforced on results, so site:/inurl:/intitle: filters leak through",
        "affirm": r"operator not enforced on results|inurl or intitle filter leaked|site filter dropped",
        "guard": r"operators enforced on results|filters applied to returned results|operators planned and applied",
    },
    "engine_fallback_broken": {
        "description": "A scrape engine fallback is not policy-gated, so it can run when profile or lockdown forbids it",
        "affirm": r"engine fallback not policy gated|fallback runs when .*forbids|lockdown engine not blocked",
        "guard": r"engine fallback policy gated|profile policy enforced on fallback|lockdown blocks the engine",
    },
    "retry_unbounded": {
        "description": "A retry reason has no shared budget, so a scrape loops on feature toggles or prefetches",
        "affirm": r"retry reason with no budget|unbounded feature toggle retries|scrape loops on prefetches",
        "guard": r"retry budget enforced|shared retry budget|retry capped per reason",
    },
    "injection_unchecked": {
        "description": "Page content reaches an LLM-backed format without the prompt-injection guard scanning it",
        "affirm": r"content reaches the llm without the injection guard|prompt injection guard skipped|unchecked content to the llm",
        "guard": r"prompt injection guard ran|content scanned before the llm|injection check applied",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

SEARCH_CATEGORIES = ("research", "pdf", "developer", "gov")
ENGINE_NAMES = ("wikipedia", "playwright", "fetch", "pdf", "document")
HOOK_KINDS = ("observe", "await", "transform")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_HOOKS, ("hook", "hooks", "observe", "await", "transform", "extension", "hook point")),
    (AREA_RETRIES, ("retry", "retries", "fallback", "waterfall", "scrape retry", "prefetch")),
    (AREA_ENGINES, ("engine", "engines", "scrape engine", "feature flag", "playwright", "fetch engine", "engine selection")),
    (AREA_SEARCH, ("search", "query", "operator", "site:", "inurl", "intitle", "category filter", "serp")),
    (AREA_PATTERNS, ("pattern", "patterns", "includepaths", "excludepaths", "path regex", "regex")),
    (AREA_POLICY, ("robots", "lockdown", "concurrency", "policy", "robots.txt", "cache policy")),
    (AREA_SCOPE, ("scope", "crawl scope", "prefix", "exact", "within scope", "boundary")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Firecrawl pattern area, most-specific first.

    Defaults to ``scope`` — the crawl boundary everything is gated by —
    when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_SCOPE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SCOPE])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def crawl_scope_decision(pathname: str) -> Dict[str, object]:
    """Decide the Firecrawl crawl-scope resolution.

    Mirrors firecrawl's ``getCrawlScope``: a pathname ending in ``/`` scopes
    to that prefix; a document segment (``.ext``) scopes to the directory
    prefix; anything else scopes to a prefix with an exact path alongside.

    Args:
        pathname: the URL pathname to resolve a scope from.

    Returns:
        A dict: ``{"prefix", "exact", "reason"}``.
    """
    if not pathname.startswith("/"):
        pathname = "/" + pathname
    if pathname.endswith("/"):
        return {"prefix": pathname, "exact": None,
                "reason": "pathname ends in / so the crawl scopes to that prefix with no exact path"}
    last_slash = pathname.rfind("/")
    segment = pathname[last_slash + 1:]
    if re.search(r"\.[A-Za-z0-9]{2,}$", segment):
        return {"prefix": pathname[: last_slash + 1], "exact": None,
                "reason": "pathname is a document segment, so the scope is its directory prefix"}
    return {"prefix": pathname + "/", "exact": pathname,
            "reason": "pathname is a directory-like path, so the scope is the prefix plus an exact path"}


def within_crawl_scope_decision(path: str, prefix: str, exact) -> Dict[str, object]:
    """Decide the Firecrawl within-scope check.

    Mirrors firecrawl's ``isWithinCrawlScope``: a path is in scope when it
    equals the exact path or starts with the prefix.

    Args:
        path: the discovered path to check.
        prefix: the resolved crawl prefix.
        exact: the exact path allowed alongside the prefix, or None.

    Returns:
        A dict: ``{"within", "reason"}``.
    """
    within = path == exact or path.startswith(prefix)
    return {"within": within,
            "reason": ("path equals the exact path or starts with the prefix"
                       if within else "path is outside both the exact path and the prefix")}


def path_pattern_budget_decision(count: int, total_chars: int) -> Dict[str, object]:
    """Decide the Firecrawl path-pattern budget.

    Mirrors firecrawl's ``collectPathPatternIssues``: each field accepts at
    most 1000 patterns of at most 2000 chars, and the request-wide budget
    is 1000 patterns / 100k chars across include and exclude combined.

    Args:
        count: total pattern count across both fields.
        total_chars: total pattern characters across both fields.

    Returns:
        A dict: ``{"within_budget", "reason"}``.
    """
    if count > 1000 or total_chars > 100_000:
        return {"within_budget": False,
                "reason": "path patterns exceed the request-wide budget of 1000 patterns / 100k chars"}
    return {"within_budget": True,
            "reason": "path patterns within the 1000-pattern / 100k-char request-wide budget"}


def operator_plan_decision(relaxed: bool) -> Dict[str, object]:
    """Decide the Firecrawl search operator plan.

    Mirrors firecrawl's ``planOperatorQuery``: because providers apply
    ``site:`` combined with ``inurl:``/``intitle:`` inconsistently, that
    combination is sent as ``site:`` plus plain terms and the
    ``inurl:``/``intitle:`` filters are applied to the returned results
    (``relaxed``).

    Args:
        relaxed: whether inurl/intitle were stripped and enforced on results.

    Returns:
        A dict: ``{"relaxed", "reason"}``.
    """
    if relaxed:
        return {"relaxed": True,
                "reason": "inurl/intitle stripped from the query and enforced on the returned results"}
    return {"relaxed": False,
            "reason": "operators sent to the provider as written; no result-side relaxation"}


def search_syntax_decision(query: str) -> Dict[str, object]:
    """Decide the Firecrawl search-syntax detection.

    Mirrors firecrawl's ``usesSearchSyntax``: a query uses search syntax
    when it has a quoted phrase, a ``name:value`` token such as ``site:``
    or ``filetype:``, or an OR/``|`` between terms; a routed search sends
    the query text alone and carries none of these.

    Args:
        query: the search query.

    Returns:
        A dict: ``{"uses_syntax", "reason"}``.
    """
    q = query or ""
    if '"' in q:
        return {"uses_syntax": True, "reason": "query contains a quoted phrase"}
    if re.search(r"(?:^|[\s(-])[a-z]+:\S", q, re.IGNORECASE):
        return {"uses_syntax": True, "reason": "query contains a name:value operator token"}
    if re.search(r"(?:^|[\s(])(?:OR|\|)(?=[\s)(]|$)", q):
        return {"uses_syntax": True, "reason": "query joins terms with OR or |"}
    return {"uses_syntax": False, "reason": "query carries no search syntax; sent as plain text"}


def search_category_decision(category: str) -> Dict[str, object]:
    """Decide the Firecrawl search-category filter.

    Mirrors firecrawl's search-query builder: a category filter is one of
    research, pdf, developer or gov, each with its own default site set.

    Args:
        category: the category filter name.

    Returns:
        A dict: ``{"category", "reason"}``.
    """
    choices = {
        "research": "research: default research site set (arxiv, scholar, pubmed, etc.)",
        "pdf": "pdf: filter to PDF documents",
        "developer": "developer: filter to developer documentation",
        "gov": "gov: filter to government sites",
    }
    key = str(category or "").strip().lower()
    return {"category": key,
            "reason": choices.get(key, "unrecognised category; use research, pdf, developer or gov")}


def engine_selection_decision(feature_match: bool) -> Dict[str, object]:
    """Decide the Firecrawl scrape-engine selection.

    Mirrors firecrawl's engine registry: engines are scored by how many
    requested feature flags they support, ties broken by quality, and the
    highest-scoring enabled engine is tried first with waterfall fallback.

    Args:
        feature_match: whether the top engine matches the requested features.

    Returns:
        A dict: ``{"selected", "reason"}``.
    """
    if feature_match:
        return {"selected": True,
                "reason": "highest-scoring engine matches the requested feature set; tried first with fallback"}
    return {"selected": False,
            "reason": "no engine matches the requested features; waterfall fallback continues"}


def engine_policy_decision(profile: bool, lockdown: bool, cache: bool) -> Dict[str, object]:
    """Decide the Firecrawl engine-policy gate.

    Mirrors firecrawl's ``isEngineAllowedByPolicy``: a profile must never
    fall back to fetching anonymous content (unless the engine supports the
    profile or is a file prefetch), and lockdown / agent-index-only modes
    forbid non-cache engines.

    Args:
        profile: whether a profile is active.
        lockdown: whether lockdown mode is active.
        cache: whether the engine is a cache engine.

    Returns:
        A dict: ``{"allowed", "reason"}``.
    """
    if profile and not cache:
        return {"allowed": False,
                "reason": "a profile is active but the engine is not profile-capable and not a cache engine"}
    if (lockdown) and not cache:
        return {"allowed": False,
                "reason": "lockdown mode forbids non-cache engines"}
    return {"allowed": True,
            "reason": "engine passes the profile and lockdown policy gates"}


def retry_tracker_decision(reason: str, over_budget: bool) -> Dict[str, object]:
    """Decide the Firecrawl retry-tracker decision.

    Mirrors firecrawl's ``ScrapeRetryTracker``: each retry reason (global,
    feature_toggle, feature_removal, pdf/document antibot, pdf/document
    fetch_proxy) has a per-reason cap, and antibot + fetch_proxy share one
    prefetch budget so a scrape cannot loop on prefetches.

    Args:
        reason: the retry reason.
        over_budget: whether this retry exceeds the reason's budget.

    Returns:
        A dict: ``{"recorded", "reason"}``.
    """
    if over_budget:
        return {"recorded": False,
                "reason": f"retry reason {reason} exceeded its shared budget; ScrapeRetryLimitError raised"}
    return {"recorded": True,
            "reason": f"retry reason {reason} recorded within its per-reason budget"}


def robots_check_decision(lockdown: bool, check_robots: bool) -> Dict[str, object]:
    """Decide the Firecrawl robots-check decision.

    Mirrors firecrawl's ``shouldCheckRobots``: the invariant "lockdown never
    fetches robots.txt" is load-bearing for the lockdown guarantee, so
    robots.txt is only fetched when lockdown is off and the caller opted in.

    Args:
        lockdown: whether lockdown mode is active.
        check_robots: whether the caller requested a robots check.

    Returns:
        A dict: ``{"checked", "reason"}``.
    """
    if lockdown:
        return {"checked": False,
                "reason": "lockdown never fetches robots.txt; the invariant is load-bearing"}
    if check_robots:
        return {"checked": True,
                "reason": "lockdown off and the caller opted in; robots.txt will be fetched"}
    return {"checked": False,
            "reason": "lockdown off but the caller did not opt in; robots.txt not fetched"}


def concurrency_limit_decision(limited: bool) -> Dict[str, object]:
    """Decide the Firecrawl concurrency-limit decision.

    Mirrors firecrawl's concurrency-limit layer: per-team active-job
    tracking bounds how many scrape/crawl jobs run at once, and a full
    queue surfaces a bounded ``QueueFullError`` instead of unbounded load.

    Args:
        limited: whether the concurrency limit is enforced.

    Returns:
        A dict: ``{"limited", "reason"}``.
    """
    if limited:
        return {"limited": True,
                "reason": "per-team concurrency limit enforced; a full queue surfaces a bounded QueueFullError"}
    return {"limited": False,
            "reason": "no concurrency limit; the queue can accumulate unbounded load"}


def hook_kind_decision(kind: str) -> Dict[str, object]:
    """Decide the Firecrawl hook-kind decision.

    Mirrors firecrawl's hook system: each hook point has a fixed kind —
    ``observe`` (caller does not wait, errors isolated), ``await`` (caller
    waits sequentially, errors may propagate) or ``transform`` (like await,
    each handler may return a replacement value).

    Args:
        kind: the hook kind.

    Returns:
        A dict: ``{"kind", "reason"}``.
    """
    choices = {
        "observe": "observe: caller does not wait and cannot fail; handler errors are reported and isolated",
        "await": "await: caller waits for handlers sequentially; a handler error may propagate",
        "transform": "transform: like await, and each handler may return a replacement value",
    }
    key = str(kind or "").strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised hook kind; use observe, await or transform")}


def prompt_injection_guard_decision(checked: bool, scanned_fully: bool) -> Dict[str, object]:
    """Decide the Firecrawl prompt-injection-guard decision.

    Mirrors firecrawl's ``performPromptInjectionGuard``: the guard runs
    before every LLM-backed format so blocked content never reaches one;
    if the page exceeds the scan cap the guard reports it was not fully
    scanned and is not billed.

    Args:
        checked: whether the guard ran.
        scanned_fully: whether all page content was scanned.

    Returns:
        A dict: ``{"guarded", "reason"}``.
    """
    if not checked:
        return {"guarded": False,
                "reason": "prompt-injection guard did not run; content could reach the LLM unchecked"}
    if scanned_fully:
        return {"guarded": True,
                "reason": "prompt-injection guard scanned the full page before the LLM format"}
    return {"guarded": True,
            "reason": "prompt-injection guard could not scan all page content; warned and not billed"}


def sitemap_decision(gzipped_size: int) -> Dict[str, object]:
    """Decide the Firecrawl sitemap gunzip bound.

    Mirrors firecrawl's sitemap processing: a gzipped sitemap is decompressed
    under a hard size bound (50 MB); an inflated sitemap raises a bounded
    ``SitemapError`` rather than exhausting memory.

    Args:
        gzipped_size: the decompressed sitemap size in bytes.

    Returns:
        A dict: ``{"bounded", "reason"}``.
    """
    if gzipped_size > 50 * 1024 * 1024:
        return {"bounded": False,
                "reason": "gzipped sitemap inflates past the 50 MB limit; bounded SitemapError raised"}
    return {"bounded": True,
            "reason": "gzipped sitemap decompressed within the 50 MB bound"}


def operator_parse_decision(has_operators: bool) -> Dict[str, object]:
    """Decide the Firecrawl operator-parse decision.

    Mirrors firecrawl's parseQueryOperators: site:/inurl:/intitle: (and
    their negated forms) are extracted from the query, skipping
    operator-like text inside quoted phrases.

    Args:
        has_operators: whether the query parsed to any operators.

    Returns:
        A dict: ``{"parsed", "reason"}``.
    """
    if has_operators:
        return {"parsed": True,
                "reason": "site/inurl/intitle operators (and negations) parsed from the query, quoted phrases skipped"}
    return {"parsed": False,
            "reason": "no operators parsed from the query; sent as plain terms"}

def unsupported_or_decision(unsupported: bool) -> Dict[str, object]:
    """Decide the Firecrawl unsupported-OR decision.

    Mirrors firecrawl's hasUnsupportedOr: OR/| joining anything other than
    site: operators cannot be represented by the matcher, so the query is
    sent as-is with no operators and no relaxation.

    Args:
        unsupported: whether the query has an unsupported OR/| join.

    Returns:
        A dict: ``{"passthrough", "reason"}``.
    """
    if unsupported:
        return {"passthrough": True,
                "reason": "OR/| joins non-site terms; the matcher cannot represent it, so the query passes through unmodified"}
    return {"passthrough": False,
            "reason": "no unsupported OR/| join; operators are planned normally"}

def engine_time_budget_decision(within: bool) -> Dict[str, object]:
    """Decide the Firecrawl engine-time-budget decision.

    Mirrors firecrawl's engine registry: each engine carries a
    maxReasonableTime (default 30000 ms) upper bound before it waterfalls
    to the next engine in the fallback chain.

    Args:
        within: whether the engine completed within its maxReasonableTime.

    Returns:
        A dict: ``{"within_budget", "reason"}``.
    """
    if within:
        return {"within_budget": True,
                "reason": "engine completed within its maxReasonableTime bound; no waterfall needed"}
    return {"within_budget": False,
            "reason": "engine exceeded its maxReasonableTime bound; waterfall to the next engine"}

def path_pattern_issue_decision(kind: str) -> Dict[str, object]:
    """Decide the Firecrawl path-pattern-issue decision.

    Mirrors firecrawl's ``collectPathPatternIssues``: an issue is one of
    four kinds — ``shape`` (not an array of strings), ``field-cap`` (a
    field exceeds its cap), ``budget`` (the request-wide budget is
    exceeded) or ``syntax`` (a pattern does not compile) — and nothing is
    compiled once any cap is exceeded.

    Args:
        kind: the path-pattern issue kind.

    Returns:
        A dict: ``{"kind", "reason"}``.
    """
    choices = {
        "shape": "shape: the field is not an array of strings",
        "field-cap": "field-cap: a single field exceeds its count or length cap",
        "budget": "budget: both fields together exceed the request-wide budget",
        "syntax": "syntax: a pattern does not compile with the engine",
    }
    key = str(kind or "").strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised issue kind; use shape, field-cap, budget or syntax")}

def domain_filter_decision(filtered: bool) -> Dict[str, object]:
    """Decide the Firecrawl domain-filter decision.

    Mirrors firecrawl's search-query builder: the domain filter builds
    OR-joined ``site:`` includes and ``-site:`` excludes; dropping the
    filter would leak off-domain results, so it must be applied.

    Args:
        filtered: whether the domain filter was applied.

    Returns:
        A dict: ``{"filtered", "reason"}``.
    """
    if filtered:
        return {"filtered": True,
                "reason": "domain filter applied as OR-joined site: includes and -site: excludes, preventing off-domain leakage"}
    return {"filtered": False,
            "reason": "domain filter dropped; off-domain results leak into the search"}

def job_kind_decision(kind: str) -> Dict[str, object]:
    """Decide the Firecrawl job-kind decision.

    Mirrors firecrawl's ``scrapeJobKind``: a job is a ``crawl`` (kickoff,
    kickoff_sitemap, or a crawl_id with crawlerOptions), a ``batchScrape``
    (a crawl_id without crawlerOptions) or a ``scrape``.

    Args:
        kind: the job kind.

    Returns:
        A dict: ``{"kind", "reason"}``.
    """
    choices = {
        "crawl": "crawl: kickoff, kickoff_sitemap, or a crawl_id carrying crawlerOptions",
        "batchscrape": "batchScrape: a crawl_id without crawlerOptions",
        "scrape": "scrape: a single-URL scrape job",
    }
    key = str(kind or "").strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised job kind; use crawl, batchScrape or scrape")}

# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class FirecrawlReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_firecrawl_code(text: str) -> FirecrawlReview:
    """Review a Firecrawl concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return FirecrawlReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: FirecrawlReview) -> str:
    """Render a FirecrawlReview as a short deterministic report."""
    lines = [f"Firecrawl review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
