import dataclasses

import pytest

from capri_runtime.rails_patterns import (
    AREA_DIRECTORY, AREA_CONTROLLERS, AREA_SERVICES, AREA_FORMS,
    AREA_QUERIES, AREA_ACTIVE_RECORD, AREA_JOBS, AREA_VIEWS,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    RailsReview, review_rails_code, format_review,
)

GOD_CONTROLLER = "class InvoicesController < ApplicationController\n" + "  def index\n    pass\n  end\n" * 30
FAT_MODEL = "class Invoice < ApplicationRecord\n" + "  def helper\n    pass\n  end\n" * 70


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_DIRECTORY, AREA_CONTROLLERS, AREA_SERVICES, AREA_FORMS,
            AREA_QUERIES, AREA_ACTIVE_RECORD, AREA_JOBS, AREA_VIEWS,
        }

    def test_directory(self):
        assert classify_pattern_area("directory contract app/ directory directory structure app/lib app/utils") == AREA_DIRECTORY

    def test_controllers(self):
        assert classify_pattern_area("skinny controller controller controller action thin controller") == AREA_CONTROLLERS

    def test_services(self):
        assert classify_pattern_area("service object service .call result object") == AREA_SERVICES

    def test_forms(self):
        assert classify_pattern_area("form object form nested attributes virtual attributes") == AREA_FORMS

    def test_queries(self):
        assert classify_pattern_area("query object query scope composable query") == AREA_QUERIES

    def test_active_record(self):
        assert classify_pattern_area("activerecord active record eager load n+1 counter cache strict_loading") == AREA_ACTIVE_RECORD

    def test_jobs(self):
        assert classify_pattern_area("background job job retry_on discard_on sidekiq solid queue") == AREA_JOBS

    def test_views(self):
        assert classify_pattern_area("viewcomponent view component hotwire turbo stimulus partial") == AREA_VIEWS

    def test_default_controllers(self):
        assert classify_pattern_area("some unrelated topic") == AREA_CONTROLLERS


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_controller_idiom(self):
        assert "thin" in select_idiom(AREA_CONTROLLERS)

    def test_views_idiom(self):
        assert "Hotwire" in select_idiom(AREA_VIEWS)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_CONTROLLERS]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "god_controller", "fat_model", "callback_chain",
            "nested_attributes_complex_form", "default_scope_critical",
            "model_named_after_db_concept", "js_before_hotwire",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'class InvoicesController < ApplicationController\n'
            '  def create\n'
            '    result = Invoices::Create.call(params: params, user: current_user)\n'
            '    redirect_to result.invoice if result.success?\n'
            '  end\n'
            'end\n'
        )
        assert detect_anti_pattern(code) == []

    def test_god_controller(self):
        assert "god_controller" in detect_anti_pattern(GOD_CONTROLLER)

    def test_small_controller_not_flagged(self):
        code = 'class InvoicesController < ApplicationController\n  def create\n    result = Invoices::Create.call(params: params)\n  end\nend\n'
        assert "god_controller" not in detect_anti_pattern(code)

    def test_fat_model(self):
        assert "fat_model" in detect_anti_pattern(FAT_MODEL)

    def test_small_model_not_flagged(self):
        code = 'class Invoice < ApplicationRecord\n  belongs_to :user\nend\n'
        assert "fat_model" not in detect_anti_pattern(code)

    def test_callback_chain(self):
        code = 'class User < ApplicationRecord\n  after_save :update_cache, :send_notifications, :enqueue_export\nend\n'
        assert "callback_chain" in detect_anti_pattern(code)

    def test_single_callback_not_flagged(self):
        code = 'class User < ApplicationRecord\n  before_validation :normalize_email\nend\n'
        assert "callback_chain" not in detect_anti_pattern(code)

    def test_nested_attributes_complex_form(self):
        code = 'class Order < ApplicationRecord\n  accepts_nested_attributes_for :items # conditional cross-model\nend\n'
        assert "nested_attributes_complex_form" in detect_anti_pattern(code)

    def test_simple_nested_attributes_not_flagged(self):
        code = 'class Order < ApplicationRecord\n  accepts_nested_attributes_for :items\nend\n'
        assert "nested_attributes_complex_form" not in detect_anti_pattern(code)

    def test_default_scope_critical(self):
        code = 'class Post < ApplicationRecord\n  default_scope { where(deleted: false) }\nend\n'
        assert "default_scope_critical" in detect_anti_pattern(code)

    def test_named_scope_not_flagged(self):
        code = 'class Post < ApplicationRecord\n  scope :published, -> { where(published: true) }\nend\n'
        assert "default_scope_critical" not in detect_anti_pattern(code)

    def test_model_named_after_db_concept(self):
        code = 'class UserRole < ApplicationRecord\nend\n'
        assert "model_named_after_db_concept" in detect_anti_pattern(code)

    def test_normal_model_not_flagged(self):
        code = 'class User < ApplicationRecord\nend\n'
        assert "model_named_after_db_concept" not in detect_anti_pattern(code)

    def test_js_before_hotwire(self):
        code = 'server-rendered page with React\n'
        assert "js_before_hotwire" in detect_anti_pattern(code)

    def test_spa_justified_not_flagged(self):
        code = 'genuinely SPA-shaped app with React\n'
        assert "js_before_hotwire" not in detect_anti_pattern(code)


