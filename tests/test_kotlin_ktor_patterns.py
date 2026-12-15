import dataclasses

import pytest

from capri_runtime.kotlin_ktor_patterns import (
    AREA_STRUCTURE, AREA_ROUTING, AREA_SERIALIZATION, AREA_AUTH,
    AREA_ERRORS, AREA_DI, AREA_WEBSOCKETS, AREA_TESTING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    KtorReview, review_ktor_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_STRUCTURE, AREA_ROUTING, AREA_SERIALIZATION, AREA_AUTH,
            AREA_ERRORS, AREA_DI, AREA_WEBSOCKETS, AREA_TESTING,
        }

    def test_structure(self):
        assert classify_pattern_area("application structure project layout application module entry point plugin wiring main()") == AREA_STRUCTURE

    def test_routing(self):
        assert classify_pattern_area("routing dsl routing route call.receive call.respond route group parameters") == AREA_ROUTING

    def test_serialization(self):
        assert classify_pattern_area("serialization content negotiation contentnegotiation serializable kotlinx.serialization json") == AREA_SERIALIZATION

    def test_auth(self):
        assert classify_pattern_area("authentication jwt authenticate principal jwtprincipal auth routes") == AREA_AUTH

    def test_errors(self):
        assert classify_pattern_area("error handling status pages statuspages exception handler error response") == AREA_ERRORS

    def test_di(self):
        assert classify_pattern_area("dependency injection koin module single inject dependency wiring") == AREA_DI

    def test_websockets(self):
        assert classify_pattern_area("websocket websockets frame websocket route pingperiod") == AREA_WEBSOCKETS

    def test_testing(self):
        assert classify_pattern_area("testing testapplication integration test test module funspec") == AREA_TESTING

    def test_default_structure(self):
        assert classify_pattern_area("some unrelated topic") == AREA_STRUCTURE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_structure_idiom(self):
        assert "module" in select_idiom(AREA_STRUCTURE)

    def test_di_idiom(self):
        assert "Koin" in select_idiom(AREA_DI)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_STRUCTURE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "logic_in_route", "missing_validation", "missing_auth",
            "broad_exception_no_log", "hardcoded_secret", "unvalidated_route_param",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'fun Route.userRoutes() {\n'
            '  val userService by inject<UserService>()\n'
            '  route("/users") {\n'
            '    get {\n'
            '      call.respond(userService.getAll())\n'
            '    }\n'
            '    authenticate("jwt") {\n'
            '      post {\n'
            '        val request = call.receive<CreateUserRequest>()\n'
            '        require(request.name.isNotBlank()) { "Name required" }\n'
            '        call.respond(HttpStatusCode.Created, userService.create(request))\n'
            '      }\n'
            '    }\n'
            '  }\n'
            '}\n'
            'install(StatusPages) {\n'
            '  exception<Throwable> { call, cause ->\n'
            '    call.application.log.error("Unhandled", cause)\n'
            '    call.respond(HttpStatusCode.InternalServerError, ApiResponse.error("err"))\n'
            '  }\n'
            '}\n'
        )
        assert detect_anti_pattern(code) == []

    def test_logic_in_route(self):
        code = 'route("/users") {\n  get {\n    val users = repository.findAll()\n    call.respond(users)\n  }\n}'
        assert "logic_in_route" in detect_anti_pattern(code)

    def test_thin_route_not_flagged(self):
        code = 'route("/users") {\n  val userService by inject<UserService>()\n  get {\n    call.respond(userService.getAll())\n  }\n}'
        assert "logic_in_route" not in detect_anti_pattern(code)

    def test_missing_validation(self):
        code = 'post {\n  val request = call.receive<CreateUserRequest>()\n  call.respond(userService.create(request))\n}'
        assert "missing_validation" in detect_anti_pattern(code)

    def test_with_validation_not_flagged(self):
        code = 'post {\n  val request = call.receive<CreateUserRequest>()\n  require(request.name.isNotBlank()) { "Name required" }\n  call.respond(userService.create(request))\n}'
        assert "missing_validation" not in detect_anti_pattern(code)

    def test_missing_auth(self):
        code = 'route("/users") {\n  post {\n    val request = call.receive<CreateUserRequest>()\n    call.respond(userService.create(request))\n  }\n}'
        assert "missing_auth" in detect_anti_pattern(code)

    def test_with_auth_not_flagged(self):
        code = 'route("/users") {\n  authenticate("jwt") {\n    post {\n      val request = call.receive<CreateUserRequest>()\n      call.respond(userService.create(request))\n    }\n  }\n}'
        assert "missing_auth" not in detect_anti_pattern(code)

    def test_broad_exception_no_log(self):
        code = 'install(StatusPages) {\n  exception<Throwable> { call, cause ->\n    call.respond(HttpStatusCode.InternalServerError, ApiResponse.error("err"))\n  }\n}'
        assert "broad_exception_no_log" in detect_anti_pattern(code)

    def test_logged_exception_not_flagged(self):
        code = 'install(StatusPages) {\n  exception<Throwable> { call, cause ->\n    call.application.log.error("Unhandled", cause)\n    call.respond(HttpStatusCode.InternalServerError, ApiResponse.error("err"))\n  }\n}'
        assert "broad_exception_no_log" not in detect_anti_pattern(code)

    def test_hardcoded_secret(self):
        code = "jwt:\n  secret: 'supersecretjwtvalue1234567890'\n"
        assert "hardcoded_secret" in detect_anti_pattern(code)

    def test_env_secret_not_flagged(self):
        code = "jwt:\n  secret: ${JWT_SECRET}\n"
        assert "hardcoded_secret" not in detect_anti_pattern(code)

    def test_unvalidated_route_param(self):
        code = 'get("/{id}") {\n  val id = call.parameters["id"]\n  call.respond(userService.getById(id))\n}'
        assert "unvalidated_route_param" in detect_anti_pattern(code)

    def test_validated_route_param_not_flagged(self):
        code = 'get("/{id}") {\n  val id = call.parameters["id"] ?: return@get call.respond(HttpStatusCode.BadRequest)\n  call.respond(userService.getById(id))\n}'
        assert "unvalidated_route_param" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            'route("/users") {\n'
            '  get {\n'
            '    val id = call.parameters["id"]\n'
            '    val users = repository.findAll()\n'
            '    call.respond(users)\n'
            '  }\n'
            '}\n'
            'jwt:\n  secret: "supersecretjwtvalue1234567890"\n'
        )
        review = review_ktor_code(code)
        assert "logic_in_route" in review.anti_patterns
        assert "unvalidated_route_param" in review.anti_patterns
        assert "hardcoded_secret" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            'fun Route.userRoutes() {\n'
            '  val userService by inject<UserService>()\n'
            '  route("/users") {\n'
            '    get {\n'
            '      call.respond(userService.getAll())\n'
            '    }\n'
            '  }\n'
            '}\n'
        )
        review = review_ktor_code(code)
        assert review.area == AREA_ROUTING
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_ktor_code("fun Application.module() {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_ktor_code("dependency injection koin module single inject dependency wiring")
        assert review.area == AREA_DI
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = KtorReview(
            area=AREA_AUTH,
            anti_patterns=("missing_auth",),
            idiom="Protect routes with authenticate blocks and extract principals via JWT",
        )
        text = format_review(review)
        assert "Ktor Pattern Review" in text
        assert "authentication" in text
        assert "missing_auth" in text
        assert "authenticate" in text

    def test_format_review_no_anti_patterns(self):
        review = KtorReview(area=AREA_WEBSOCKETS, anti_patterns=(), idiom="configure the WebSockets plugin")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_kotlin_ktor_patterns_application_structure_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_application_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_application_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_routing_dsl_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_routing_dsl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_routing_dsl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_serialization_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_serialization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_serialization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_authentication_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_error_handling_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_dependency_injection_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_websockets_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_websockets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_websockets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_testing_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_anti_logic_in_route_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_anti_logic_in_route_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_anti_logic_in_route_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_anti_missing_validation_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_anti_missing_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_anti_missing_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_anti_missing_auth_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_anti_missing_auth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_anti_missing_auth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_anti_broad_exception_no_log_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_anti_broad_exception_no_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_anti_broad_exception_no_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_anti_hardcoded_secret_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_anti_hardcoded_secret_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_anti_hardcoded_secret_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_kotlin_ktor_patterns_anti_unvalidated_route_param_decision():
    import capri_runtime.kotlin_ktor_patterns as m
    r1 = m.kotlin_ktor_patterns_anti_unvalidated_route_param_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.kotlin_ktor_patterns_anti_unvalidated_route_param_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
