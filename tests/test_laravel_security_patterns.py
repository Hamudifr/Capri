"""Tests for the Laravel security patterns runtime module (S442)."""

from capri_runtime.laravel_security_patterns import (
    AREA_AUTHZ, AREA_AUTH, AREA_CONFIG, AREA_ELOQUENT, AREA_SECRETS,
    AREA_XSS_CSRF, ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area,
    detect_anti_pattern, format_review, review_laravel_security_code,
    select_idiom,
)

AREAS = {AREA_CONFIG, AREA_AUTH, AREA_AUTHZ, AREA_ELOQUENT, AREA_XSS_CSRF, AREA_SECRETS}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_config(self):
        assert classify_pattern_area("production config https trusted proxy") == AREA_CONFIG

    def test_classify_auth(self):
        assert classify_pattern_area("sanctum authentication session") == AREA_AUTH

    def test_classify_authz(self):
        assert classify_pattern_area("authorization gate policy") == AREA_AUTHZ

    def test_classify_eloquent(self):
        assert classify_pattern_area("eloquent sql injection") == AREA_ELOQUENT

    def test_classify_xss_csrf(self):
        assert classify_pattern_area("xss csrf blade") == AREA_XSS_CSRF

    def test_classify_secrets(self):
        assert classify_pattern_area("app_key env secrets") == AREA_SECRETS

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
        assert "debug_true" in detect_anti_pattern("'debug' => env('APP_DEBUG', true)\n")

    def test_committed_env_secrets(self):
        assert "committed_env_secrets" in detect_anti_pattern("APP_KEY=base64secretvalue123456\n")

    def test_string_interpolated_sql(self):
        assert "string_interpolated_sql" in detect_anti_pattern("DB::select(f\"SELECT * FROM u WHERE x={$x}\")\n")

    def test_mass_assignment(self):
        assert "mass_assignment" in detect_anti_pattern("User::create($request->all())\n")

    def test_disabled_csrf(self):
        assert "disabled_csrf" in detect_anti_pattern("protected function verifyCsrfToken($request)\n")

    def test_weak_password_hashing(self):
        assert "weak_password_hashing" in detect_anti_pattern("password = 'plaintext123'\n")

    def test_insecure_cors(self):
        assert "insecure_cors" in detect_anti_pattern("'allowedOrigins' => ['*']\n")

    def test_session_fixation(self):
        assert "session_fixation" in detect_anti_pattern("$request->authenticate();\n$user->login();\n")

    def test_session_regen_clean(self):
        code = "$request->authenticate();\n$request->session()->regenerate();\n"
        assert "session_fixation" not in detect_anti_pattern(code)

    def test_clean_code_no_anti(self):
        assert detect_anti_pattern("'debug' => env('APP_DEBUG', false)\n") == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_laravel_security_code("'debug' => env('APP_DEBUG', false)\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_laravel_security_code("'debug' => env('APP_DEBUG', false)\n")
        try:
            rv.area = AREA_CONFIG
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_laravel_security_code("APP_KEY=base64secretvalue123456\n")
        assert "committed_env_secrets" in rv.anti_patterns

    def test_format_review(self):
        rv = review_laravel_security_code("'debug' => env('APP_DEBUG', false)\n")
        text = format_review(rv)
        assert "Laravel Security Review" in text
        assert rv.area in text


def test_laravel_security_patterns_production_config_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_production_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_production_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_authentication_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_authorization_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_authorization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_authorization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_eloquent_sql_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_eloquent_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_eloquent_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_xss_csrf_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_xss_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_xss_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_secrets_sessions_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_secrets_sessions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_secrets_sessions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_debug_true_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_debug_true_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_debug_true_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_committed_env_secrets_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_committed_env_secrets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_committed_env_secrets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_string_interpolated_sql_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_string_interpolated_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_string_interpolated_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_mass_assignment_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_mass_assignment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_mass_assignment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_disabled_csrf_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_disabled_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_disabled_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_weak_password_hashing_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_weak_password_hashing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_weak_password_hashing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_insecure_cors_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_insecure_cors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_insecure_cors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_security_patterns_anti_session_fixation_decision():
    import capri_runtime.laravel_security_patterns as m
    r1 = m.laravel_security_patterns_anti_session_fixation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_security_patterns_anti_session_fixation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
