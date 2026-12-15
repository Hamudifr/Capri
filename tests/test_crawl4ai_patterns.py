"""Tests for the Crawl4AI patterns core (S785)."""
import capri_runtime.crawl4ai_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_OUTPUT, m.AREA_EXTRACTION, m.AREA_SEARCH, m.AREA_BROWSER,
        m.AREA_PROXY, m.AREA_SCHEMA,
    }


def test_classify_pattern_area_proxy():
    assert m.classify_pattern_area("manage proxies for the crawl") == m.AREA_PROXY


def test_classify_pattern_area_schema():
    assert m.classify_pattern_area("specify the extraction schema") == m.AREA_SCHEMA


def test_classify_pattern_area_output_default():
    assert m.classify_pattern_area("crawl output to markdown") == m.AREA_OUTPUT


def test_select_idiom():
    assert m.select_idiom(m.AREA_BROWSER) == m.IDIOMS[m.AREA_BROWSER]


def test_detect_anti_pattern_output_uncleaned():
    hits = m.detect_anti_pattern("crawled output as raw html")
    assert "output_uncleaned" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("clean markdown output")
    assert "output_uncleaned" not in hits


def test_detect_anti_pattern_proxy_unmanaged():
    hits = m.detect_anti_pattern("crawl with no proxy management")
    assert "proxy_unmanaged" in hits


def test_detect_anti_pattern_schema_unspecified():
    hits = m.detect_anti_pattern("extraction with no schema")
    assert "schema_unspecified" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "clean markdown output with a specified schema, managed browser and managed proxy")
    assert hits == []


def test_output_kind_markdown():
    assert m.output_kind_decision("markdown for rag")["output_kind"] == "markdown"


def test_output_kind_json():
    assert m.output_kind_decision("structured json")["output_kind"] == "json"


def test_output_kind_html():
    assert m.output_kind_decision("raw html")["output_kind"] == "html"


def test_extraction_decision():
    assert m.extraction_decision(True)["structured"] is True


def test_search_decision():
    assert m.search_decision(False)["searched"] is False


def test_browser_decision():
    assert m.browser_decision(True)["managed"] is True


def test_proxy_decision():
    assert m.proxy_decision(False)["managed"] is False


def test_schema_decision_empty():
    assert m.schema_decision("")["specified"] is False


def test_schema_decision_specified():
    assert m.schema_decision("product")["specified"] is True


def test_review_and_format():
    review = m.review_crawl4ai_code("manage proxies for the crawl")
    assert review.area == m.AREA_PROXY
    text = m.format_review(review)
    assert "proxy" in text
    assert "idiom" in text


# --- deepened distillations (S796) ------------------------------------

def test_cache_on():
    assert m.cache_decision(True)["cached"] is True


def test_cache_off():
    assert m.cache_decision(False)["cached"] is False


def test_markdown_on():
    assert m.markdown_decision(True)["markdown"] is True


def test_markdown_off():
    assert m.markdown_decision(False)["markdown"] is False


def test_javascript_on():
    assert m.javascript_decision(True)["rendered"] is True


def test_javascript_off():
    assert m.javascript_decision(False)["rendered"] is False


# --- deepened-further distillations (S798) --------------------------

def test_async_on():
    assert m.async_decision(True)["async"] is True


def test_async_off():
    assert m.async_decision(False)["async"] is False


def test_delay_on():
    assert m.delay_decision(True)["delayed"] is True


def test_delay_off():
    assert m.delay_decision(False)["delayed"] is False


def test_js_execute_on():
    assert m.js_execute_decision(True)["executed"] is True


def test_js_execute_off():
    assert m.js_execute_decision(False)["executed"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_cache_mode_enabled():
    assert m.cache_mode_decision("enabled")["cache_mode"] == "enabled"


def test_cache_mode_disabled():
    assert m.cache_mode_decision("disabled")["cache_mode"] == "disabled"


def test_proxy_rotation_on():
    assert m.proxy_rotation_decision(True)["rotated"] is True


def test_proxy_rotation_off():
    assert m.proxy_rotation_decision(False)["rotated"] is False


def test_user_agent_generated():
    assert m.user_agent_decision(True)["generated"] is True


def test_user_agent_default():
    assert m.user_agent_decision(False)["generated"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_extraction_strategy():
    assert m.extraction_strategy_decision("llm")["extraction_strategy"] == "llm"


def test_chunking_strategy():
    assert m.chunking_strategy_decision(True)["chunked"] is True


def test_deep_crawl():
    assert m.deep_crawl_decision(True)["deep"] is True


def test_deep_crawl_off():
    assert m.deep_crawl_decision(False)["deep"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_crawler_strategy_decision():
    result = m.crawler_strategy_decision("sample")
    assert result["strategy"] == "sample"
    assert "reason" in result

def test_crawler_strategy_decision_default():
    result = m.crawler_strategy_decision("unknown_xyz")
    assert result["strategy"] == "unknown_xyz"
    assert "reason" in result

def test_download_path_decision():
    assert m.download_path_decision(True)["download"] is True

def test_download_path_decision_off():
    assert m.download_path_decision(False)["download"] is False

def test_crawl_error_decision():
    result = m.crawl_error_decision("sample")
    assert result["error_kind"] == "sample"
    assert "reason" in result

def test_crawl_error_decision_default():
    result = m.crawl_error_decision("unknown_xyz")
    assert result["error_kind"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_match_mode_decision():
    result = m.match_mode_decision("sample")
    assert result["mode"] == "sample"
    assert "reason" in result

def test_match_mode_decision_default():
    result = m.match_mode_decision("unknown_xyz")
    assert result["mode"] == "unknown_xyz"
    assert "reason" in result

def test_provenance_decision():
    assert m.provenance_decision(True)["tracked"] is True

def test_provenance_decision_off():
    assert m.provenance_decision(False)["tracked"] is False

def test_browser_config_decision():
    assert m.browser_config_decision(True)["configured"] is True

def test_browser_config_decision_off():
    assert m.browser_config_decision(False)["configured"] is False


def test_output_kind_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.output_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.output_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_schema_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.schema_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.schema_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_cache_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.cache_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cache_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_markdown_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.markdown_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.markdown_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_javascript_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.javascript_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.javascript_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_async_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_delay_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.delay_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.delay_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_js_execute_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.js_execute_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.js_execute_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cache_mode_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.cache_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cache_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_proxy_rotation_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.proxy_rotation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.proxy_rotation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_user_agent_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.user_agent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.user_agent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_extraction_strategy_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.extraction_strategy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.extraction_strategy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_chunking_strategy_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.chunking_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.chunking_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deep_crawl_decision():
    import capri_runtime.crawl4ai_patterns as m
    r1 = m.deep_crawl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deep_crawl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
