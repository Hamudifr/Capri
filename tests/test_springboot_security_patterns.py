"""Tests for the Spring Boot security patterns runtime module (S444)."""

from capri_runtime.springboot_security_patterns import (
    AREA_AUTHZ, AREA_AUTH, AREA_HEADERS_CORS, AREA_SECRETS_CSRF, AREA_SQL,
    AREA_VALIDATION, ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area,
    detect_anti_pattern, format_review, review_springboot_security_code,
    select_idiom,
)

AREAS = {AREA_AUTH, AREA_AUTHZ, AREA_VALIDATION, AREA_SQL, AREA_SECRETS_CSRF, AREA_HEADERS_CORS}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_auth(self):
        assert classify_pattern_area("jwt oauth authentication") == AREA_AUTH

    def test_classify_authz(self):
        assert classify_pattern_area("authorization preauthorize method security") == AREA_AUTHZ

    def test_classify_validation(self):
        assert classify_pattern_area("bean validation dto @valid") == AREA_VALIDATION

    def test_classify_sql(self):
        assert classify_pattern_area("sql injection native query") == AREA_SQL

    def test_classify_secrets_csrf(self):
        assert classify_pattern_area("secrets csrf vault") == AREA_SECRETS_CSRF

    def test_classify_headers_cors(self):
        assert classify_pattern_area("security header cors rate limit") == AREA_HEADERS_CORS

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_AUTH


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_AUTH)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_missing_validation(self):
        assert "missing_validation" in detect_anti_pattern("public User create(@RequestBody UserDto dto)\n")

    def test_validation_clean(self):
        code = "public ResponseEntity create(@Valid @RequestBody CreateUserDto dto)\n"
        assert "missing_validation" not in detect_anti_pattern(code)

    def test_string_concatenated_sql(self):
        code = "@Query(value = \"SELECT * FROM u WHERE n = '\" + name + \"'\", nativeQuery = true)\n"
        assert "string_concatenated_sql" in detect_anti_pattern(code)

    def test_hardcoded_secrets(self):
        assert "hardcoded_secrets" in detect_anti_pattern("password: mySecretPassword123\n")

    def test_secrets_placeholder_clean(self):
        assert "hardcoded_secrets" not in detect_anti_pattern("password: ${DB_PASSWORD}\n")

    def test_disabled_csrf_browser(self):
        assert "disabled_csrf_browser" in detect_anti_pattern("http.csrf(csrf -> csrf.disable())\n// session app\n")

    def test_cors_wildcard(self):
        assert "cors_wildcard" in detect_anti_pattern("config.setAllowedOrigins(List.of(\"*\"));\n")

    def test_plaintext_password(self):
        assert "plaintext_password" in detect_anti_pattern("new User(email, \"plaintext123\");\n")

    def test_missing_method_security(self):
        assert "missing_method_security" in detect_anti_pattern("@PreAuthorize(\"hasRole('ADMIN')\")\npublic List list() {}\n")

    def test_method_security_clean(self):
        code = "@EnableMethodSecurity\n@PreAuthorize(\"hasRole('ADMIN')\")\n"
        assert "missing_method_security" not in detect_anti_pattern(code)

    def test_logging_pii(self):
        assert "logging_pii" in detect_anti_pattern("log.info(\"password={}\", password);\n")

    def test_clean_code_no_anti(self):
        assert detect_anti_pattern("@Valid @RequestBody CreateUserDto dto\n") == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_springboot_security_code("@Valid @RequestBody CreateUserDto dto\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_springboot_security_code("@Valid @RequestBody CreateUserDto dto\n")
        try:
            rv.area = AREA_AUTH
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_springboot_security_code("password: mySecretPassword123\n")
        assert "hardcoded_secrets" in rv.anti_patterns

    def test_format_review(self):
        rv = review_springboot_security_code("@Valid @RequestBody CreateUserDto dto\n")
        text = format_review(rv)
        assert "Spring Boot Security Review" in text
        assert rv.area in text


def test_springboot_security_patterns_authentication_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_authorization_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_authorization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_authorization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_input_validation_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_input_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_input_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_sql_injection_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_sql_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_sql_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_secrets_csrf_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_secrets_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_secrets_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_headers_cors_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_headers_cors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_headers_cors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_missing_validation_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_missing_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_missing_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_string_concatenated_sql_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_string_concatenated_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_string_concatenated_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_hardcoded_secrets_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_hardcoded_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_hardcoded_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_disabled_csrf_browser_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_disabled_csrf_browser_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_disabled_csrf_browser_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_cors_wildcard_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_cors_wildcard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_cors_wildcard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_plaintext_password_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_plaintext_password_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_plaintext_password_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_missing_method_security_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_missing_method_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_missing_method_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_springboot_security_patterns_anti_logging_pii_decision():
    import capri_runtime.springboot_security_patterns as m
    r1 = m.springboot_security_patterns_anti_logging_pii_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.springboot_security_patterns_anti_logging_pii_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
