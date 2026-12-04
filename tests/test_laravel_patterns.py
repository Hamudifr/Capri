import dataclasses

import pytest

from capri_runtime.laravel_patterns import (
    AREA_STRUCTURE, AREA_ROUTING, AREA_MODELS, AREA_SERVICES,
    AREA_VALIDATION, AREA_RESOURCES, AREA_QUEUES, AREA_CACHING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    LaravelReview, review_laravel_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_STRUCTURE, AREA_ROUTING, AREA_MODELS, AREA_SERVICES,
            AREA_VALIDATION, AREA_RESOURCES, AREA_QUEUES, AREA_CACHING,
        }

    def test_structure(self):
        assert classify_pattern_area("project structure layout directory app/ layer boundaries folder structure") == AREA_STRUCTURE

    def test_routing(self):
        assert classify_pattern_area("routing route route-model controller middleware resource controller scoped bindings apiresource") == AREA_ROUTING

    def test_models(self):
        assert classify_pattern_area("eloquent model casts scope relationship eager loading with() soft deletes global scope") == AREA_MODELS

    def test_services(self):
        assert classify_pattern_area("service layer service action transaction db::transaction orchestration use case") == AREA_SERVICES

    def test_validation(self):
        assert classify_pattern_area("form request validation rules dto validated formrequest") == AREA_VALIDATION

    def test_resources(self):
        assert classify_pattern_area("api resource response pagination resource response shape meta") == AREA_RESOURCES

    def test_queues(self):
        assert classify_pattern_area("queue event job background job idempotent retry backoff") == AREA_QUEUES

    def test_caching(self):
        assert classify_pattern_area("caching cache invalidation cache tags remember") == AREA_CACHING

    def test_default_structure(self):
        assert classify_pattern_area("some unrelated topic") == AREA_STRUCTURE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_structure_idiom(self):
        assert "conventional" in select_idiom(AREA_STRUCTURE)

    def test_routing_idiom(self):
        assert "route-model" in select_idiom(AREA_ROUTING)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_STRUCTURE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "logic_in_controller", "missing_eager_loading", "missing_transactional",
            "missing_validation", "missing_cache_invalidation", "hardcoded_secret",
            "missing_authorization",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "final class CreateOrderAction\n"
            "{\n"
            "    public function __construct(private OrderRepository $orders) {}\n"
            "    public function handle(CreateOrderData $data): Order\n"
            "    {\n"
            "        return DB::transaction(function () use ($data) {\n"
            "            return $this->orders->create($data);\n"
            "        });\n"
            "    }\n"
            "}\n"
            "final class OrdersController extends Controller\n"
            "{\n"
            "    public function __construct(private CreateOrderAction $createOrder) {}\n"
            "    public function store(StoreOrderRequest $request): JsonResponse\n"
            "    {\n"
            "        $order = $this->createOrder->handle($request->toDto());\n"
            "        $this->authorize('create', Order::class);\n"
            "        return response()->json(['success' => true, 'data' => OrderResource::make($order)], 201);\n"
            "    }\n"
            "    public function show($id): JsonResponse\n"
            "    {\n"
            "        $this->authorize('view', Order::class);\n"
            "        $order = $this->createOrder->find($id);\n"
            "        return response()->json(['data' => OrderResource::make($order)]);\n"
            "    }\n"
            "}\n"
            "final class StoreOrderRequest extends FormRequest\n"
            "{\n"
            "    public function authorize(): bool { return true; }\n"
            "    public function rules(): array { return ['name' => ['required', 'string']]; }\n"
            "}\n"
        )
        assert detect_anti_pattern(code) == []

    def test_logic_in_controller(self):
        code = (
            "final class OrdersController extends Controller\n"
            "{\n"
            "    public function store(StoreOrderRequest $request): JsonResponse\n"
            "    {\n"
            "        $order = Order::create($request->all());\n"
            "        $order->save();\n"
            "        return response()->json(['success' => true], 201);\n"
            "    }\n"
            "}\n"
        )
        assert "logic_in_controller" in detect_anti_pattern(code)

    def test_thin_controller_not_flagged(self):
        code = (
            "final class OrdersController extends Controller\n"
            "{\n"
            "    public function store(StoreOrderRequest $request): JsonResponse\n"
            "    {\n"
            "        $order = $this->createOrder->handle($request->toDto());\n"
            "        return response()->json(['success' => true], 201);\n"
            "    }\n"
            "}\n"
        )
        assert "logic_in_controller" not in detect_anti_pattern(code)

    def test_missing_eager_loading(self):
        code = "public function listOrders()\n{\n    $orders = Order::query()->get();\n    return $orders;\n}\n"
        assert "missing_eager_loading" in detect_anti_pattern(code)

    def test_with_eager_loading_not_flagged(self):
        code = "public function listOrders()\n{\n    $orders = Order::query()->with(['items.product'])->latest()->paginate(25);\n    return $orders;\n}\n"
        assert "missing_eager_loading" not in detect_anti_pattern(code)

    def test_missing_transactional(self):
        code = (
            "public function updateOrder()\n"
            "{\n"
            "    $order->update(['status' => 'paid']);\n"
            "    $order->items()->update(['paid_at' => now()]);\n"
            "}\n"
        )
        assert "missing_transactional" in detect_anti_pattern(code)

    def test_with_transaction_not_flagged(self):
        code = (
            "public function updateOrder()\n"
            "{\n"
            "    DB::transaction(function (): void {\n"
            "        $order->update(['status' => 'paid']);\n"
            "        $order->items()->update(['paid_at' => now()]);\n"
            "    });\n"
            "}\n"
        )
        assert "missing_transactional" not in detect_anti_pattern(code)

    def test_missing_validation(self):
        code = "public function store(Request $request): JsonResponse\n{\n    return response()->json(['ok' => true]);\n}\n"
        assert "missing_validation" in detect_anti_pattern(code)

    def test_with_form_request_not_flagged(self):
        code = "public function store(StoreOrderRequest $request): JsonResponse\n{\n    return response()->json(['ok' => true]);\n}\n"
        assert "missing_validation" not in detect_anti_pattern(code)

    def test_missing_cache_invalidation(self):
        code = (
            "public function cacheOrders()\n"
            "{\n"
            "    $cache = Cache::remember('orders', 60, fn () => Order::all());\n"
            "    $order->update(['status' => 'paid']);\n"
            "    return $cache;\n"
            "}\n"
        )
        assert "missing_cache_invalidation" in detect_anti_pattern(code)

    def test_with_cache_flush_not_flagged(self):
        code = (
            "public function cacheOrders()\n"
            "{\n"
            "    $cache = Cache::remember('orders', 60, fn () => Order::all());\n"
            "    $order->update(['status' => 'paid']);\n"
            "    Cache::forget('orders');\n"
            "    return $cache;\n"
            "}\n"
        )
        assert "missing_cache_invalidation" not in detect_anti_pattern(code)

    def test_hardcoded_secret(self):
        code = "const api_secret = 'supersecretvalue123';\n"
        assert "hardcoded_secret" in detect_anti_pattern(code)

    def test_env_secret_not_flagged(self):
        code = "const api_secret = config('services.api.secret');\n"
        assert "hardcoded_secret" not in detect_anti_pattern(code)

    def test_missing_authorization(self):
        code = (
            "final class OrdersController extends Controller\n"
            "{\n"
            "    public function show($id): JsonResponse\n"
            "    {\n"
            "        $order = Order::find($id);\n"
            "        return response()->json(['data' => $order]);\n"
            "    }\n"
            "}\n"
        )
        assert "missing_authorization" in detect_anti_pattern(code)

    def test_with_authorize_not_flagged(self):
        code = (
            "final class OrdersController extends Controller\n"
            "{\n"
            "    public function show($id): JsonResponse\n"
            "    {\n"
            "        $this->authorize('view', Order::class);\n"
            "        $order = Order::find($id);\n"
            "        return response()->json(['data' => $order]);\n"
            "    }\n"
            "}\n"
        )
        assert "missing_authorization" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "final class OrdersController extends Controller\n"
            "{\n"
            "    public function store(Request $request): JsonResponse\n"
            "    {\n"
            "        $order = Order::create($request->all());\n"
            "        return response()->json(['success' => true], 201);\n"
            "    }\n"
            "}\n"
        )
        review = review_laravel_code(code)
        assert review.area == AREA_ROUTING
        assert "logic_in_controller" in review.anti_patterns
        assert "missing_validation" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "final class OrdersController extends Controller\n"
            "{\n"
            "    public function store(StoreOrderRequest $request): JsonResponse\n"
            "    {\n"
            "        $this->authorize('create', Order::class);\n"
            "        $order = $this->createOrder->handle($request->toDto());\n"
            "        return response()->json(['success' => true], 201);\n"
            "    }\n"
            "}\n"
        )
        review = review_laravel_code(code)
        assert review.area == AREA_ROUTING
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_laravel_code("final class OrdersController extends Controller {}\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_laravel_code("eloquent model casts scope relationship eager loading with() soft deletes")
        assert review.area == AREA_MODELS
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = LaravelReview(
            area=AREA_SERVICES,
            anti_patterns=("missing_transactional",),
            idiom="Use DB::transaction for multi-step writes",
        )
        text = format_review(review)
        assert "Laravel Pattern Review" in text
        assert "service_actions" in text
        assert "missing_transactional" in text
        assert "DB::transaction" in text

    def test_format_review_no_anti_patterns(self):
        review = LaravelReview(area=AREA_CACHING, anti_patterns=(), idiom="cache read-heavy endpoints")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_laravel_patterns_project_structure_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_project_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_project_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_routing_controllers_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_routing_controllers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_routing_controllers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_eloquent_models_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_eloquent_models_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_eloquent_models_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_service_actions_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_service_actions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_service_actions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_validation_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_api_resources_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_api_resources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_api_resources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_queues_events_jobs_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_queues_events_jobs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_queues_events_jobs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_caching_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_anti_logic_in_controller_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_anti_logic_in_controller_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_anti_logic_in_controller_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_anti_missing_eager_loading_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_anti_missing_eager_loading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_anti_missing_eager_loading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_anti_missing_transactional_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_anti_missing_transactional_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_anti_missing_transactional_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_anti_missing_validation_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_anti_missing_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_anti_missing_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_anti_missing_cache_invalidation_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_anti_missing_cache_invalidation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_anti_missing_cache_invalidation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_anti_hardcoded_secret_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_anti_hardcoded_secret_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_anti_hardcoded_secret_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_laravel_patterns_anti_missing_authorization_decision():
    import capri_runtime.laravel_patterns as m
    r1 = m.laravel_patterns_anti_missing_authorization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.laravel_patterns_anti_missing_authorization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
