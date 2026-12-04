"""Tests for the Quarkus security patterns runtime module (S445)."""

from capri_runtime.quarkus_security_patterns import (
    AREA_AUTHZ, AREA_AUTH, AREA_RATE_LIMIT, AREA_SECRETS_CORS, AREA_SQL,
    AREA_VALIDATION, ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area,
    detect_anti_pattern, format_review, review_quarkus_security_code,
    select_idiom,
)

AREAS = {AREA_AUTH, AREA_AUTHZ, AREA_VALIDATION, AREA_SQL, AREA_SECRETS_CORS, AREA_RATE_LIMIT}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_auth(self):
        assert classify_pattern_area("jwt oidc authentication") == AREA_AUTH

    def test_classify_authz(self):
        assert classify_pattern_area("rolesallowed rbac hasrole") == AREA_AUTHZ

    def test_classify_validation(self):
        assert classify_pattern_area("bean validation dto @valid") == AREA_VALIDATION

    def test_classify_sql(self):
        assert classify_pattern_area("panache sql injection parameterized") == AREA_SQL

    def test_classify_secrets_cors(self):
        assert classify_pattern_area("secrets cors vault") == AREA_SECRETS_CORS

    def test_classify_rate_limit(self):
        assert classify_pattern_area("rate limit audit log cve") == AREA_RATE_LIMIT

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
        assert "missing_validation" in detect_anti_pattern("@POST\npublic Response create(UserDto dto)\n")

    def test_validation_clean(self):
        assert "missing_validation" not in detect_anti_pattern("@POST\npublic Response create(@Valid CreateUserDto dto)\n")

    def test_string_concatenated_sql(self):
        assert "string_concatenated_sql" in detect_anti_pattern("createNativeQuery(\"SELECT * FROM u WHERE n = '\" + name + \"'\")\n")

    def test_hardcoded_secrets(self):
        assert "hardcoded_secrets" in detect_anti_pattern("quarkus.oidc.credentials.secret=hardcodedvalue123\n")

    def test_secrets_placeholder_clean(self):
        assert "hardcoded_secrets" not in detect_anti_pattern("quarkus.oidc.credentials.secret=${OIDC_SECRET}\n")

    def test_cors_wildcard(self):
        assert "cors_wildcard" in detect_anti_pattern("quarkus.http.cors.origins=*\n")

    def test_plaintext_password(self):
        assert "plaintext_password" in detect_anti_pattern("user.password = \"plaintext123\";\n")

    def test_missing_role_check(self):
        assert "missing_role_check" in detect_anti_pattern("@Path(\"/api/admin\")\npublic Response get() {}\n")

    def test_role_check_clean(self):
        code = "@Path(\"/api/admin\")\n@RolesAllowed(\"ADMIN\")\npublic Response get() {}\n"
        assert "missing_role_check" not in detect_anti_pattern(code)

    def test_insecure_jwt_config(self):
        assert "insecure_jwt_config" in detect_anti_pattern("mp.jwt.verify.publickey.location=\n")

    def test_jwt_config_clean(self):
        assert "insecure_jwt_config" not in detect_anti_pattern("mp.jwt.verify.publickey.location=publicKey.pem\n")

    def test_logging_pii(self):
        assert "logging_pii" in detect_anti_pattern("System.out.println(\"password=\" + password);\n")

    def test_clean_code_no_anti(self):
        assert detect_anti_pattern("@RolesAllowed(\"ADMIN\")\n@Valid CreateUserDto dto\n") == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_quarkus_security_code("@RolesAllowed(\"ADMIN\")\n@Valid CreateUserDto dto\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_quarkus_security_code("@RolesAllowed(\"ADMIN\")\n@Valid CreateUserDto dto\n")
        try:
            rv.area = AREA_AUTH
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_quarkus_security_code("quarkus.http.cors.origins=*\n")
        assert "cors_wildcard" in rv.anti_patterns

    def test_format_review(self):
        rv = review_quarkus_security_code("@RolesAllowed(\"ADMIN\")\n@Valid CreateUserDto dto\n")
        text = format_review(rv)
        assert "Quarkus Security Review" in text
        assert rv.area in text


def test_quarkus_security_patterns_authentication_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_authorization_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_authorization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_authorization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_input_validation_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_input_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_input_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_sql_injection_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_sql_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_sql_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_secrets_cors_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_secrets_cors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_secrets_cors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_rate_limiting_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_rate_limiting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_rate_limiting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_missing_validation_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_missing_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_missing_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_string_concatenated_sql_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_string_concatenated_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_string_concatenated_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_hardcoded_secrets_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_hardcoded_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_hardcoded_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_cors_wildcard_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_cors_wildcard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_cors_wildcard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_plaintext_password_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_plaintext_password_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_plaintext_password_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_missing_role_check_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_missing_role_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_missing_role_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_insecure_jwt_config_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_insecure_jwt_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_insecure_jwt_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quarkus_security_patterns_anti_logging_pii_decision():
    import capri_runtime.quarkus_security_patterns as m
    r1 = m.quarkus_security_patterns_anti_logging_pii_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quarkus_security_patterns_anti_logging_pii_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
