import dataclasses

import pytest

from capri_runtime.nestjs_patterns import (
    AREA_STRUCTURE, AREA_BOOTSTRAP, AREA_MODULES, AREA_DTO,
    AREA_AUTH, AREA_EXCEPTIONS, AREA_CONFIG, AREA_PERSISTENCE,
    AREA_TESTING, AREA_PRODUCTION,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    NestReview, review_nest_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 10
        assert set(PATTERN_AREAS) == {
            AREA_STRUCTURE, AREA_BOOTSTRAP, AREA_MODULES, AREA_DTO,
            AREA_AUTH, AREA_EXCEPTIONS, AREA_CONFIG, AREA_PERSISTENCE,
            AREA_TESTING, AREA_PRODUCTION,
        }

    def test_structure(self):
        assert classify_pattern_area("project structure feature module common/ directory layout") == AREA_STRUCTURE

    def test_bootstrap(self):
        assert classify_pattern_area("bootstrap global validation validationpipe useglobalpipes main.ts") == AREA_BOOTSTRAP

    def test_modules(self):
        assert classify_pattern_area("module controller provider injectable thin controller exports") == AREA_MODULES

    def test_dto(self):
        assert classify_pattern_area("dto class-validator isemail isstring isoptional response dto") == AREA_DTO

    def test_auth(self):
        assert classify_pattern_area("auth guard jwt roles useguards request context") == AREA_AUTH

    def test_exceptions(self):
        assert classify_pattern_area("exception filter error envelope http exception catch error shape") == AREA_EXCEPTIONS

    def test_config(self):
        assert classify_pattern_area("config environment env validation configuration.ts config module") == AREA_CONFIG

    def test_persistence(self):
        assert classify_pattern_area("persistence transaction repository orm prisma typeorm unit of work") == AREA_PERSISTENCE

    def test_testing(self):
        assert classify_pattern_area("testing test beforeall testingmodule unit test mock") == AREA_TESTING

    def test_production(self):
        assert classify_pattern_area("production structured logging health check rate limiting") == AREA_PRODUCTION

    def test_default_structure(self):
        assert classify_pattern_area("some unrelated topic") == AREA_STRUCTURE

    def test_config_module_not_modules(self):
        # "config module" must classify under config, not modules
        assert classify_pattern_area("config module") == AREA_CONFIG

    def test_testing_module_not_modules(self):
        # "testing module" must classify under testing, not modules
        assert classify_pattern_area("testing module") == AREA_TESTING

    def test_controller_not_dto(self):
        # a controller referencing a DTO class classifies under modules, not dto
        code = "@Controller('users') create(@Body() dto: CreateUserDto) { return this.svc.create(dto); }"
        assert classify_pattern_area(code) == AREA_MODULES


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_structure_idiom(self):
        assert "module" in select_idiom(AREA_STRUCTURE)

    def test_modules_idiom(self):
        assert "controller" in select_idiom(AREA_MODULES)

    def test_bootstrap_idiom(self):
        assert "whitelist" in select_idiom(AREA_BOOTSTRAP)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_STRUCTURE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "missing_global_validation", "entity_leak", "logic_in_controller",
            "public_api_no_auth", "per_route_validation", "controller_transactions",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "@Controller('users')\n"
            "@UseGuards(JwtAuthGuard)\n"
            "export class UsersController {\n"
            "  constructor(private readonly usersService: UsersService) {}\n"
            "  @Get(':id')\n"
            "  getById(@Param('id', ParseUUIDPipe) id: string) { return this.usersService.getById(id); }\n"
            "}\n"
            "app.useGlobalPipes(new ValidationPipe({ whitelist: true }));\n"
        )
        assert detect_anti_pattern(code) == []

    def test_missing_global_validation(self):
        code = "@Controller('users')\n@Get()\nlist() { return []; }\n"
        assert "missing_global_validation" in detect_anti_pattern(code)

    def test_entity_leak(self):
        code = "@Controller('users')\n@Get()\nlist() { return this.usersRepo.entity; }\n"
        assert "entity_leak" in detect_anti_pattern(code)

    def test_logic_in_controller(self):
        code = "@Controller('users')\n@Get()\nlist() {\n  if (this.flag) { return []; }\n  return [];\n}\n"
        assert "logic_in_controller" in detect_anti_pattern(code)

    def test_public_api_no_auth(self):
        code = "@Controller('users')\n@Post()\ncreate(@Body() dto: Dto) { return []; }\n"
        assert "public_api_no_auth" in detect_anti_pattern(code)

    def test_controller_with_guard_not_flagged(self):
        code = "@Controller('users')\n@UseGuards(JwtAuthGuard)\n@Post()\ncreate() { return []; }\n"
        assert "public_api_no_auth" not in detect_anti_pattern(code)

    def test_per_route_validation(self):
        code = "@Controller('a')\n@Get()\none() { return new ValidationPipe(); }\n@Get()\ntwo() { return new ValidationPipe(); }\n"
        assert "per_route_validation" in detect_anti_pattern(code)

    def test_controller_transactions(self):
        code = "@Controller('users')\n@Post()\ncreate() { return this.db.transaction(() => {}); }\n"
        assert "controller_transactions" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "@Controller('users')\n"
            "export class UsersController {\n"
            "  @Get(':id')\n"
            "  getById(@Param('id') id: string) {\n"
            "    if (id) { return this.usersRepo.getById(id); }\n"
            "    return this.usersRepo.entity;\n"
            "  }\n"
            "}\n"
        )
        review = review_nest_code(code)
        assert review.area == AREA_MODULES
        assert "missing_global_validation" in review.anti_patterns
        assert "entity_leak" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "@Controller('users')\n"
            "@UseGuards(JwtAuthGuard)\n"
            "export class UsersController {\n"
            "  constructor(private readonly usersService: UsersService) {}\n"
            "  @Get(':id')\n"
            "  getById(@Param('id') id: string) { return this.usersService.getById(id); }\n"
            "}\n"
            "app.useGlobalPipes(new ValidationPipe({ whitelist: true }));\n"
        )
        review = review_nest_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_nest_code("@Controller('x') class A {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_nest_code("bootstrap global validation validationpipe main.ts")
        assert review.area == AREA_BOOTSTRAP
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = NestReview(
            area=AREA_MODULES,
            anti_patterns=("logic_in_controller",),
            idiom="Keep controllers thin",
        )
        text = format_review(review)
        assert "NestJS Pattern Review" in text
        assert "modules_controllers_providers" in text
        assert "logic_in_controller" in text
        assert "Keep controllers thin" in text

    def test_format_review_no_anti_patterns(self):
        review = NestReview(area=AREA_STRUCTURE, anti_patterns=(), idiom="feature modules")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_nestjs_project_structure_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_project_structure_decision(True)["feature_scoped"] is True
    assert m.nestjs_project_structure_decision(False)["feature_scoped"] is False


def test_nestjs_bootstrap_validation_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_bootstrap_validation_decision(True)["global_wire"] is True
    assert m.nestjs_bootstrap_validation_decision(False)["global_wire"] is False


def test_nestjs_mcp_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_mcp_decision(True)["logic_in_service"] is True
    assert m.nestjs_mcp_decision(False)["logic_in_service"] is False


def test_nestjs_dto_validation_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_dto_validation_decision(True)["validated"] is True
    assert m.nestjs_dto_validation_decision(False)["validated"] is False


def test_nestjs_auth_guards_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_auth_guards_decision(True)["module_local"] is True
    assert m.nestjs_auth_guards_decision(False)["module_local"] is False


def test_nestjs_exception_filters_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_exception_filters_decision(True)["consistent"] is True
    assert m.nestjs_exception_filters_decision(False)["consistent"] is False


def test_nestjs_config_environment_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_config_environment_decision(True)["typed_boot"] is True
    assert m.nestjs_config_environment_decision(False)["typed_boot"] is False


def test_nestjs_persistence_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_persistence_decision(True)["domain_providers"] is True
    assert m.nestjs_persistence_decision(False)["domain_providers"] is False


def test_nestjs_testing_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_testing_decision(True)["mocked"] is True
    assert m.nestjs_testing_decision(False)["mocked"] is False


def test_nestjs_production_defaults_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_production_defaults_decision(True)["secured"] is True
    assert m.nestjs_production_defaults_decision(False)["secured"] is False


def test_nestjs_anti_logic_in_controller_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_anti_logic_in_controller_decision(True)["clean"] is True
    assert m.nestjs_anti_logic_in_controller_decision(False)["clean"] is False


def test_nestjs_anti_public_api_decision():
    import capri_runtime.nestjs_patterns as m
    assert m.nestjs_anti_public_api_decision(True)["clean"] is True
    assert m.nestjs_anti_public_api_decision(False)["clean"] is False
