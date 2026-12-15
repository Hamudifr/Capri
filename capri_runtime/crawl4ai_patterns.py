"""Crawl4AI patterns core (S785).

Deterministic, stdlib-only model of unclecode/crawl4ai — the
Apache-2.0 crawler that turns web pages into clean Markdown for RAG,
extracts structured JSON, searches the live web, and manages browsers
and proxies. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, review, and executable
distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (output_uncleaned, extraction_unstructured, search_unused,
  browser_unmanaged, proxy_unmanaged, schema_unspecified);
* ``output_kind_decision(goal)`` -> the crawl output kind (markdown/json);
* ``extraction_decision(structured)`` -> the extraction decision;
* ``search_decision(searched)`` -> the search decision;
* ``browser_decision(managed)`` -> the browser-management decision;
* ``proxy_decision(managed)`` -> the proxy-management decision;
* ``schema_decision(schema)`` -> the schema decision;
* ``Crawl4AIReview`` / ``review_crawl4ai_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/crawl4ai/``): README,
async_crawler_strategy, async_configs. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_OUTPUT", "AREA_EXTRACTION", "AREA_SEARCH", "AREA_BROWSER",
    "AREA_PROXY", "AREA_SCHEMA",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "OUTPUT_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "output_kind_decision", "extraction_decision", "search_decision",
    "browser_decision", "proxy_decision", "schema_decision",
    "cache_decision", "markdown_decision", "javascript_decision",
    "async_decision", "delay_decision", "js_execute_decision",
    "cache_mode_decision", "proxy_rotation_decision", "user_agent_decision",
    "extraction_strategy_decision", "chunking_strategy_decision", "deep_crawl_decision",
    "Crawl4AIReview", "review_crawl4ai_code", "format_review",
    "crawler_strategy_decision",
    "download_path_decision",
    "crawl_error_decision",
    "match_mode_decision",
    "provenance_decision",
    "browser_config_decision",
]

AREA_OUTPUT = "output"
AREA_EXTRACTION = "extraction"
AREA_SEARCH = "search"
AREA_BROWSER = "browser"
AREA_PROXY = "proxy"
AREA_SCHEMA = "schema"

PATTERN_AREAS: Dict[str, str] = {
    AREA_OUTPUT: "Output: turning crawled pages into clean Markdown for RAG or other LLM-ready output",
    AREA_EXTRACTION: "Extraction: pulling structured JSON out of crawled pages",
    AREA_SEARCH: "Search: searching the live web for URLs and content",
    AREA_BROWSER: "Browser: managing the browser instances that fetch pages",
    AREA_PROXY: "Proxy: managing proxies to route crawl requests",
    AREA_SCHEMA: "Schema: specifying the structured extraction schema",
}

IDIOMS: Dict[str, str] = {
    AREA_OUTPUT: "Crawl pages into clean, LLM-ready Markdown rather than raw HTML.",
    AREA_EXTRACTION: "Extract structured JSON against a schema rather than free-form text.",
    AREA_SEARCH: "Search the live web to discover URLs before crawling them.",
    AREA_BROWSER: "Manage the browser instances that fetch and render pages.",
    AREA_PROXY: "Manage proxies so crawl requests are routed and not blocked.",
    AREA_SCHEMA: "Specify the extraction schema so structured output is well-defined.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "output_uncleaned": {
        "description": "Crawled output that is raw HTML, not clean LLM-ready Markdown",
        "affirm": r"crawled output as raw html|raw html output|output not cleaned to markdown",
        "guard": r"clean markdown output|llm-ready markdown|cleaned markdown",
    },
    "extraction_unstructured": {
        "description": "Extraction that returns free-form text instead of structured JSON",
        "affirm": r"extraction as free-form text|unstructured extraction|extraction without structure",
        "guard": r"structured json extraction|structured extraction|json extraction",
    },
    "search_unused": {
        "description": "A crawl that does not search the web first, so URLs are not discovered",
        "affirm": r"crawl with no search|search not used|urls not discovered by search",
        "guard": r"search used|urls discovered by search|search-first crawl",
    },
    "browser_unmanaged": {
        "description": "A crawl with no browser management, so pages are not rendered reliably",
        "affirm": r"crawl with no browser management|browser not managed|unmanaged browser",
        "guard": r"browser managed|browser instances managed|managed browser",
    },
    "proxy_unmanaged": {
        "description": "A crawl with no proxy management, so requests are easily blocked",
        "affirm": r"crawl with no proxy management|proxy not managed|unmanaged proxy",
        "guard": r"proxy managed|proxies managed|managed proxy",
    },
    "schema_unspecified": {
        "description": "Structured extraction with no schema, so the output shape is undefined",
        "affirm": r"extraction with no schema|schema not specified|undefined extraction shape",
        "guard": r"schema specified|extraction schema defined|schema-defined extraction",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

OUTPUT_KINDS = ("markdown", "json", "html")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_SCHEMA, ("schema", "extraction schema", "structured shape", "json schema")),
    (AREA_PROXY, ("proxy", "proxies", "proxy management", "proxy routing")),
    (AREA_BROWSER, ("browser", "browsers", "browser management", "render pages")),
    (AREA_SEARCH, ("search", "searching", "search the web", "discover urls", "live web")),
    (AREA_EXTRACTION, ("extract", "extraction", "structured json", "structured data", "pull json")),
    (AREA_OUTPUT, ("output", "markdown", "clean markdown", "llm-ready", "crawl output", "rag")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Crawl4AI pattern area, most-specific first.

    Defaults to ``output`` — the central crawl activity — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_OUTPUT


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_OUTPUT])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def output_kind_decision(goal: str) -> str:
    """Decide the Crawl4AI output kind.

    Mirrors Crawl4AI's output: markdown for RAG, json for structured
    data.

    Args:
        goal: the crawl goal.

    Returns:
        One of the output kinds, defaulting to ``markdown``.
    """
    g = str(goal or "").strip().lower()
    if "json" in g or "structured" in g:
        return {"output_kind": "json", "reason": "Decide the Crawl4AI output kind."}
    if "html" in g or "raw" in g:
        return {"output_kind": "html", "reason": "Decide the Crawl4AI output kind."}
    return {"output_kind": "markdown", "reason": "Decide the Crawl4AI output kind."}


def extraction_decision(structured: bool) -> Dict[str, object]:
    """Decide the Crawl4AI extraction decision.

    Mirrors Crawl4AI's extraction: pull structured JSON against a schema.

    Args:
        structured: whether structured extraction is used.

    Returns:
        A dict: ``{"structured", "reason"}``.
    """
    if structured:
        return {"structured": True,
                "reason": "structured JSON extracted against a schema"}
    return {"structured": False,
            "reason": "extraction is free-form text; output is unstructured"}


def search_decision(searched: bool) -> Dict[str, object]:
    """Decide the Crawl4AI search decision.

    Mirrors Crawl4AI's search: search the live web to discover URLs
    before crawling.

    Args:
        searched: whether search is used first.

    Returns:
        A dict: ``{"searched", "reason"}``.
    """
    if searched:
        return {"searched": True, "reason": "live web searched to discover URLs before crawling"}
    return {"searched": False, "reason": "search not used; URLs are not discovered"}


def browser_decision(managed: bool) -> Dict[str, object]:
    """Decide the Crawl4AI browser decision.

    Mirrors Crawl4AI's browser management: browsers fetch and render
    pages.

    Args:
        managed: whether the browser is managed.

    Returns:
        A dict: ``{"managed", "reason"}``.
    """
    if managed:
        return {"managed": True, "reason": "browser instances managed for reliable fetching and rendering"}
    return {"managed": False, "reason": "browser not managed; pages are not rendered reliably"}


def proxy_decision(managed: bool) -> Dict[str, object]:
    """Decide the Crawl4AI proxy decision.

    Mirrors Crawl4AI's proxy management: proxies route crawl requests.

    Args:
        managed: whether proxies are managed.

    Returns:
        A dict: ``{"managed", "reason"}``.
    """
    if managed:
        return {"managed": True, "reason": "proxies managed so crawl requests are routed and not blocked"}
    return {"managed": False, "reason": "proxy not managed; requests are easily blocked"}


def schema_decision(schema: str) -> Dict[str, object]:
    """Decide the Crawl4AI schema decision.

    Mirrors Crawl4AI's extraction schema: the schema defines the
    structured output shape.

    Args:
        schema: the schema name or definition.

    Returns:
        A dict: ``{"specified", "reason"}``.
    """
    s = str(schema or "").strip()
    if not s:
        return {"specified": False,
                "reason": "no schema specified; the structured output shape is undefined"}
    return {"specified": True,
            "reason": f"schema {schema!r} specified; the structured output shape is defined"}


def cache_decision(cached: bool) -> Dict[str, object]:
    """Decide the Crawl4AI cache decision.

    Mirrors Crawl4AI's caching: crawl results are cached so repeated
    fetches of the same page are avoided.

    Args:
        cached: whether crawl caching is enabled.

    Returns:
        A dict: ``{"cached", "reason"}``.
    """
    if cached:
        return {"cached": True,
                "reason": "crawl results cached; repeated fetches of the same page are avoided"}
    return {"cached": False,
            "reason": "crawl results not cached; repeated fetches re-download the page"}


def markdown_decision(markdown: bool) -> Dict[str, object]:
    """Decide the Crawl4AI clean-Markdown decision.

    Mirrors Crawl4AI's output: pages are converted to clean Markdown
    suitable for RAG ingestion.

    Args:
        markdown: whether Markdown output is requested.

    Returns:
        A dict: ``{"markdown", "reason"}``.
    """
    if markdown:
        return {"markdown": True,
                "reason": "page converted to clean Markdown, suited to RAG ingestion"}
    return {"markdown": False,
            "reason": "Markdown output not requested; the page is not cleaned for RAG"}


def javascript_decision(js_rendered: bool) -> Dict[str, object]:
    """Decide the Crawl4AI JavaScript-rendering decision.

    Mirrors Crawl4AI's browser rendering: JavaScript-heavy pages are
    rendered so dynamic content is captured.

    Args:
        js_rendered: whether JavaScript rendering is enabled.

    Returns:
        A dict: ``{"rendered", "reason"}``.
    """
    if js_rendered:
        return {"rendered": True,
                "reason": "JavaScript rendering enabled; dynamic content is captured"}
    return {"rendered": False,
            "reason": "JavaScript rendering disabled; dynamic content is not captured"}


def async_decision(async_run: bool) -> Dict[str, object]:
    """Decide the Crawl4AI async decision.

    Mirrors Crawl4AI's async crawler: crawls run asynchronously via an
    async generator so many pages are fetched concurrently.

    Args:
        async_run: whether the crawl runs asynchronously.

    Returns:
        A dict: ``{"async", "reason"}``.
    """
    if async_run:
        return {"async": True,
                "reason": "crawl runs asynchronously; many pages are fetched concurrently"}
    return {"async": False,
            "reason": "crawl runs synchronously; pages are fetched one at a time"}


def delay_decision(delayed: bool) -> Dict[str, object]:
    """Decide the Crawl4AI delay decision.

    Mirrors Crawl4AI's crawler run config: a delay throttles requests
    so the crawl is polite and avoids rate-limiting.

    Args:
        delayed: whether a request delay is applied.

    Returns:
        A dict: ``{"delayed", "reason"}``.
    """
    if delayed:
        return {"delayed": True,
                "reason": "request delay applied; the crawl is throttled and polite"}
    return {"delayed": False,
            "reason": "no request delay; the crawl may hit rate limits"}


def js_execute_decision(js_executed: bool) -> Dict[str, object]:
    """Decide the Crawl4AI JS-execution decision.

    Mirrors Crawl4AI's crawler run config: arbitrary JavaScript can be
    executed during the crawl to interact with or extract from the page.

    Args:
        js_executed: whether JS is executed during the crawl.

    Returns:
        A dict: ``{"executed", "reason"}``.
    """
    if js_executed:
        return {"executed": True,
                "reason": "JavaScript executed during the crawl; the page is interacted with or extracted"}
    return {"executed": False,
            "reason": "JavaScript not executed during the crawl; no page interaction"}


def cache_mode_decision(mode: str) -> str:
    """Decide the Crawl4AI cache mode.

    Mirrors Crawl4AI's CacheMode: the cache can be enabled, disabled,
    or set to a specific mode for the crawl.

    Args:
        mode: the cache mode description.

    Returns:
        One of ``enabled``, ``disabled``, or ``default``.
    """
    m = str(mode or "").strip().lower()
    if "disable" in m or "off" in m or "none" in m:
        return {"cache_mode": "disabled", "reason": "Decide the Crawl4AI cache mode."}
    if "enable" in m or "on" in m or "full" in m:
        return {"cache_mode": "enabled", "reason": "Decide the Crawl4AI cache mode."}
    return {"cache_mode": "default", "reason": "Decide the Crawl4AI cache mode."}


def proxy_rotation_decision(rotated: bool) -> Dict[str, object]:
    """Decide the Crawl4AI proxy-rotation decision.

    Mirrors Crawl4AI's ProxyRotationStrategy: proxies are rotated so
    requests are spread across a pool and not blocked.

    Args:
        rotated: whether proxies are rotated.

    Returns:
        A dict: ``{"rotated", "reason"}``.
    """
    if rotated:
        return {"rotated": True,
                "reason": "proxies rotated; requests are spread across a pool"}
    return {"rotated": False,
            "reason": "proxies not rotated; requests use a single proxy"}


def user_agent_decision(ua_generated: bool) -> Dict[str, object]:
    """Decide the Crawl4AI user-agent decision.

    Mirrors Crawl4AI's user-agent generation: a valid user agent is
    generated for the crawl so requests look legitimate.

    Args:
        ua_generated: whether a user agent is generated.

    Returns:
        A dict: ``{"generated", "reason"}``.
    """
    if ua_generated:
        return {"generated": True,
                "reason": "user agent generated; requests look legitimate"}
    return {"generated": False,
            "reason": "no user agent generated; requests use the default"}


def extraction_strategy_decision(strategy: str) -> str:
    """Decide the Crawl4AI extraction-strategy decision.

    Mirrors Crawl4AI's ExtractionStrategy: content is extracted via an
    extraction strategy, including an LLM-based extraction strategy.

    Args:
        strategy: the extraction strategy description.

    Returns:
        The lowercased strategy, or ``default`` if unspecified.
    """
    s = str(strategy or "").strip().lower()
    return {"extraction_strategy": s if s else "default", "reason": "Decide the Crawl4AI extraction-strategy decision."}


def chunking_strategy_decision(chunked: bool) -> Dict[str, object]:
    """Decide the Crawl4AI chunking-strategy decision.

    Mirrors Crawl4AI's ChunkingStrategy: extracted content can be
    chunked (for example with regex chunking) before it is returned.

    Args:
        chunked: whether a chunking strategy is applied.

    Returns:
        A dict: ``{"chunked", "reason"}``.
    """
    if chunked:
        return {"chunked": True,
                "reason": "chunking strategy applied; extracted content is split into chunks"}
    return {"chunked": False,
            "reason": "no chunking strategy; extracted content is returned whole"}


def deep_crawl_decision(deep: bool) -> Dict[str, object]:
    """Decide the Crawl4AI deep-crawl decision.

    Mirrors Crawl4AI's DeepCrawlStrategy: a crawl can follow links
    recursively to crawl a site deeply beyond the starting page.

    Args:
        deep: whether a deep-crawl strategy is used.

    Returns:
        A dict: ``{"deep", "reason"}``.
    """
    if deep:
        return {"deep": True,
                "reason": "deep-crawl strategy used; the crawl follows links recursively"}
    return {"deep": False,
            "reason": "no deep-crawl strategy; the crawl stays on the starting page"}


def crawler_strategy_decision(strategy: str) -> Dict[str, object]:
    """Decide the crawler_strategy_decision decision.

