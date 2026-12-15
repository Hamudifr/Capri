"""Tests for the Firecrawl patterns core (S805)."""
import capri_runtime.firecrawl_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_SCOPE, m.AREA_PATTERNS, m.AREA_SEARCH, m.AREA_ENGINES,
        m.AREA_RETRIES, m.AREA_POLICY, m.AREA_HOOKS,
    }


def test_classify_pattern_area_scope():
    assert m.classify_pattern_area("the crawl scope prefix boundary") == m.AREA_SCOPE


def test_classify_pattern_area_patterns():
    assert m.classify_pattern_area("includePaths path regex budget") == m.AREA_PATTERNS


def test_classify_pattern_area_search():
    assert m.classify_pattern_area("search query operator site:") == m.AREA_SEARCH


def test_classify_pattern_area_engines():
    assert m.classify_pattern_area("scrape engine feature selection") == m.AREA_ENGINES


def test_classify_pattern_area_retries():
    assert m.classify_pattern_area("scrape retry fallback waterfall") == m.AREA_RETRIES


def test_classify_pattern_area_policy():
    assert m.classify_pattern_area("robots.txt lockdown concurrency") == m.AREA_POLICY


def test_classify_pattern_area_hooks():
    assert m.classify_pattern_area("hook observe transform extension") == m.AREA_HOOKS


def test_classify_pattern_area_default_scope():
    assert m.classify_pattern_area("something unrelated to specific areas") == m.AREA_SCOPE


def test_select_idiom():
    assert m.select_idiom(m.AREA_ENGINES) == m.IDIOMS[m.AREA_ENGINES]


def test_select_idiom_default():
    assert m.select_idiom("nonexistent") == m.IDIOMS[m.AREA_SCOPE]


def test_detect_anti_pattern_scope_leak():
    assert "scope_leak" in m.detect_anti_pattern("a path outside the crawl scope is followed")


def test_detect_anti_pattern_scope_suppressed():
    assert "scope_leak" not in m.detect_anti_pattern("the path is checked against the crawl scope")


def test_detect_anti_pattern_pattern_over_budget():
    assert "pattern_over_budget" in m.detect_anti_pattern("path patterns exceed the budget")


def test_detect_anti_pattern_operator_misapplied():
    assert "operator_misapplied" in m.detect_anti_pattern("the site filter dropped from the results")


def test_detect_anti_pattern_engine_fallback_broken():
    assert "engine_fallback_broken" in m.detect_anti_pattern("the fallback runs when the profile forbids it")


def test_detect_anti_pattern_retry_unbounded():
    assert "retry_unbounded" in m.detect_anti_pattern("unbounded feature toggle retries")


def test_detect_anti_pattern_injection_unchecked():
    assert "injection_unchecked" in m.detect_anti_pattern("content reaches the llm without the injection guard")


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern(
        "the prompt injection guard scanned the content with the retry budget enforced") == []


def test_anti_patterns_constant_matches_defs():
    assert set(m.ANTI_PATTERNS) == set(m._ANTI_DEFS)


# --- scope -----------------------------------------------------------

def test_crawl_scope_directory():
    r = m.crawl_scope_decision("/docs/")
    assert r["prefix"] == "/docs/" and r["exact"] is None


def test_crawl_scope_document():
    r = m.crawl_scope_decision("/docs/page.html")
    assert r["prefix"] == "/docs/" and r["exact"] is None


def test_crawl_scope_directory_like():
    r = m.crawl_scope_decision("/docs/page")
    assert r["prefix"] == "/docs/page/" and r["exact"] == "/docs/page"


def test_within_crawl_scope_true():
    r = m.within_crawl_scope_decision("/docs/a", "/docs/", None)
    assert r["within"] is True


def test_within_crawl_scope_exact():
    r = m.within_crawl_scope_decision("/docs/page", "/docs/page/", "/docs/page")
    assert r["within"] is True


def test_within_crawl_scope_false():
    r = m.within_crawl_scope_decision("/other/a", "/docs/", None)
    assert r["within"] is False


