import dataclasses

import pytest

from capri_runtime.security_review_patterns import (
    AREA_SECRETS, AREA_INPUT, AREA_SQL, AREA_AUTH,
    AREA_XSS, AREA_CSRF, AREA_RATE, AREA_DATA,
    AREA_BLOCKCHAIN, AREA_DEPENDENCIES,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    SecurityReviewResult, review_security_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 10
        assert set(PATTERN_AREAS) == {
            AREA_SECRETS, AREA_INPUT, AREA_SQL, AREA_AUTH,
            AREA_XSS, AREA_CSRF, AREA_RATE, AREA_DATA,
            AREA_BLOCKCHAIN, AREA_DEPENDENCIES,
        }

    def test_secrets(self):
        assert classify_pattern_area("secret api key credential env var environment variable hardcoded") == AREA_SECRETS

    def test_input(self):
        assert classify_pattern_area("input validation user input file upload schema validation whitelist") == AREA_INPUT

    def test_sql(self):
        assert classify_pattern_area("sql injection parameterized query sql query concatenated sql database query") == AREA_SQL

    def test_auth(self):
        assert classify_pattern_area("authentication authorization jwt httponly cookie row level security rbac") == AREA_AUTH

    def test_xss(self):
        assert classify_pattern_area("xss sanitize html content security policy csp cross-site scripting") == AREA_XSS

    def test_csrf(self):
        assert classify_pattern_area("csrf cross-site request forgery samesite csrf token") == AREA_CSRF

    def test_rate(self):
        assert classify_pattern_area("rate limiting rate limit throttle request limit") == AREA_RATE

    def test_data(self):
        assert classify_pattern_area("sensitive data data exposure logging redact error message stack trace") == AREA_DATA

    def test_blockchain(self):
        assert classify_pattern_area("blockchain wallet solana signature verification transaction verification") == AREA_BLOCKCHAIN

    def test_dependencies(self):
        assert classify_pattern_area("dependency npm audit lock file dependabot vulnerability package update") == AREA_DEPENDENCIES

    def test_default_secrets(self):
        assert classify_pattern_area("some unrelated topic") == AREA_SECRETS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_secrets_idiom(self):
        assert "environment variable" in select_idiom(AREA_SECRETS)

    def test_sql_idiom(self):
        assert "parameterized" in select_idiom(AREA_SQL)

    def test_xss_idiom(self):
        assert "sanitize" in select_idiom(AREA_XSS).lower()

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_SECRETS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "hardcoded_secret", "unvalidated_input", "concatenated_sql",
            "token_in_localstorage", "unsanitized_html", "missing_csrf",
            "missing_rate_limit", "sensitive_in_logs", "exposed_error_details",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "const apiKey = process.env.OPENAI_API_KEY;\nconst { data } = await db.query('SELECT * FROM users WHERE email = ?', [email]);\n"
        assert detect_anti_pattern(code) == []

    def test_hardcoded_secret(self):
        code = "const apiKey = 'sk-proj-xxxxx';\n"
        assert "hardcoded_secret" in detect_anti_pattern(code)

    def test_env_secret_not_flagged(self):
        code = "const apiKey = process.env.OPENAI_API_KEY;\n"
        assert "hardcoded_secret" not in detect_anti_pattern(code)

    def test_concatenated_sql(self):
        code = "const query = `SELECT * FROM users WHERE email = '${userEmail}'`;\n"
        assert "concatenated_sql" in detect_anti_pattern(code)

    def test_parameterized_sql_not_flagged(self):
        code = "await db.query('SELECT * FROM users WHERE email = ?', [email]);\n"
        assert "concatenated_sql" not in detect_anti_pattern(code)

    def test_token_in_localstorage(self):
        code = "localStorage.setItem('token', token);\n"
        assert "token_in_localstorage" in detect_anti_pattern(code)

    def test_unsanitized_html(self):
        code = "<div dangerouslySetInnerHTML={{ __html: userHtml }} />\n"
        assert "unsanitized_html" in detect_anti_pattern(code)

    def test_sanitized_html_not_flagged(self):
        code = "const clean = DOMPurify.sanitize(html);\n<div dangerouslySetInnerHTML={{ __html: clean }} />\n"
        assert "unsanitized_html" not in detect_anti_pattern(code)

    def test_missing_csrf(self):
        code = "app.post('/api/data', handler);\n"
        assert "missing_csrf" in detect_anti_pattern(code)

    def test_csrf_present_not_flagged(self):
        code = "app.post('/api/data', csrf.verify(token), handler);\n"
        assert "missing_csrf" not in detect_anti_pattern(code)

    def test_missing_rate_limit(self):
        code = "app.get('/api/data', handler);\n"
        assert "missing_rate_limit" in detect_anti_pattern(code)

    def test_rate_limit_present_not_flagged(self):
        code = "app.use('/api/', rateLimit({ max: 100 }));\n"
        assert "missing_rate_limit" not in detect_anti_pattern(code)

    def test_sensitive_in_logs(self):
        code = "console.log('User login:', { email, password });\n"
        assert "sensitive_in_logs" in detect_anti_pattern(code)

    def test_exposed_error_details(self):
        code = "catch (error) { return res.json({ error: error.message, stack: error.stack }); }\n"
        assert "exposed_error_details" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "const apiKey = 'sk-proj-xxxxx';\n"
            "const query = `SELECT * FROM users WHERE email = '${userEmail}'`;\n"
            "localStorage.setItem('token', token);\n"
            "app.post('/api/data', handler);\n"
        )
        review = review_security_code(code)
        assert review.area == AREA_SQL
        assert "hardcoded_secret" in review.anti_patterns
        assert "concatenated_sql" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "const apiKey = process.env.OPENAI_API_KEY;\nconst { data } = await db.query('SELECT * FROM users WHERE email = ?', [email]);\n"
        review = review_security_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_security_code("const x = 1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_security_code("xss sanitize html content security policy csp")
        assert review.area == AREA_XSS
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = SecurityReviewResult(
            area=AREA_AUTH,
            anti_patterns=("token_in_localstorage",),
            idiom="Store tokens in httpOnly cookies",
        )
        text = format_review(review)
        assert "Security Review" in text
        assert "auth_authz" in text
        assert "token_in_localstorage" in text
        assert "Store tokens" in text

    def test_format_review_no_anti_patterns(self):
        review = SecurityReviewResult(area=AREA_SECRETS, anti_patterns=(), idiom="env vars only")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_security_review_patterns_secrets_management_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_secrets_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_secrets_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_input_validation_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_input_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_input_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_sql_injection_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_sql_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_sql_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_auth_authz_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_auth_authz_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_auth_authz_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_xss_prevention_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_xss_prevention_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_xss_prevention_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_csrf_protection_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_csrf_protection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_csrf_protection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_rate_limiting_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_rate_limiting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_rate_limiting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_sensitive_data_exposure_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_sensitive_data_exposure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_sensitive_data_exposure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_blockchain_security_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_blockchain_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_blockchain_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_dependency_security_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_dependency_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_dependency_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_hardcoded_secret_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_hardcoded_secret_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_hardcoded_secret_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_unvalidated_input_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_unvalidated_input_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_unvalidated_input_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_concatenated_sql_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_concatenated_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_concatenated_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_token_in_localstorage_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_token_in_localstorage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_token_in_localstorage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_unsanitized_html_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_unsanitized_html_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_unsanitized_html_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_missing_csrf_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_missing_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_missing_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_missing_rate_limit_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_missing_rate_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_missing_rate_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_sensitive_in_logs_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_sensitive_in_logs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_sensitive_in_logs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_review_patterns_anti_exposed_error_details_decision():
    import capri_runtime.security_review_patterns as m
    r1 = m.security_review_patterns_anti_exposed_error_details_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_review_patterns_anti_exposed_error_details_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