Mirrors Crawl4AI's crawler strategies: Playwright-backed or pure HTTP.

    Args:
        strategy: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "playwright": "AsyncPlaywrightCrawlerStrategy drives a real browser",
        "http": "AsyncHTTPCrawlerStrategy issues HTTP requests",
    }
    key = strategy.strip().lower()
    return {"strategy": key,
            "reason": choices.get(key, "unrecognised crawler strategy; default strategy used")}



def download_path_decision(download: bool) -> Dict[str, object]:
    """Decide the download_path_decision decision.

Mirrors Crawl4AI's download handling: ``_safe_download_filepath``
resolves a safe download location.

    Args:
        download: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if download:
        return {"download": True,
                "reason": "_safe_download_filepath resolves a safe download location"}
    return {"download": False,
            "reason": "no download; content returned in memory"}



def crawl_error_decision(error_kind: str) -> Dict[str, object]:
    """Decide the crawl_error_decision decision.

Mirrors Crawl4AI's crawler errors: timeout, HTTP status and generic
HTTP errors.

    Args:
        error_kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "timeout": "ConnectionTimeoutError on a timed-out connection",
        "status": "HTTPStatusError on a non-success status",
        "http": "HTTPCrawlerError base for crawler failures",
    }
    key = error_kind.strip().lower()
    return {"error_kind": key,
            "reason": choices.get(key, "unrecognised crawl error; generic HTTPCrawlerError")}