class TestReview:
    def test_review_detects(self):
        review = review_rails_code(GOD_CONTROLLER)
        assert "god_controller" in review.anti_patterns

    def test_review_clean(self):
        code = (
            'class InvoicesController < ApplicationController\n'
            '  def create\n'
            '    result = Invoices::Create.call(params: params, user: current_user)\n'
            '    redirect_to result.invoice if result.success?\n'
            '  end\n'
            'end\n'
        )
        review = review_rails_code(code)
        assert review.anti_patterns == ()
        assert review.idiom

    def test_review_is_frozen(self):
        review = review_rails_code("service object .call")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_classifies_jobs(self):
        review = review_rails_code("background job job retry_on discard_on sidekiq solid queue")
        assert review.area == AREA_JOBS
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = RailsReview(
            area=AREA_ACTIVE_RECORD,
            anti_patterns=("default_scope_critical",),
            idiom="Eager-load associations; prefer explicit named scopes over default_scope",
        )
        text = format_review(review)
        assert "Rails Pattern Review" in text
        assert "active_record_idioms" in text
        assert "default_scope_critical" in text
        assert "Eager-load" in text

    def test_format_review_no_anti_patterns(self):
        review = RailsReview(
            area=AREA_SERVICES,
            anti_patterns=(),
            idiom="Use service objects with .call returning a Result, namespaced by domain",
        )
        text = format_review(review)
        assert "anti-patterns: none" in text
        assert ".call" in text


def test_rails_patterns_directory_contract_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_directory_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_directory_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_skinny_controllers_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_skinny_controllers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_skinny_controllers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_service_objects_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_service_objects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_service_objects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_form_objects_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_form_objects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_form_objects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_query_objects_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_query_objects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_query_objects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_active_record_idioms_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_active_record_idioms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_active_record_idioms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_background_jobs_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_background_jobs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_background_jobs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_views_hotwire_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_views_hotwire_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_views_hotwire_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_anti_god_controller_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_anti_god_controller_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_anti_god_controller_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_anti_fat_model_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_anti_fat_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_anti_fat_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_anti_callback_chain_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_anti_callback_chain_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_anti_callback_chain_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_anti_nested_attributes_complex_form_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_anti_nested_attributes_complex_form_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_anti_nested_attributes_complex_form_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_anti_default_scope_critical_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_anti_default_scope_critical_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_anti_default_scope_critical_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_anti_model_named_after_db_concept_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_anti_model_named_after_db_concept_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_anti_model_named_after_db_concept_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_anti_js_before_hotwire_decision():
    import capri_runtime.rails_patterns as m
    r1 = m.rails_patterns_anti_js_before_hotwire_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_anti_js_before_hotwire_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
