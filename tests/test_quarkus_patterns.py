import dataclasses

import pytest

from capri_runtime.quarkus_patterns import (
    AREA_SERVICES, AREA_REST, AREA_REPOSITORY, AREA_VALIDATION,
    AREA_EXCEPTIONS, AREA_CACHING, AREA_ASYNC, AREA_CONFIG,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    QuarkusReview, review_quarkus_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_SERVICES, AREA_REST, AREA_REPOSITORY, AREA_VALIDATION,
            AREA_EXCEPTIONS, AREA_CACHING, AREA_ASYNC, AREA_CONFIG,
        }

    def test_services(self):
        assert classify_pattern_area("service layer service applicationscoped transactional constructor injection event service event tracking") == AREA_SERVICES

    def test_rest(self):
        assert classify_pattern_area("rest api rest jax-rs resource request mapping pagination resteasy path") == AREA_REST

    def test_repository(self):
        assert classify_pattern_area("repository panache data access persist find query hibernate") == AREA_REPOSITORY

    def test_validation(self):
        assert classify_pattern_area("dto dtos validation bean validation valid notblank notnull record") == AREA_VALIDATION

    def test_exceptions(self):
        assert classify_pattern_area("exception mapping exceptionmapper exception error response provider") == AREA_EXCEPTIONS

    def test_caching(self):
        assert classify_pattern_area("caching cache cacheresult cacheinvalidate cacheinvalidateall") == AREA_CACHING

    def test_async(self):
        assert classify_pattern_area("async completablefuture camel route message rabbitmq producertemplate") == AREA_ASYNC

    def test_config(self):
        assert classify_pattern_area("configuration config yaml profile configproperty health check environment variable") == AREA_CONFIG

    def test_default_services(self):
        assert classify_pattern_area("some unrelated topic") == AREA_SERVICES


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_services_idiom(self):
        assert "constructor injection" in select_idiom(AREA_SERVICES)

    def test_caching_idiom(self):
        assert "@CacheInvalidate" in select_idiom(AREA_CACHING)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_SERVICES]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "logic_in_resource", "missing_transactional", "missing_validation",
            "broad_exception_no_log", "field_injection", "hardcoded_config",
            "missing_cache_invalidation",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "@Path(\"/api/documents\")\n"
            "public class DocumentResource {\n"
            "  private final DocumentService documentService;\n"
            "  public DocumentResource(DocumentService documentService) { this.documentService = documentService; }\n"
            "  @POST\n"
            "  public Response create(@Valid CreateDocumentRequest request, @Context UriInfo uriInfo) {\n"
            "    Document document = documentService.create(request);\n"
            "    return Response.created(uriInfo.getAbsolutePathBuilder().build()).entity(DocumentResponse.from(document)).build();\n"
            "  }\n"
            "}\n"
            "@ApplicationScoped\n"
            "@RequiredArgsConstructor\n"
            "public class DocumentService {\n"
            "  private final DocumentRepository repo;\n"
            "  @Transactional\n"
            "  public Document create(CreateDocumentRequest request) {\n"
            "    Document document = new Document();\n"
            "    document.setReferenceNumber(request.referenceNumber());\n"
            "    repo.persist(document);\n"
            "    return document;\n"
            "  }\n"
            "}\n"
            "@ApplicationScoped\n"
            "public class DocumentCacheService {\n"
            "  @CacheResult(cacheName = \"document-cache\")\n"
            "  public Optional<Document> getById(@CacheKey Long id) { return repo.findByIdOptional(id); }\n"
            "  @CacheInvalidate(cacheName = \"document-cache\")\n"
            "  public void evict(@CacheKey Long id) {}\n"
            "}\n"
        )
        assert detect_anti_pattern(code) == []

    def test_logic_in_resource(self):
        code = (
            "@Path(\"/api/documents\")\n"
            "public class DocumentResource {\n"
            "  @POST\n"
            "  public Response create(CreateDocumentRequest request) {\n"
            "    Document document = new Document();\n"
            "    repo.persist(document);\n"
            "    return Response.created(uri).build();\n"
            "  }\n"
            "}\n"
        )
        assert "logic_in_resource" in detect_anti_pattern(code)

    def test_thin_resource_not_flagged(self):
        code = (
            "@Path(\"/api/documents\")\n"
            "public class DocumentResource {\n"
            "  private final DocumentService documentService;\n"
            "  public DocumentResource(DocumentService documentService) { this.documentService = documentService; }\n"
            "  @POST\n"
            "  public Response create(@Valid CreateDocumentRequest request) {\n"
            "    return Response.created(documentService.create(request)).build();\n"
            "  }\n"
            "}\n"
        )
        assert "logic_in_resource" not in detect_anti_pattern(code)

    def test_missing_transactional(self):
        code = (
            "@ApplicationScoped\n"
            "public class DocumentService {\n"
            "  public Document create(CreateDocumentRequest request) {\n"
            "    Document document = new Document();\n"
            "    repo.persist(document);\n"
            "    return document;\n"
            "  }\n"
            "}\n"
        )
        assert "missing_transactional" in detect_anti_pattern(code)

    def test_with_transactional_not_flagged(self):
        code = (
            "@ApplicationScoped\n"
            "public class DocumentService {\n"
            "  @Transactional\n"
            "  public Document create(CreateDocumentRequest request) {\n"
            "    repo.persist(document);\n"
            "    return document;\n"
            "  }\n"
            "}\n"
        )
        assert "missing_transactional" not in detect_anti_pattern(code)

    def test_missing_validation(self):
        code = (
            "@Path(\"/api/documents\")\n"
            "public class DocumentResource {\n"
            "  @POST\n"
            "  public Response create(CreateDocumentRequest request) {\n"
            "    return Response.created(documentService.create(request)).build();\n"
            "  }\n"
            "}\n"
        )
        assert "missing_validation" in detect_anti_pattern(code)

    def test_with_valid_not_flagged(self):
        code = (
            "@Path(\"/api/documents\")\n"
            "public class DocumentResource {\n"
            "  @POST\n"
            "  public Response create(@Valid CreateDocumentRequest request) {\n"
            "    return Response.created(documentService.create(request)).build();\n"
            "  }\n"
            "}\n"
        )
        assert "missing_validation" not in detect_anti_pattern(code)

    def test_broad_exception_no_log(self):
        code = (
            "public void process() {\n"
            "  try {\n"
            "    doWork();\n"
            "  } catch (Exception ex) {\n"
            "    throw ex;\n"
            "  }\n"
            "}\n"
        )
        assert "broad_exception_no_log" in detect_anti_pattern(code)

    def test_logged_exception_not_flagged(self):
        code = (
            "public void process() {\n"
            "  try {\n"
            "    doWork();\n"
            "  } catch (Exception ex) {\n"
            "    log.error(\"failed\", ex);\n"
            "    throw ex;\n"
            "  }\n"
            "}\n"
        )
        assert "broad_exception_no_log" not in detect_anti_pattern(code)

    def test_field_injection(self):
        code = "@Inject\n  private DocumentRepository repo;\n"
        assert "field_injection" in detect_anti_pattern(code)

    def test_constructor_injection_not_flagged(self):
        code = "private final DocumentRepository repo;\n  public DocumentService(DocumentRepository repo) { this.repo = repo; }\n"
        assert "field_injection" not in detect_anti_pattern(code)

    def test_hardcoded_config(self):
        code = "quarkus:\n  datasource:\n    password: hardcodedpassword123\n"
        assert "hardcoded_config" in detect_anti_pattern(code)

    def test_env_config_not_flagged(self):
        code = "quarkus:\n  datasource:\n    password: ${DB_PASSWORD}\n"
        assert "hardcoded_config" not in detect_anti_pattern(code)

    def test_missing_cache_invalidation(self):
        code = (
            "@ApplicationScoped\n"
            "public class DocumentCacheService {\n"
            "  @CacheResult(cacheName = \"document-cache\")\n"
            "  public Optional<Document> getById(@CacheKey Long id) { return repo.findByIdOptional(id); }\n"
            "  public void update() { repo.persist(document); }\n"
            "}\n"
        )
        assert "missing_cache_invalidation" in detect_anti_pattern(code)

    def test_with_cache_invalidate_not_flagged(self):
        code = (
            "@ApplicationScoped\n"
            "public class DocumentCacheService {\n"
            "  @CacheResult(cacheName = \"document-cache\")\n"
            "  public Optional<Document> getById(@CacheKey Long id) { return repo.findByIdOptional(id); }\n"
            "  @CacheInvalidate(cacheName = \"document-cache\")\n"
            "  public void evict(@CacheKey Long id) {}\n"
            "}\n"
        )
        assert "missing_cache_invalidation" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "@Path(\"/api/documents\")\n"
            "public class DocumentResource {\n"
            "  @POST\n"
            "  public Response create(CreateDocumentRequest request) {\n"
            "    Document document = new Document();\n"
            "    repo.persist(document);\n"
            "    return Response.created(uri).build();\n"
            "  }\n"
            "}\n"
        )
        review = review_quarkus_code(code)
        assert review.area == AREA_SERVICES or review.area in (AREA_REST, AREA_REPOSITORY)
        assert "logic_in_resource" in review.anti_patterns
        assert "missing_validation" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "@ApplicationScoped\n"
            "@RequiredArgsConstructor\n"
            "public class DocumentService {\n"
            "  private final DocumentRepository repo;\n"
            "  @Transactional\n"
            "  public Document create(CreateDocumentRequest request) {\n"
            "    repo.persist(document);\n"
            "    return document;\n"
            "  }\n"
            "}\n"
        )
        review = review_quarkus_code(code)
        assert review.area == AREA_SERVICES
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_quarkus_code("@ApplicationScoped\nclass S {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_quarkus_code("async completablefuture camel route message rabbitmq")
        assert review.area == AREA_ASYNC
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = QuarkusReview(
            area=AREA_CACHING,
            anti_patterns=("missing_cache_invalidation",),
            idiom="Use @CacheResult for reads and @CacheInvalidate on writes",
        )
        text = format_review(review)
        assert "Quarkus Pattern Review" in text
        assert "caching" in text
        assert "missing_cache_invalidation" in text
        assert "@CacheInvalidate" in text

    def test_format_review_no_anti_patterns(self):
        review = QuarkusReview(area=AREA_CONFIG, anti_patterns=(), idiom="externalize config to YAML")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_quarkus_patterns_service_layer_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_rest_api_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_rest_api_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_rest_api_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_repository_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_repository_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_repository_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_dtos_validation_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_dtos_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_dtos_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_exception_mapping_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_exception_mapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_exception_mapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_caching_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_async_camel_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_async_camel_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_async_camel_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_configuration_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_configuration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_configuration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_anti_logic_in_resource_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_anti_logic_in_resource_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_anti_logic_in_resource_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_anti_missing_transactional_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_anti_missing_transactional_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_anti_missing_transactional_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_anti_missing_validation_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_anti_missing_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_anti_missing_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_anti_broad_exception_no_log_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_anti_broad_exception_no_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_anti_broad_exception_no_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_anti_field_injection_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_anti_field_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_anti_field_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_anti_hardcoded_config_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_anti_hardcoded_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_anti_hardcoded_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_patterns_anti_missing_cache_invalidation_decision():
    import capri_runtime.quarkus_patterns as m
    r1 = m.quarkus_patterns_anti_missing_cache_invalidation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_patterns_anti_missing_cache_invalidation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
