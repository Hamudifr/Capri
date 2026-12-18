import dataclasses

import pytest

from capri_runtime.dotnet_patterns import (
    AREA_MODELS, AREA_DI, AREA_ASYNC, AREA_CONFIG,
    AREA_RESULT, AREA_REPOSITORY, AREA_MIDDLEWARE, AREA_API,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    DotnetReview, review_dotnet_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_MODELS, AREA_DI, AREA_ASYNC, AREA_CONFIG,
            AREA_RESULT, AREA_REPOSITORY, AREA_MIDDLEWARE, AREA_API,
        }

    def test_models(self):
        assert classify_pattern_area("immutability record init-only init only value object data model mutable model immutable") == AREA_MODELS

    def test_di(self):
        assert classify_pattern_area("dependency injection di container interface constructor injection register abstraction scoped addscoped") == AREA_DI

    def test_async(self):
        assert classify_pattern_area("async await cancellationtoken task.whenall parallel async await") == AREA_ASYNC

    def test_config(self):
        assert classify_pattern_area("options pattern configuration config strongly-typed options getsection") == AREA_CONFIG

    def test_result(self):
        assert classify_pattern_area("result pattern result success failure explicit result placeorder") == AREA_RESULT

    def test_repository(self):
        assert classify_pattern_area("repository ef core asnotracking include dbcontext savechanges") == AREA_REPOSITORY

    def test_middleware(self):
        assert classify_pattern_area("middleware request pipeline invokeasync requestdelegate pipeline") == AREA_MIDDLEWARE

    def test_api(self):
        assert classify_pattern_area("minimal api minimalapi route group mapgroup mapget mappost guard clause typedresults") == AREA_API

    def test_default_models(self):
        assert classify_pattern_area("some unrelated topic") == AREA_MODELS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_models_idiom(self):
        assert "immutable" in select_idiom(AREA_MODELS)

    def test_di_idiom(self):
        assert "constructor injection" in select_idiom(AREA_DI)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_MODELS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "async_void", "blocking_on_async", "swallow_exception",
            "new_in_constructor", "public_fields", "dynamic_in_logic",
            "mutable_static_state", "string_format_in_loop",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "public sealed record Money(decimal Amount, string Currency);\n"
            "public sealed class UserService\n"
            "{\n"
            "    private readonly IUserRepository _repository;\n"
            "    private readonly ILogger<UserService> _logger;\n"
            "    public UserService(IUserRepository repository, ILogger<UserService> logger)\n"
            "    {\n"
            "        _repository = repository ?? throw new ArgumentNullException(nameof(repository));\n"
            "        _logger = logger ?? throw new ArgumentNullException(nameof(logger));\n"
            "    }\n"
            "    public async Task<User?> FindByIdAsync(Guid id, CancellationToken cancellationToken)\n"
            "    {\n"
            "        return await _repository.FindByIdAsync(id, cancellationToken);\n"
            "    }\n"
            "}\n"
            "public sealed class SmtpOptions\n"
            "{\n"
            "    public const string SectionName = \"Smtp\";\n"
            "    public required string Host { get; init; }\n"
            "    public required int Port { get; init; }\n"
            "}\n"
            "public async Task<Result<Order>> PlaceOrderAsync(CreateOrderRequest request)\n"
            "{\n"
            "    if (request.Items.Count == 0)\n"
            "        return Result<Order>.Failure(\"Order must contain at least one item\");\n"
            "    var order = Order.Create(request);\n"
            "    await _repository.AddAsync(order, CancellationToken.None);\n"
            "    return Result<Order>.Success(order);\n"
            "}\n"
        )
        assert detect_anti_pattern(code) == []

    def test_async_void(self):
        code = "public async void HandleEvent() {}\n"
        assert "async_void" in detect_anti_pattern(code)

    def test_async_task_not_flagged(self):
        code = "public async Task HandleEvent() { await Do(); }\n"
        assert "async_void" not in detect_anti_pattern(code)

    def test_blocking_on_async(self):
        code = "public Order Get() { return repo.FindAsync().Result; }\n"
        assert "blocking_on_async" in detect_anti_pattern(code)

    def test_await_not_flagged(self):
        code = "public async Task<Order> Get() { return await repo.FindAsync(); }\n"
        assert "blocking_on_async" not in detect_anti_pattern(code)

    def test_swallow_exception(self):
        code = "try { Do(); } catch (Exception) { }\n"
        assert "swallow_exception" in detect_anti_pattern(code)

    def test_swallow_exception_with_var(self):
        code = "try { Do(); } catch (Exception ex) { }\n"
        assert "swallow_exception" in detect_anti_pattern(code)

    def test_handled_exception_not_flagged(self):
        code = "try { Do(); } catch (Exception ex) { _logger.LogError(ex); }\n"
        assert "swallow_exception" not in detect_anti_pattern(code)

    def test_new_in_constructor(self):
        code = "public UserService() { this._repo = new SqlRepo(); }\n"
        assert "new_in_constructor" in detect_anti_pattern(code)

    def test_di_constructor_not_flagged(self):
        code = "public UserService(IUserRepository repo) { this._repo = repo; }\n"
        assert "new_in_constructor" not in detect_anti_pattern(code)

    def test_public_fields(self):
        code = "public class Order { public string CustomerId; public List<Item> Items; }\n"
        assert "public_fields" in detect_anti_pattern(code)

    def test_properties_not_flagged(self):
        code = "public class Order { public string CustomerId { get; set; } }\n"
        assert "public_fields" not in detect_anti_pattern(code)

    def test_dynamic_in_logic(self):
        code = "dynamic payload = GetData();\n"
        assert "dynamic_in_logic" in detect_anti_pattern(code)

    def test_mutable_static_state(self):
        code = "private static List<Order> _cache = new List<Order>();\n"
        assert "mutable_static_state" in detect_anti_pattern(code)

    def test_readonly_static_not_flagged(self):
        code = "private static readonly IReadOnlyList<Order> _cache = new List<Order>();\n"
        assert "mutable_static_state" not in detect_anti_pattern(code)

    def test_string_format_in_loop(self):
        code = "for (int i = 0; i < n; i++) { sb.Append(string.Format(\"{0}\", x)); }\n"
        assert "string_format_in_loop" in detect_anti_pattern(code)

    def test_string_format_outside_loop_not_flagged(self):
        code = "string s = string.Format(\"{0}\", x);\n"
        assert "string_format_in_loop" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "public async void Handle() {\n"
            "    var x = repo.FindAsync().Result;\n"
            "    try { Do(); } catch (Exception) { }\n"
            "}\n"
        )
        review = review_dotnet_code(code)
        assert "async_void" in review.anti_patterns
        assert "blocking_on_async" in review.anti_patterns
        assert "swallow_exception" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "public sealed class UserService\n"
            "{\n"
            "    private readonly IUserRepository _repository;\n"
            "    public UserService(IUserRepository repository) { _repository = repository; }\n"
            "    public async Task<User?> FindByIdAsync(Guid id, CancellationToken ct)\n"
            "    {\n"
            "        return await _repository.FindByIdAsync(id, ct);\n"
            "    }\n"
            "}\n"
        )
        review = review_dotnet_code(code)
        assert review.area == AREA_ASYNC
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_dotnet_code("public class Foo {}\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_dotnet_code("async await cancellationtoken task.whenall parallel")
        assert review.area == AREA_ASYNC
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = DotnetReview(
            area=AREA_ASYNC,
            anti_patterns=("async_void",),
            idiom="Use async/await all the way with CancellationToken",
        )
        text = format_review(review)
        assert ".NET Pattern Review" in text
        assert "async_await" in text
        assert "async_void" in text
        assert "CancellationToken" in text

    def test_format_review_no_anti_patterns(self):
        review = DotnetReview(area=AREA_CONFIG, anti_patterns=(), idiom="bind configuration to options")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_dotnet_data_models_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_data_models_decision(True)["immutable"] is True
    assert m.dotnet_data_models_decision(False)["immutable"] is False


def test_dotnet_dependency_injection_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_dependency_injection_decision(True)["interface_injected"] is True
    assert m.dotnet_dependency_injection_decision(False)["interface_injected"] is False


def test_dotnet_async_await_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_async_await_decision(True)["token_aware"] is True
    assert m.dotnet_async_await_decision(False)["token_aware"] is False


def test_dotnet_configuration_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_configuration_decision(True)["typed_options"] is True
    assert m.dotnet_configuration_decision(False)["typed_options"] is False


def test_dotnet_result_pattern_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_result_pattern_decision(True)["explicit_result"] is True
    assert m.dotnet_result_pattern_decision(False)["explicit_result"] is False


def test_dotnet_repository_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_repository_decision(True)["no_tracking"] is True
    assert m.dotnet_repository_decision(False)["no_tracking"] is False


def test_dotnet_middleware_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_middleware_decision(True)["invoke_async"] is True
    assert m.dotnet_middleware_decision(False)["invoke_async"] is False


def test_dotnet_api_endpoints_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_api_endpoints_decision(True)["minimal_typed"] is True
    assert m.dotnet_api_endpoints_decision(False)["minimal_typed"] is False


def test_dotnet_anti_async_void_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_anti_async_void_decision(True)["clean"] is True
    assert m.dotnet_anti_async_void_decision(False)["clean"] is False


def test_dotnet_anti_blocking_on_async_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_anti_blocking_on_async_decision(True)["clean"] is True
    assert m.dotnet_anti_blocking_on_async_decision(False)["clean"] is False


def test_dotnet_anti_new_in_constructor_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_anti_new_in_constructor_decision(True)["clean"] is True
    assert m.dotnet_anti_new_in_constructor_decision(False)["clean"] is False


def test_dotnet_anti_public_fields_decision():
    import capri_runtime.dotnet_patterns as m
    assert m.dotnet_anti_public_fields_decision(True)["clean"] is True
    assert m.dotnet_anti_public_fields_decision(False)["clean"] is False
