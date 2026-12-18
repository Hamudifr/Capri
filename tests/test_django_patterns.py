import dataclasses

import pytest

from capri_runtime.django_patterns import (
    AREA_STRUCTURE, AREA_SETTINGS, AREA_MODELS, AREA_DRF,
    AREA_SERVICES, AREA_CACHING, AREA_SIGNALS, AREA_PERF,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    DjangoReview, review_django_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_STRUCTURE, AREA_SETTINGS, AREA_MODELS, AREA_DRF,
            AREA_SERVICES, AREA_CACHING, AREA_SIGNALS, AREA_PERF,
        }

    def test_structure(self):
        assert classify_pattern_area("project structure project layout apps manage.py directory layout") == AREA_STRUCTURE

    def test_settings(self):
        assert classify_pattern_area("settings middleware logging base settings split settings environment") == AREA_SETTINGS

    def test_models(self):
        assert classify_pattern_area("model queryset manager meta constraint field orm") == AREA_MODELS

    def test_drf(self):
        assert classify_pattern_area("serializer viewset view permission filter rest framework drf api view") == AREA_DRF

    def test_services(self):
        assert classify_pattern_area("service layer service business logic transaction atomic") == AREA_SERVICES

    def test_caching(self):
        assert classify_pattern_area("caching cache cache_page template fragment cache_key") == AREA_CACHING

    def test_signals(self):
        assert classify_pattern_area("signal receiver post_save app ready dispatcher") == AREA_SIGNALS

    def test_perf(self):
        assert classify_pattern_area("performance n+1 select_related prefetch_related indexing bulk optimization") == AREA_PERF

    def test_default_structure(self):
        assert classify_pattern_area("some unrelated topic") == AREA_STRUCTURE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_settings_idiom(self):
        assert "split settings" in select_idiom(AREA_SETTINGS).lower()

    def test_perf_idiom(self):
        assert "select_related" in select_idiom(AREA_PERF)

    def test_models_idiom(self):
        assert "queryset" in select_idiom(AREA_MODELS).lower()

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_STRUCTURE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "n_plus_one", "missing_select_related", "logic_in_view",
            "missing_indexes", "uncached_expensive", "broad_exception",
            "secret_in_settings",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "class Product(models.Model):\n"
            "    name = models.CharField(max_length=200, db_index=True)\n"
            "    category = models.ForeignKey('Category', on_delete=models.CASCADE, db_index=True)\n"
            "    class Meta:\n"
            "        indexes = [models.Index(fields=['name'])]\n"
            "\n"
            "products = Product.objects.select_related('category').all()\n"
        )
        assert detect_anti_pattern(code) == []

    def test_n_plus_one(self):
        code = (
            "products = Product.objects.all()\n"
            "for product in products:\n"
            "    print(product.category.name)\n"
        )
        assert "n_plus_one" in detect_anti_pattern(code)

    def test_no_loop_not_flagged(self):
        code = "products = Product.objects.select_related('category').all()\n"
        assert "n_plus_one" not in detect_anti_pattern(code)

    def test_missing_select_related(self):
        code = (
            "products = Product.objects.filter(is_active=True)\n"
            "for p in products:\n"
            "    print(p.category.name)\n"
        )
        assert "missing_select_related" in detect_anti_pattern(code)

    def test_with_select_related_not_flagged(self):
        code = "products = Product.objects.select_related('category').filter(is_active=True)\n"
        assert "missing_select_related" not in detect_anti_pattern(code)

    def test_logic_in_view(self):
        code = (
            "def add_to_cart(request):\n"
            "    cart, _ = Cart.objects.get_or_create(user=request.user)\n"
            "    CartItem.objects.create(cart=cart, product=product)\n"
            "    send_mail('Added', 'body', 'from@x.com', ['to@x.com'])\n"
        )
        assert "logic_in_view" in detect_anti_pattern(code)

    def test_thin_view_not_flagged(self):
        code = "def index(request):\n    return render(request, 'index.html')\n"
        assert "logic_in_view" not in detect_anti_pattern(code)

    def test_missing_indexes(self):
        code = (
            "class Product(models.Model):\n"
            "    name = models.CharField(max_length=200)\n"
            "    category = models.ForeignKey('Category', on_delete=models.CASCADE)\n"
        )
        assert "missing_indexes" in detect_anti_pattern(code)

    def test_with_indexes_not_flagged(self):
        code = (
            "class Product(models.Model):\n"
            "    name = models.CharField(max_length=200, db_index=True)\n"
            "    category = models.ForeignKey('Category', on_delete=models.CASCADE)\n"
        )
        assert "missing_indexes" not in detect_anti_pattern(code)

    def test_uncached_expensive(self):
        code = "categories = Category.objects.annotate(product_count=Count('products')).filter(product_count__gt=10)\n"
        assert "uncached_expensive" in detect_anti_pattern(code)

    def test_cached_not_flagged(self):
        code = (
            "products = cache.get(cache_key)\n"
            "if products is None:\n"
            "    products = list(Product.objects.annotate(product_count=Count('products')))\n"
            "    cache.set(cache_key, products, timeout=900)\n"
        )
        assert "uncached_expensive" not in detect_anti_pattern(code)

    def test_broad_exception(self):
        code = "except Exception:\n    pass\n"
        assert "broad_exception" in detect_anti_pattern(code)

    def test_specific_exception_not_flagged(self):
        code = "except Product.DoesNotExist:\n    return None\n"
        assert "broad_exception" not in detect_anti_pattern(code)

    def test_secret_in_settings(self):
        code = "SECRET_KEY = 'hardcoded-secret-key-value'\n"
        assert "secret_in_settings" in detect_anti_pattern(code)

    def test_env_secret_not_flagged(self):
        code = "SECRET_KEY = env('DJANGO_SECRET_KEY')\n"
        assert "secret_in_settings" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "class Product(models.Model):\n"
            "    name = models.CharField(max_length=200)\n"
            "    category = models.ForeignKey('Category', on_delete=models.CASCADE)\n"
            "\n"
            "def list_products():\n"
            "    products = Product.objects.all()\n"
            "    for product in products:\n"
            "        print(product.category.name)\n"
        )
        review = review_django_code(code)
        assert review.area == AREA_MODELS
        assert "n_plus_one" in review.anti_patterns
        assert "missing_indexes" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "class Product(models.Model):\n"
            "    name = models.CharField(max_length=200, db_index=True)\n"
            "    category = models.ForeignKey('Category', on_delete=models.CASCADE, db_index=True)\n"
            "    class Meta:\n"
            "        indexes = [models.Index(fields=['name'])]\n"
            "\n"
            "products = Product.objects.select_related('category').all()\n"
        )
        review = review_django_code(code)
        assert review.area == AREA_MODELS
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_django_code("class Thing(models.Model):\n    pass\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_django_code("serializer viewset permission filter rest framework")
        assert review.area == AREA_DRF
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = DjangoReview(
            area=AREA_CACHING,
            anti_patterns=("uncached_expensive",),
            idiom="Cache expensive operations at the view or QuerySet level",
        )
        text = format_review(review)
        assert "Django Pattern Review" in text
        assert "caching" in text
        assert "uncached_expensive" in text
        assert "Cache expensive operations" in text

    def test_format_review_no_anti_patterns(self):
        review = DjangoReview(area=AREA_SIGNALS, anti_patterns=(), idiom="wire receivers in ready")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_django_patterns_project_structure_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_project_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_project_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_settings_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_settings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_settings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_models_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_models_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_models_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_drf_api_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_drf_api_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_drf_api_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_service_layer_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_caching_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_signals_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_signals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_signals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_performance_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_anti_n_plus_one_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_anti_n_plus_one_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_anti_n_plus_one_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_anti_missing_select_related_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_anti_missing_select_related_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_anti_missing_select_related_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_anti_logic_in_view_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_anti_logic_in_view_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_anti_logic_in_view_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_anti_missing_indexes_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_anti_missing_indexes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_anti_missing_indexes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_anti_uncached_expensive_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_anti_uncached_expensive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_anti_uncached_expensive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_anti_broad_exception_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_anti_broad_exception_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_anti_broad_exception_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_anti_secret_in_settings_decision():
    import capri_runtime.django_patterns as m
    r1 = m.django_patterns_anti_secret_in_settings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_anti_secret_in_settings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
