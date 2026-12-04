import dataclasses

import pytest

from capri_runtime.android_clean_architecture_patterns import (
    AREA_MODULE_STRUCTURE, AREA_DEPENDENCY_RULES, AREA_USE_CASES,
    AREA_REPOSITORIES, AREA_MAPPERS, AREA_DEPENDENCY_INJECTION, AREA_ERROR_HANDLING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    AndroidCleanArchitectureReview, review_android_clean_architecture, format_review,
)

FAT_REPO = (
    'class ItemRepositoryImpl(\n'
    '  private val localDataSource: ItemLocalDataSource,\n'
    '  private val remoteDataSource: ItemRemoteDataSource\n'
    ') : ItemRepository {\n'
    + '  fun x() {}\n' * 90
    + '}\n'
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 7
        assert set(PATTERN_AREAS) == {
            AREA_MODULE_STRUCTURE, AREA_DEPENDENCY_RULES, AREA_USE_CASES,
            AREA_REPOSITORIES, AREA_MAPPERS, AREA_DEPENDENCY_INJECTION,
            AREA_ERROR_HANDLING,
        }

    def test_module_structure(self):
        assert classify_pattern_area("module structure module layout app/core/domain module boundaries feature module") == AREA_MODULE_STRUCTURE

    def test_dependency_rules(self):
        assert classify_pattern_area("dependency rule dependency rules dependency direction dependency inversion domain must not depend") == AREA_DEPENDENCY_RULES

    def test_use_cases(self):
        assert classify_pattern_area("usecase use case operator fun invoke business operation") == AREA_USE_CASES

    def test_repositories(self):
        assert classify_pattern_area("repository repositories datasource data source repository interface") == AREA_REPOSITORIES

    def test_mappers(self):
        assert classify_pattern_area("mapper mappers todomain toentity extension function") == AREA_MAPPERS

    def test_dependency_injection(self):
        assert classify_pattern_area("dependency injection koin hilt di module di wiring") == AREA_DEPENDENCY_INJECTION

    def test_error_handling(self):
        assert classify_pattern_area("error handling result type try pattern sealed type apperror") == AREA_ERROR_HANDLING

    def test_default_module_structure(self):
        assert classify_pattern_area("some unrelated topic") == AREA_MODULE_STRUCTURE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_module_structure_idiom(self):
        assert "module" in select_idiom(AREA_MODULE_STRUCTURE)

    def test_dependency_injection_idiom(self):
        assert "Koin" in select_idiom(AREA_DEPENDENCY_INJECTION)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_MODULE_STRUCTURE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "android_framework_in_domain", "entities_exposed_to_ui",
            "business_logic_in_viewmodel", "globalscope_or_unstructured",
            "fat_repository", "circular_module_dependency",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'class GetItemsUseCase(private val repository: ItemRepository) {\n'
            '  suspend operator fun invoke(category: String): Result<List<Item>> {\n'
            '    return repository.getItemsByCategory(category)\n'
            '  }\n'
            '}\n'
        )
        assert detect_anti_pattern(code) == []

    def test_android_framework_in_domain(self):
        code = '// in domain\nimport android.content.Context\n'
        assert "android_framework_in_domain" in detect_anti_pattern(code)

    def test_android_framework_in_data_not_flagged(self):
        code = '// in data\nimport android.content.Context\n'
        assert "android_framework_in_domain" not in detect_anti_pattern(code)

    def test_entities_exposed_to_ui(self):
        code = '// in presentation\nval items: List<ItemEntity> = repository.items\n'
        assert "entities_exposed_to_ui" in detect_anti_pattern(code)

    def test_entities_in_data_not_flagged(self):
        code = '// in data\nval items: List<ItemEntity> = repository.items\n'
        assert "entities_exposed_to_ui" not in detect_anti_pattern(code)

    def test_business_logic_in_viewmodel(self):
        code = 'class ItemListViewModel {\n  fun save(item: Item) { repository.save(item) }\n}\n'
        assert "business_logic_in_viewmodel" in detect_anti_pattern(code)

    def test_viewmodel_with_usecase_not_flagged(self):
        code = 'class ItemListViewModel(private val getItems: GetItemsUseCase) {\n  fun load() { getItems() }\n}\n'
        assert "business_logic_in_viewmodel" not in detect_anti_pattern(code)

    def test_globalscope_or_unstructured(self):
        code = 'GlobalScope.launch { work() }\n'
        assert "globalscope_or_unstructured" in detect_anti_pattern(code)

    def test_viewmodelscope_not_flagged(self):
        code = 'viewModelScope.launch { work() }\n'
        assert "globalscope_or_unstructured" not in detect_anti_pattern(code)

    def test_fat_repository(self):
        assert "fat_repository" in detect_anti_pattern(FAT_REPO)

    def test_small_repository_not_flagged(self):
        code = 'class ItemRepositoryImpl(\n  private val localDataSource: ItemLocalDataSource\n) : ItemRepository {\n  fun get(): List<Item> = localDataSource.get()\n}\n'
        assert "fat_repository" not in detect_anti_pattern(code)

    def test_circular_module_dependency(self):
        code = 'A depends on B and B depends on A\n'
        assert "circular_module_dependency" in detect_anti_pattern(code)

    def test_one_way_dependency_not_flagged(self):
        code = 'A depends on B only\n'
        assert "circular_module_dependency" not in detect_anti_pattern(code)


