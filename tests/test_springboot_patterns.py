import dataclasses

import pytest

from capri_runtime.springboot_patterns import (
    AREA_REST, AREA_REPOSITORY, AREA_SERVICES, AREA_DTOS,
    AREA_CACHING, AREA_ASYNC, AREA_LOGGING, AREA_PRODUCTION,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    SpringBootReview, review_springboot_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_REST, AREA_REPOSITORY, AREA_SERVICES, AREA_DTOS,
            AREA_CACHING, AREA_ASYNC, AREA_LOGGING, AREA_PRODUCTION,
        }

    def test_rest(self):
        assert classify_pattern_area("rest api controller request mapping pagination sorting restcontroller getmapping") == AREA_REST

    def test_repository(self):
        assert classify_pattern_area("repository spring data jpa jparepository custom query pageable") == AREA_REPOSITORY

    def test_services(self):
        assert classify_pattern_area("service layer service transactional transaction business logic service") == AREA_SERVICES

    def test_dtos(self):
        assert classify_pattern_area("dto dtos validation record bean validation notblank notnull") == AREA_DTOS

    def test_caching(self):
        assert classify_pattern_area("caching cache cacheable cacheevict enablecaching") == AREA_CACHING

    def test_async(self):
        assert classify_pattern_area("async completablefuture background job scheduled async processing") == AREA_ASYNC

    def test_logging(self):
        assert classify_pattern_area("logging slf4j logger logback request logging structured logging") == AREA_LOGGING

    def test_production(self):
        assert classify_pattern_area("production defaults constructor injection problem details pool sizing null-safety readonly") == AREA_PRODUCTION

    def test_default_rest(self):
        assert classify_pattern_area("some unrelated topic") == AREA_REST


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_rest_idiom(self):
        assert "thin" in select_idiom(AREA_REST)

    def test_production_idiom(self):
        assert "constructor injection" in select_idiom(AREA_PRODUCTION)

    def test_caching_idiom(self):
        assert "cacheevict" in select_idiom(AREA_CACHING).lower() or "eviction" in select_idiom(AREA_CACHING).lower()

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_REST]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "logic_in_controller", "field_injection", "missing_transactional",
            "trust_forwarded_for", "broad_exception_no_log", "missing_validation",
            "missing_cache_evict",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "@RestController\n"
            "class MarketController {\n"
            "  private final MarketService marketService;\n"
            "  MarketController(MarketService marketService) { this.marketService = marketService; }\n"
            "  @PostMapping\n"
            "  ResponseEntity<MarketResponse> create(@Valid @RequestBody CreateMarketRequest request) {\n"
            "    Market market = marketService.create(request);\n"
            "    return ResponseEntity.status(HttpStatus.CREATED).body(MarketResponse.from(market));\n"
            "  }\n"
            "}\n"
            "@Service\n"
            "class MarketService {\n"
            "  @Transactional\n"
            "  Market create(CreateMarketRequest request) { return repo.save(entity); }\n"
            "  @Cacheable(value = \"market\", key = \"#id\")\n"
            "  Market getById(Long id) { return repo.findById(id).orElseThrow(); }\n"
            "  @CacheEvict(value = \"market\", key = \"#id\")\n"
            "  void evict(Long id) {}\n"
            "  catch (Exception ex) { log.error(\"failed\", ex); throw ex; }\n"
            "}\n"
        )
        assert detect_anti_pattern(code) == []

    def test_logic_in_controller(self):
        code = (
            "@RestController\n"
            "class MarketController {\n"
            "  @PostMapping\n"
            "  ResponseEntity<MarketResponse> create(@RequestBody CreateMarketRequest request) {\n"
            "    Market market = marketRepo.save(entity);\n"
            "    return ResponseEntity.status(HttpStatus.CREATED).body(MarketResponse.from(market));\n"
            "  }\n"
            "}\n"
        )
        assert "logic_in_controller" in detect_anti_pattern(code)

    def test_thin_controller_not_flagged(self):
        code = (
            "@RestController\n"
            "class MarketController {\n"
            "  private final MarketService marketService;\n"
            "  MarketController(MarketService marketService) { this.marketService = marketService; }\n"
            "  @PostMapping\n"
            "  ResponseEntity<MarketResponse> create(@Valid @RequestBody CreateMarketRequest request) {\n"
            "    return ResponseEntity.status(HttpStatus.CREATED).body(MarketResponse.from(marketService.create(request)));\n"
            "  }\n"
            "}\n"
        )
        assert "logic_in_controller" not in detect_anti_pattern(code)

    def test_field_injection(self):
        code = "@Autowired\n  private MarketService marketService;\n"
        assert "field_injection" in detect_anti_pattern(code)

    def test_constructor_injection_not_flagged(self):
        code = "private final MarketService marketService;\n  MarketController(MarketService marketService) { this.marketService = marketService; }\n"
        assert "field_injection" not in detect_anti_pattern(code)

    def test_missing_transactional(self):
        code = "@Service\nclass MarketService {\n  Market create() { return repo.save(entity); }\n}\n"
        assert "missing_transactional" in detect_anti_pattern(code)

    def test_with_transactional_not_flagged(self):
        code = "@Service\nclass MarketService {\n  @Transactional\n  Market create() { return repo.save(entity); }\n}\n"
        assert "missing_transactional" not in detect_anti_pattern(code)

    def test_trust_forwarded_for(self):
        code = "String clientIp = request.getHeader(\"X-Forwarded-For\");\n"
        assert "trust_forwarded_for" in detect_anti_pattern(code)

    def test_get_remote_addr_not_flagged(self):
        code = "String clientIp = request.getRemoteAddr();\n"
        assert "trust_forwarded_for" not in detect_anti_pattern(code)

    def test_broad_exception_no_log(self):
        code = "catch (Exception ex) { throw ex; }\n"
        assert "broad_exception_no_log" in detect_anti_pattern(code)

    def test_logged_exception_not_flagged(self):
        code = "catch (Exception ex) { log.error(\"failed\", ex); throw ex; }\n"
        assert "broad_exception_no_log" not in detect_anti_pattern(code)

    def test_missing_validation(self):
        code = "@PostMapping\n  ResponseEntity<MarketResponse> create(@RequestBody CreateMarketRequest request) {\n"
        assert "missing_validation" in detect_anti_pattern(code)

    def test_with_validation_not_flagged(self):
        code = "@PostMapping\n  ResponseEntity<MarketResponse> create(@Valid @RequestBody CreateMarketRequest request) {\n"
        assert "missing_validation" not in detect_anti_pattern(code)

    def test_missing_cache_evict(self):
        code = (
            "@Cacheable(value = \"market\", key = \"#id\")\n"
            "  Market getById(Long id) { return repo.findById(id).orElseThrow(); }\n"
            "  Market update() { return repo.save(entity); }\n"
        )
        assert "missing_cache_evict" in detect_anti_pattern(code)

    def test_with_cache_evict_not_flagged(self):
        code = (
            "@Cacheable(value = \"market\", key = \"#id\")\n"
            "  Market getById(Long id) { return repo.findById(id).orElseThrow(); }\n"
            "  @CacheEvict(value = \"market\", key = \"#id\")\n"
            "  void evict(Long id) {}\n"
        )
        assert "missing_cache_evict" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "@RestController\n"
            "class MarketController {\n"
            "  @PostMapping\n"
            "  ResponseEntity<MarketResponse> create(@RequestBody CreateMarketRequest request) {\n"
            "    Market market = marketRepo.save(entity);\n"
            "    return ResponseEntity.status(HttpStatus.CREATED).body(MarketResponse.from(market));\n"
            "  }\n"
            "}\n"
        )
        review = review_springboot_code(code)
        assert review.area == AREA_REST
        assert "logic_in_controller" in review.anti_patterns
        assert "missing_validation" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "@RestController\n"
            "class MarketController {\n"
            "  private final MarketService marketService;\n"
            "  MarketController(MarketService marketService) { this.marketService = marketService; }\n"
            "  @PostMapping\n"
            "  ResponseEntity<MarketResponse> create(@Valid @RequestBody CreateMarketRequest request) {\n"
            "    return ResponseEntity.status(HttpStatus.CREATED).body(MarketResponse.from(marketService.create(request)));\n"
            "  }\n"
            "}\n"
        )
        review = review_springboot_code(code)
        assert review.area == AREA_REST
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_springboot_code("@RestController\nclass C {}\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_springboot_code("repository spring data jpa jparepository pageable")
        assert review.area == AREA_REPOSITORY
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = SpringBootReview(
            area=AREA_SERVICES,
            anti_patterns=("missing_transactional",),
            idiom="Mark write methods @Transactional",
        )
        text = format_review(review)
        assert "Spring Boot Pattern Review" in text
        assert "service_layer" in text
        assert "missing_transactional" in text
        assert "@Transactional" in text

    def test_format_review_no_anti_patterns(self):
        review = SpringBootReview(area=AREA_ASYNC, anti_patterns=(), idiom="use @Async")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_springboot_patterns_rest_api_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_rest_api_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_rest_api_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_repository_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_repository_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_repository_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_service_layer_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_dtos_validation_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_dtos_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_dtos_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_caching_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_async_processing_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_async_processing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_async_processing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_logging_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_logging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_logging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_production_defaults_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_production_defaults_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_production_defaults_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_anti_logic_in_controller_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_anti_logic_in_controller_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_anti_logic_in_controller_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_anti_field_injection_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_anti_field_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_anti_field_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_anti_missing_transactional_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_anti_missing_transactional_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_anti_missing_transactional_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_anti_trust_forwarded_for_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_anti_trust_forwarded_for_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_anti_trust_forwarded_for_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_anti_broad_exception_no_log_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_anti_broad_exception_no_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_anti_broad_exception_no_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_anti_missing_validation_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_anti_missing_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_anti_missing_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_patterns_anti_missing_cache_evict_decision():
    import capri_runtime.springboot_patterns as m
    r1 = m.springboot_patterns_anti_missing_cache_evict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_patterns_anti_missing_cache_evict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
