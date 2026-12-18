import dataclasses

import pytest

from capri_runtime.fastapi_patterns import (
    AREA_STRUCTURE, AREA_FACTORY, AREA_CONFIG, AREA_SCHEMAS,
    AREA_DEPS, AREA_ROUTERS, AREA_SERVICES, AREA_TESTING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    FastAPIReview, review_fastapi_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_STRUCTURE, AREA_FACTORY, AREA_CONFIG, AREA_SCHEMAS,
            AREA_DEPS, AREA_ROUTERS, AREA_SERVICES, AREA_TESTING,
        }

    def test_structure(self):
        assert classify_pattern_area("project structure project layout directory layout app package folder layout") == AREA_STRUCTURE

    def test_factory(self):
        assert classify_pattern_area("app factory create_app lifespan middleware startup shutdown") == AREA_FACTORY

    def test_config(self):
        assert classify_pattern_area("configuration pydantic-settings settings env file config.py") == AREA_CONFIG

    def test_schemas(self):
        assert classify_pattern_area("pydantic schema model_validator field emailstr response schema") == AREA_SCHEMAS

    def test_deps(self):
        assert classify_pattern_area("dependency injection dependency depends db session current user get_db") == AREA_DEPS

    def test_routers(self):
        assert classify_pattern_area("router endpoint response_model route status code apirouter") == AREA_ROUTERS

    def test_services(self):
        assert classify_pattern_area("service layer service business logic transaction userservice") == AREA_SERVICES

    def test_testing(self):
        assert classify_pattern_area("testing httpx pytest asgitransport fixture override") == AREA_TESTING

    def test_default_structure(self):
        assert classify_pattern_area("some unrelated topic") == AREA_STRUCTURE


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_factory_idiom(self):
        assert "create_app" in select_idiom(AREA_FACTORY)

    def test_routers_idiom(self):
        assert "response_model" in select_idiom(AREA_ROUTERS)

    def test_schemas_idiom(self):
        assert "pydantic" in select_idiom(AREA_SCHEMAS).lower()

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_STRUCTURE]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "logic_in_handler", "sync_db_in_async", "no_response_model",
            "missing_ordering", "broad_exception", "auth_conflation",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "@router.post('/users/', response_model=UserResponse, status_code=201)\n"
            "async def create_user(payload: UserCreate, db: DbDep) -> UserResponse:\n"
            "    try:\n"
            "        return await UserService(db).create(payload)\n"
            "    except DuplicateUserError:\n"
            "        raise HTTPException(status_code=400, detail='Email already registered')\n"
        )
        assert detect_anti_pattern(code) == []

    def test_logic_in_handler(self):
        code = (
            "@router.post('/users/')\n"
            "async def create_user(payload: UserCreate, db: DbDep):\n"
            "    hashed = bcrypt.hash(payload.password)\n"
            "    db.add(user)\n"
            "    await db.commit()\n"
            "    return user\n"
        )
        assert "logic_in_handler" in detect_anti_pattern(code)

    def test_service_layer_not_flagged(self):
        code = (
            "@router.post('/users/', response_model=UserResponse)\n"
            "async def create_user(payload: UserCreate, db: DbDep) -> UserResponse:\n"
            "    return await UserService(db).create(payload)\n"
        )
        assert "logic_in_handler" not in detect_anti_pattern(code)

    def test_sync_db_in_async(self):
        code = (
            "@router.get('/items/')\n"
            "async def list_items(db: Session = Depends(get_db)):\n"
            "    return db.query(Item).all()\n"
        )
        assert "sync_db_in_async" in detect_anti_pattern(code)

    def test_async_db_not_flagged(self):
        code = (
            "@router.get('/items/')\n"
            "async def list_items(db: AsyncSession = Depends(get_db)):\n"
            "    result = await db.execute(select(Item))\n"
            "    return result.scalars().all()\n"
        )
        assert "sync_db_in_async" not in detect_anti_pattern(code)

    def test_no_response_model(self):
        code = "@router.get('/items/')\nasync def list_items(db: DbDep):\n    return []\n"
        assert "no_response_model" in detect_anti_pattern(code)

    def test_response_model_present_not_flagged(self):
        code = "@router.get('/items/', response_model=ItemList)\nasync def list_items(db: DbDep):\n    return []\n"
        assert "no_response_model" not in detect_anti_pattern(code)

    def test_missing_ordering(self):
        code = "select(User).offset(skip).limit(limit)\n"
        assert "missing_ordering" in detect_anti_pattern(code)

    def test_with_ordering_not_flagged(self):
        code = "select(User).order_by(User.id).offset(skip).limit(limit)\n"
        assert "missing_ordering" not in detect_anti_pattern(code)

    def test_broad_exception(self):
        code = "except Exception:\n    pass\n"
        assert "broad_exception" in detect_anti_pattern(code)

    def test_specific_exception_not_flagged(self):
        code = "except DuplicateUserError:\n    raise HTTPException(status_code=400)\n"
        assert "broad_exception" not in detect_anti_pattern(code)

    def test_auth_conflation(self):
        code = "if not current_user.is_active:\n    raise HTTPException(status_code=403)\n"
        assert "auth_conflation" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "@router.post('/users/')\n"
            "async def create_user(payload: UserCreate, db: DbDep):\n"
            "    hashed = bcrypt.hash(payload.password)\n"
            "    db.add(user)\n"
            "    await db.commit()\n"
            "    return user\n"
        )
        review = review_fastapi_code(code)
        assert review.area == AREA_ROUTERS
        assert "logic_in_handler" in review.anti_patterns
        assert "no_response_model" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "@router.post('/users/', response_model=UserResponse, status_code=201)\n"
            "async def create_user(payload: UserCreate, db: DbDep) -> UserResponse:\n"
            "    try:\n"
            "        return await UserService(db).create(payload)\n"
            "    except DuplicateUserError:\n"
            "        raise HTTPException(status_code=400, detail='Email already registered')\n"
        )
        review = review_fastapi_code(code)
        assert review.area == AREA_ROUTERS
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_fastapi_code("@router.get('/')\nasync def root():\n    return {'ok': True}\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_fastapi_code("service layer business logic transaction userservice")
        assert review.area == AREA_SERVICES
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = FastAPIReview(
            area=AREA_SCHEMAS,
            anti_patterns=("no_response_model",),
            idiom="Use Pydantic v2 schemas with Field constraints",
        )
        text = format_review(review)
        assert "FastAPI Pattern Review" in text
        assert "pydantic_schemas" in text
        assert "no_response_model" in text
        assert "Pydantic v2 schemas" in text

    def test_format_review_no_anti_patterns(self):
        review = FastAPIReview(area=AREA_DEPS, anti_patterns=(), idiom="Annotated type aliases")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_fastapi_patterns_project_structure_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_project_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_project_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_app_factory_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_app_factory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_app_factory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_configuration_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_configuration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_configuration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_pydantic_schemas_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_pydantic_schemas_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_pydantic_schemas_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_dependency_injection_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_router_endpoints_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_router_endpoints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_router_endpoints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_service_layer_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_testing_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_anti_logic_in_handler_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_anti_logic_in_handler_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_anti_logic_in_handler_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_anti_sync_db_in_async_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_anti_sync_db_in_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_anti_sync_db_in_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_anti_no_response_model_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_anti_no_response_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_anti_no_response_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_anti_missing_ordering_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_anti_missing_ordering_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_anti_missing_ordering_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_anti_broad_exception_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_anti_broad_exception_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_anti_broad_exception_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_anti_auth_conflation_decision():
    import capri_runtime.fastapi_patterns as m
    r1 = m.fastapi_patterns_anti_auth_conflation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_anti_auth_conflation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
