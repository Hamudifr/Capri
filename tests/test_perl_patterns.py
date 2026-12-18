"""Tests for the modern Perl patterns core (S384)."""

import dataclasses

import pytest

from capri_runtime.perl_patterns import (
    AREA_CONTEXT,
    AREA_DATA_STRUCTURES,
    AREA_DEREF,
    AREA_ERROR_HANDLING,
    AREA_FILE_IO,
    AREA_MODULE_ORG,
    AREA_OO,
    AREA_PREAMBLE,
    AREA_REGEX,
    AREA_SIGNATURES,
    AREA_TOOLING,
    AREA_TYPE_CHECK,
    ANTI_PATTERNS,
    IDIOMS,
    PATTERN_AREAS,
    PerlReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_perl_code,
    select_idiom,
)


class TestClassifyPatternArea:
    def test_preamble(self):
        assert classify_pattern_area("use v5.36 pragma strict warnings") == AREA_PREAMBLE

    def test_signatures(self):
        assert classify_pattern_area("subroutine signature slurpy arity") == AREA_SIGNATURES

    def test_context(self):
        assert classify_pattern_area("scalar vs list context") == AREA_CONTEXT

    def test_deref(self):
        assert classify_pattern_area("postfix dereference circumfix") == AREA_DEREF

    def test_type_check(self):
        assert classify_pattern_area("isa operator type check blessed") == AREA_TYPE_CHECK

    def test_error_handling(self):
        assert classify_pattern_area("eval die try::tiny exception") == AREA_ERROR_HANDLING

    def test_oo(self):
        assert classify_pattern_area("moo moose class role corinna object") == AREA_OO

    def test_regex(self):
        assert classify_pattern_area("regex named capture precompiled qr") == AREA_REGEX

    def test_data_structures(self):
        assert classify_pattern_area("reference hash array slice deep access") == AREA_DATA_STRUCTURES

    def test_file_io(self):
        assert classify_pattern_area("open file io path::tiny slurp three-arg") == AREA_FILE_IO

    def test_module_org(self):
        assert classify_pattern_area("module project layout exporter") == AREA_MODULE_ORG

    def test_tooling(self):
        assert classify_pattern_area("perltidy perlcritic carton cpanfile lint") == AREA_TOOLING

    def test_default_is_preamble(self):
        assert classify_pattern_area("unrelated topic") == AREA_PREAMBLE

    def test_case_insensitive_and_trims(self):
        assert classify_pattern_area("  MOO class role  ") == AREA_OO


class TestIdioms:
    def test_every_area_has_idiom(self):
        assert set(IDIOMS) == set(PATTERN_AREAS)
        for area, idiom in IDIOMS.items():
            assert idiom

    def test_preamble_idiom(self):
        assert "v5.36" in select_idiom(AREA_PREAMBLE)

    def test_oo_idiom(self):
        assert "Moo" in select_idiom(AREA_OO)

    def test_unknown_area_falls_back(self):
        assert select_idiom("bogus") == IDIOMS[AREA_PREAMBLE]


class TestAntiPatterns:
    def test_registry_nonempty(self):
        assert len(ANTI_PATTERNS) >= 5

    def test_two_arg_open(self):
        assert "two_arg_open" in detect_anti_pattern("open FH, $filename;")

    def test_three_arg_open_not_flagged(self):
        code = "open my $fh, '<:encoding(UTF-8)', $path;"
        assert "two_arg_open" not in detect_anti_pattern(code)

    def test_indirect_object(self):
        assert "indirect_object" in detect_anti_pattern("my $o = new Foo(bar => 1);")

    def test_classmethod_new_not_flagged(self):
        code = "my $o = Foo->new(bar => 1);"
        assert "indirect_object" not in detect_anti_pattern(code)

    def test_disabled_strict_refs(self):
        assert "disabled_strict_refs" in detect_anti_pattern("no strict 'refs';")

    def test_string_eval(self):
        code = 'eval "require $module";'
        assert "string_eval" in detect_anti_pattern(code)

    def test_global_config(self):
        assert "global_config" in detect_anti_pattern("our $TIMEOUT = 30;")

    def test_excessive_underscore(self):
        code = "my @r = map { process($_) } grep { validate($_) } @items;"
        assert "excessive_underscore" in detect_anti_pattern(code)

    def test_clean_code_has_none(self):
        code = 'use v5.36;\nsub greet($name) { say "Hi $name" }\n1;'
        assert detect_anti_pattern(code) == []

    def test_multiple_detected(self):
        code = "open FH, $f;\nour $T = 1;"
        found = detect_anti_pattern(code)
        assert {"two_arg_open", "global_config"}.issubset(found)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = "open FH, $f;\nmy $o = new Foo(bar => 1);"
        review = review_perl_code(code)
        # "open" signal -> file_io (no earlier signal in this snippet)
        assert review.area == AREA_FILE_IO
        assert "two_arg_open" in review.anti_patterns
        assert "indirect_object" in review.anti_patterns

    def test_review_clean_no_anti_patterns(self):
        review = review_perl_code('use v5.36;\nsub greet($name) { say "Hi $name" }\n1;')
        assert review.anti_patterns == ()

    def test_review_frozen(self):
        review = review_perl_code("use v5.36;\n1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_idiom_present(self):
        review = review_perl_code("postfix dereference circumfix")
        assert review.idiom == select_idiom(review.area)


class TestFormatReview:
    def test_contains_sections(self):
        review = review_perl_code("use v5.36;\n1;")
        text = format_review(review)
        assert "Perl Pattern Review" in text
        assert "area:" in text
        assert "idiom:" in text

    def test_anti_patterns_none(self):
        text = format_review(review_perl_code("use v5.36;\n1;"))
        assert "anti-patterns: none" in text

    def test_anti_patterns_listed(self):
        text = format_review(review_perl_code("open FH, $f;"))
        assert "two_arg_open" in text


def test_perl_preamble_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_preamble_decision(True)["preamble"] is True
    assert m.perl_preamble_decision(False)["preamble"] is False


def test_perl_signature_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_signature_decision(True)["signatures"] is True
    assert m.perl_signature_decision(False)["signatures"] is False


def test_perl_context_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_context_decision(True)["contextual"] is True
    assert m.perl_context_decision(False)["contextual"] is False


def test_perl_dereferencing_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_dereferencing_decision(True)["clean"] is True
    assert m.perl_dereferencing_decision(False)["clean"] is False


def test_perl_type_check_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_type_check_decision(True)["typed"] is True
    assert m.perl_type_check_decision(False)["typed"] is False


def test_perl_error_handling_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_error_handling_decision(True)["handled"] is True
    assert m.perl_error_handling_decision(False)["handled"] is False


def test_perl_oo_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_oo_decision(True)["oo"] is True
    assert m.perl_oo_decision(False)["oo"] is False


def test_perl_regex_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_regex_decision(True)["safe"] is True
    assert m.perl_regex_decision(False)["safe"] is False


def test_perl_data_structures_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_data_structures_decision(True)["structured"] is True
    assert m.perl_data_structures_decision(False)["structured"] is False


def test_perl_file_io_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_file_io_decision(True)["safe"] is True
    assert m.perl_file_io_decision(False)["safe"] is False


def test_perl_module_org_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_module_org_decision(True)["organized"] is True
    assert m.perl_module_org_decision(False)["organized"] is False


def test_perl_anti_two_arg_open_decision():
    import capri_runtime.perl_patterns as m
    assert m.perl_anti_two_arg_open_decision(True)["clean"] is True
    assert m.perl_anti_two_arg_open_decision(False)["clean"] is False