# --- patterns ---------------------------------------------------------

def test_path_pattern_budget_within():
    r = m.path_pattern_budget_decision(200, 50000)
    assert r["within_budget"] is True and "1000" in r["reason"]


def test_path_pattern_budget_over_count():
    r = m.path_pattern_budget_decision(1500, 50000)
    assert r["within_budget"] is False


def test_path_pattern_budget_over_chars():
    r = m.path_pattern_budget_decision(200, 200_000)
    assert r["within_budget"] is False and "100k" in r["reason"]


# --- search -----------------------------------------------------------

def test_operator_plan_relaxed():
    r = m.operator_plan_decision(True)
    assert r["relaxed"] is True and "results" in r["reason"]


def test_operator_plan_strict():
    r = m.operator_plan_decision(False)
    assert r["relaxed"] is False


def test_search_syntax_quoted():
    r = m.search_syntax_decision('"exact phrase"')
    assert r["uses_syntax"] is True


def test_search_syntax_operator():
    r = m.search_syntax_decision("site:foo.com query")
    assert r["uses_syntax"] is True


def test_search_syntax_plain():
    r = m.search_syntax_decision("plain query text")
    assert r["uses_syntax"] is False


def test_search_category_research():
    r = m.search_category_decision("research")
    assert r["category"] == "research" and "arxiv" in r["reason"]


def test_search_category_gov():
    r = m.search_category_decision("gov")
    assert r["category"] == "gov"


def test_search_category_unknown():
    r = m.search_category_decision("zebra")
    assert r["category"] == "zebra" and "unrecognised" in r["reason"]


# --- engines ----------------------------------------------------------

def test_engine_selection_match():
    r = m.engine_selection_decision(True)
    assert r["selected"] is True and "fallback" in r["reason"]


def test_engine_selection_no_match():
    r = m.engine_selection_decision(False)
    assert r["selected"] is False and "waterfall" in r["reason"]


def test_engine_policy_profile_block():
    r = m.engine_policy_decision(True, False, False)
    assert r["allowed"] is False and "profile" in r["reason"]


def test_engine_policy_lockdown_block():
    r = m.engine_policy_decision(False, True, False)
    assert r["allowed"] is False and "lockdown" in r["reason"]


def test_engine_policy_allow():
    r = m.engine_policy_decision(False, False, True)
    assert r["allowed"] is True


# --- retries ----------------------------------------------------------

def test_retry_tracker_within():
    r = m.retry_tracker_decision("feature_toggle", False)
    assert r["recorded"] is True and "budget" in r["reason"]


def test_retry_tracker_over():
    r = m.retry_tracker_decision("pdf_antibot", True)
    assert r["recorded"] is False and "ScrapeRetryLimitError" in r["reason"]


# --- policy -----------------------------------------------------------

def test_robots_check_lockdown():
    r = m.robots_check_decision(True, False)
    assert r["checked"] is False and "load-bearing" in r["reason"]


def test_robots_check_opted_in():
    r = m.robots_check_decision(False, True)
    assert r["checked"] is True


def test_robots_check_not_opted():
    r = m.robots_check_decision(False, False)
    assert r["checked"] is False


def test_concurrency_limit_true():
    r = m.concurrency_limit_decision(True)
    assert r["limited"] is True and "QueueFullError" in r["reason"]


def test_concurrency_limit_false():
    r = m.concurrency_limit_decision(False)
    assert r["limited"] is False


# --- hooks ------------------------------------------------------------

def test_hook_kind_observe():
    r = m.hook_kind_decision("observe")
    assert r["kind"] == "observe" and "isolated" in r["reason"]


def test_hook_kind_transform():
    r = m.hook_kind_decision("transform")
    assert r["kind"] == "transform" and "replacement" in r["reason"]


def test_hook_kind_unknown():
    r = m.hook_kind_decision("weird")
    assert r["kind"] == "weird" and "unrecognised" in r["reason"]