def match_mode_decision(mode: str) -> Dict[str, object]:
    """Decide the match_mode_decision decision.

Mirrors Crawl4AI's configs: MatchMode selects how extracted content
is matched.

    Args:
        mode: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "all": "MatchMode.ALL requires all selectors to match",
        "any": "MatchMode.ANY requires any selector to match",
    }
    key = mode.strip().lower()
    return {"mode": key,
            "reason": choices.get(key, "unrecognised match mode; ALL default")}



def provenance_decision(tracked: bool) -> Dict[str, object]:
    """Decide the provenance_decision decision.

Mirrors Crawl4AI's configs: Provenance tracks the source of a
config value.

    Args:
        tracked: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if tracked:
        return {"tracked": True,
                "reason": "Provenance tracks the source of a config value"}
    return {"tracked": False,
            "reason": "config provenance not tracked"}



def browser_config_decision(configured: bool) -> Dict[str, object]:
    """Decide the browser_config_decision decision.

Mirrors Crawl4AI's configs: BrowserConfig configures the browser.

    Args:
        configured: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if configured:
        return {"configured": True,
                "reason": "BrowserConfig configures the browser"}
    return {"configured": False,
            "reason": "browser not configured; defaults used"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class Crawl4AIReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_crawl4ai_code(text: str) -> Crawl4AIReview:
    """Review a Crawl4AI concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return Crawl4AIReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: Crawl4AIReview) -> str:
    """Render a Crawl4AIReview as a short deterministic report."""
    lines = [f"Crawl4AI review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