class TestReview:
    def test_review_detects(self):
        code = (
            '// in domain\nimport android.content.Context\n'
            'GlobalScope.launch { work() }\n'
        )
        review = review_android_clean_architecture(code)
        assert "android_framework_in_domain" in review.anti_patterns
        assert "globalscope_or_unstructured" in review.anti_patterns

    def test_review_clean(self):
        code = (
            'class GetItemsUseCase(private val repository: ItemRepository) {\n'
            '  suspend operator fun invoke(category: String): Result<List<Item>> {\n'
            '    return repository.getItemsByCategory(category)\n'
            '  }\n'
            '}\n'
        )
        review = review_android_clean_architecture(code)
        assert review.anti_patterns == ()
        assert review.idiom

    def test_review_is_frozen(self):
        review = review_android_clean_architecture("usecase operator fun invoke")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_classifies_repositories(self):
        review = review_android_clean_architecture("repository repositories datasource data source repository interface")
        assert review.area == AREA_REPOSITORIES
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = AndroidCleanArchitectureReview(
            area=AREA_ERROR_HANDLING,
            anti_patterns=("globalscope_or_unstructured",),
            idiom="Propagate errors with Result or a sealed Try type",
        )
        text = format_review(review)
        assert "Android Clean Architecture Review" in text
        assert "error_handling" in text
        assert "globalscope_or_unstructured" in text
        assert "sealed Try" in text

    def test_format_review_no_anti_patterns(self):
        review = AndroidCleanArchitectureReview(
            area=AREA_MAPPERS,
            anti_patterns=(),
            idiom="Keep entity/DTO to domain mappers as extension functions in the data layer",
        )
        text = format_review(review)
        assert "anti-patterns: none" in text
        assert "extension functions" in text


def test_android_clean_architecture_patterns_module_structure_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_module_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_module_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_dependency_rules_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_dependency_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_dependency_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_use_cases_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_use_cases_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_use_cases_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_repositories_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_repositories_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_repositories_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_mappers_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_mappers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_mappers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_dependency_injection_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_error_handling_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_anti_android_framework_in_domain_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_anti_android_framework_in_domain_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_anti_android_framework_in_domain_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_anti_entities_exposed_to_ui_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_anti_entities_exposed_to_ui_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_anti_entities_exposed_to_ui_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_anti_business_logic_in_viewmodel_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_anti_business_logic_in_viewmodel_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_anti_business_logic_in_viewmodel_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_anti_globalscope_or_unstructured_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_anti_globalscope_or_unstructured_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_anti_globalscope_or_unstructured_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_anti_fat_repository_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_anti_fat_repository_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_anti_fat_repository_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_android_clean_architecture_patterns_anti_circular_module_dependency_decision():
    import capri_runtime.android_clean_architecture_patterns as m
    r1 = m.android_clean_architecture_patterns_anti_circular_module_dependency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.android_clean_architecture_patterns_anti_circular_module_dependency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