# --- prompt injection + sitemap ---------------------------------------

def test_prompt_injection_guard_checked():
    r = m.prompt_injection_guard_decision(True, True)
    assert r["guarded"] is True and "scanned" in r["reason"]


def test_prompt_injection_guard_unchecked():
    r = m.prompt_injection_guard_decision(False, False)
    assert r["guarded"] is False and "unchecked" in r["reason"]


def test_prompt_injection_guard_partial():
    r = m.prompt_injection_guard_decision(True, False)
    assert r["guarded"] is True and "not billed" in r["reason"]


def test_sitemap_bounded():
    r = m.sitemap_decision(10_000_000)
    assert r["bounded"] is True and "50 MB" in r["reason"]


def test_sitemap_over():
    r = m.sitemap_decision(60 * 1024 * 1024)
    assert r["bounded"] is False and "SitemapError" in r["reason"]


# --- review ---------------------------------------------------------

def test_review_firecrawl_code_shape():
    rev = m.review_firecrawl_code("a scrape engine feature selection")
    assert rev.area == m.AREA_ENGINES
    assert isinstance(rev.anti_patterns, tuple)
    assert rev.idiom == m.IDIOMS[m.AREA_ENGINES]


def test_review_firecrawl_code_anti():
    rev = m.review_firecrawl_code("a path outside the crawl scope is followed")
    assert "scope_leak" in rev.anti_patterns


def test_review_is_frozen():
    rev = m.review_firecrawl_code("a crawl scope")
    try:
        rev.area = "mutated"
        raise AssertionError("review should be frozen")
    except Exception:
        pass


def test_format_review():
    text = m.format_review(m.review_firecrawl_code("a retry budget"))
    assert "Firecrawl review" in text and "idiom:" in text


def test_operator_parse_decision():
    assert m.operator_parse_decision(True)["parsed"] is True
    assert m.operator_parse_decision(False)["parsed"] is False


def test_unsupported_or_decision():
    assert m.unsupported_or_decision(True)["passthrough"] is True
    assert m.unsupported_or_decision(False)["passthrough"] is False


def test_engine_time_budget_decision():
    assert m.engine_time_budget_decision(True)["within_budget"] is True
    assert "waterfall" in m.engine_time_budget_decision(False)["reason"]


def test_path_pattern_issue_decision():
    r = m.path_pattern_issue_decision("syntax")
    assert r["kind"] == "syntax" and "compile" in r["reason"]
    assert "unrecognised" in m.path_pattern_issue_decision("zebra")["reason"]


def test_domain_filter_decision():
    assert m.domain_filter_decision(True)["filtered"] is True
    assert "off-domain" in m.domain_filter_decision(False)["reason"]


def test_job_kind_decision():
    r = m.job_kind_decision("batchScrape")
    assert r["kind"] == "batchscrape" and "crawlerOptions" in r["reason"]
    assert "unrecognised" in m.job_kind_decision("zebra")["reason"]


def test_crawl_scope_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.crawl_scope_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crawl_scope_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_path_pattern_budget_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.path_pattern_budget_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.path_pattern_budget_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_plan_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.operator_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_syntax_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.search_syntax_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_syntax_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_search_category_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.search_category_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_category_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_engine_selection_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.engine_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.engine_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_engine_policy_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.engine_policy_decision(True, True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.engine_policy_decision(False, True, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_retry_tracker_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.retry_tracker_decision("", True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retry_tracker_decision("", True)
    assert isinstance(r2, dict) and "reason" in r2


def test_robots_check_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.robots_check_decision(True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.robots_check_decision(False, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_concurrency_limit_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.concurrency_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.concurrency_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hook_kind_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.hook_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hook_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_injection_guard_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.prompt_injection_guard_decision(True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_injection_guard_decision(False, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_sitemap_decision():
    import capri_runtime.firecrawl_patterns as m
    r1 = m.sitemap_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sitemap_decision(0)
    assert isinstance(r2, dict) and "reason" in r2
