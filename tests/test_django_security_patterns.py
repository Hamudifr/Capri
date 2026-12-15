"""Tests for the Django security patterns runtime module (S441)."""

from capri_runtime.django_security_patterns import (
    AREA_AUTHZ, AREA_AUTH, AREA_CONFIG, AREA_SECRETS, AREA_SQL, AREA_XSS_CSRF,
    ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area, detect_anti_pattern,
    format_review, review_django_security_code, select_idiom,
)

AREAS = {AREA_CONFIG, AREA_AUTH, AREA_AUTHZ, AREA_SQL, AREA_XSS_CSRF, AREA_SECRETS}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_config(self):
        assert classify_pattern_area("production config security headers") == AREA_CONFIG

    def test_classify_auth(self):
        assert classify_pattern_area("authentication password hashing") == AREA_AUTH

    def test_classify_authz(self):
        assert classify_pattern_area("authorization permissions rbac") == AREA_AUTHZ

    def test_classify_sql(self):
        assert classify_pattern_area("sql injection raw query") == AREA_SQL

    def test_classify_xss_csrf(self):
        assert classify_pattern_area("xss csrf template escaping") == AREA_XSS_CSRF

    def test_classify_secrets(self):
        assert classify_pattern_area("secret key cookie session") == AREA_SECRETS

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_CONFIG


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_CONFIG)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_debug_true(self):
        assert "debug_true" in detect_anti_pattern("DEBUG = True\n")

    def test_hardcoded_secret_key(self):
        assert "hardcoded_secret_key" in detect_anti_pattern("SECRET_KEY = 'abcdefghijklmnop123456'\n")

    def test_secret_env_clean(self):
        assert "hardcoded_secret_key" not in detect_anti_pattern("SECRET_KEY = os.environ['DJANGO_SECRET_KEY']\n")

    def test_string_interpolated_sql(self):
        assert "string_interpolated_sql" in detect_anti_pattern("User.objects.raw(f'SELECT * FROM u WHERE x={x}')\n")

    def test_raw_html_mark_safe(self):
        assert "raw_html_mark_safe" in detect_anti_pattern("return mark_safe(request.GET.get('q'))\n")

    def test_disabled_csrf(self):
        assert "disabled_csrf" in detect_anti_pattern("@csrf_exempt\ndef view(request):\n    pass\n")

    def test_weak_password_hashing(self):
        assert "weak_password_hashing" in detect_anti_pattern("password = 'plaintext123'\n")

    def test_insecure_cookie_flags(self):
        assert "insecure_cookie_flags" in detect_anti_pattern("SESSION_COOKIE_SECURE = False\n")

    def test_mass_assignment(self):
        assert "mass_assignment" in detect_anti_pattern("User.objects.create(**request.POST)\n")

    def test_clean_code_no_anti(self):
        assert detect_anti_pattern("DEBUG = False\nSECURE_SSL_REDIRECT = True\n") == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_django_security_code("DEBUG = False\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_django_security_code("DEBUG = False\n")
        try:
            rv.area = AREA_CONFIG
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_django_security_code("DEBUG = True\n")
        assert "debug_true" in rv.anti_patterns

    def test_format_review(self):
        rv = review_django_security_code("DEBUG = False\n")
        text = format_review(rv)
        assert "Django Security Review" in text
        assert rv.area in text


def test_django_security_patterns_production_config_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_production_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_production_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_authentication_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_authorization_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_authorization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_authorization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_sql_injection_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_sql_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_sql_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_xss_csrf_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_xss_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_xss_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_secrets_sessions_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_secrets_sessions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_secrets_sessions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_debug_true_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_debug_true_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_debug_true_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_hardcoded_secret_key_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_hardcoded_secret_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_hardcoded_secret_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_string_interpolated_sql_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_string_interpolated_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_string_interpolated_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_raw_html_mark_safe_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_raw_html_mark_safe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_raw_html_mark_safe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_disabled_csrf_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_disabled_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_disabled_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_weak_password_hashing_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_weak_password_hashing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_weak_password_hashing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_insecure_cookie_flags_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_insecure_cookie_flags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_insecure_cookie_flags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_security_patterns_anti_mass_assignment_decision():
    import capri_runtime.django_security_patterns as m
    r1 = m.django_security_patterns_anti_mass_assignment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_security_patterns_anti_mass_assignment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
