"""numpy scientific-computing patterns core (S818).

Deterministic, stdlib-only model of the NumPy numerical-computing library.
NumPy centers on the **ndarray**: **array creation** builds arrays, the
**dtype** system fixes element types, **indexing** selects and views subsets,
**ufuncs and broadcasting** apply elementwise and shape-flexible operations,
**linear algebra** solves matrix problems, **random** generates numbers, and
**array testing** verifies results.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the numpy area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented numpy anti-patterns;
* ``NumpyReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CREATION",
    "AREA_DTYPES",
    "AREA_INDEXING",
    "AREA_UFUNCS",
    "AREA_LINALG",
    "AREA_RANDOM",
    "AREA_TESTING",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_creation_kind",
    "select_dtype_kind",
    "select_indexing_kind",
    "select_ufunc_kind",
    "select_linalg_kind",
    "select_random_kind",
    "select_testing_kind",
    "detect_anti_pattern",
    "numpy_creation_decision",
    "numpy_dtypes_decision",
    "numpy_indexing_decision",
    "numpy_ufuncs_decision",
    "numpy_linalg_decision",
    "numpy_random_decision",
    "numpy_testing_decision",
    "numpy_anti_float_precision_decision",
    "numpy_anti_uninitialized_array_decision",
    "numpy_anti_implicit_cast_dtype_decision",
    "numpy_anti_copy_vs_view_decision",
    "numpy_anti_nan_handling_decision",
    "numpy_anti_in_place_mutation_decision",
    "NumpyReview",
    "format_review",
    "NumpyPlan",
    "plan_computing",
    "format_plan",
]

AREA_CREATION = "array_creation"
AREA_DTYPES = "dtypes"
AREA_INDEXING = "indexing"
AREA_UFUNCS = "ufuncs_broadcasting"
AREA_LINALG = "linear_algebra"
AREA_RANDOM = "random_numbers"
AREA_TESTING = "array_testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CREATION: "Create arrays with the right shape and dtype",
    AREA_DTYPES: "Choose and cast array dtypes deliberately",
    AREA_INDEXING: "Index and slice arrays without accidental copies",
    AREA_UFUNCS: "Apply ufuncs with correct broadcasting and dtype",
    AREA_LINALG: "Solve matrix and linear-algebra problems",
    AREA_RANDOM: "Generate random numbers with seeded, reproducible state",
    AREA_TESTING: "Verify array results with array-aware assertions",
}

IDIOMS: Dict[str, str] = {
    AREA_CREATION: "Create arrays explicitly with the intended shape",
    AREA_DTYPES: "Choose dtypes to preserve precision and intent",
    AREA_INDEXING: "Prefer views and explicit copies where needed",
    AREA_UFUNCS: "Use ufuncs and control broadcasting explicitly",
    AREA_LINALG: "Select the right linear-algebra routine for the problem",
    AREA_RANDOM: "Seed and scope random generation for reproducibility",
    AREA_TESTING: "Compare arrays with array-aware assertions",
}

_CLASSIFY_SIGNALS = {
    AREA_CREATION: ("array creation", "create array", "create an array", "array shape", "arange", "zeros", "empty"),
    AREA_DTYPES: ("dtype", "dtypes", "data type", "cast dtype", "typed array"),
    AREA_INDEXING: ("index", "indexing", "slice", "slicing", "boolean index", "fancy index"),
    AREA_UFUNCS: ("ufunc", "ufuncs", "broadcasting", "broadcast", "elementwise", "vectorize"),
    AREA_LINALG: ("linear algebra", "linalg", "matrix", "solve", "eigen", "dot product", "matmul"),
    AREA_RANDOM: ("random", "rng", "seed", "random number", "random generation", "np.random"),
    AREA_TESTING: ("test", "testing", "assert_allclose", "array test", "verify array", "compare array"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "float_precision_loss": "floating-point precision is lost silently",
    "uninitialized_array": "an array is used before it is initialized",
    "implicit_cast_dtype": "dtype changes implicitly during an operation",
    "copy_vs_view": "a view is used where a copy was intended",
    "nan_handling": "NaNs propagate and corrupt comparisons",
    "in_place_mutation": "an array is mutated in place unexpectedly",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a numpy concern into a numpy pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CREATION, AREA_DTYPES, AREA_INDEXING, AREA_UFUNCS,
                 AREA_LINALG, AREA_RANDOM, AREA_TESTING):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CREATION


def select_idiom(area: str) -> str:
    """Return the recommended technique for a numpy area."""
    return IDIOMS.get(area, IDIOMS[AREA_CREATION])


def select_creation_kind(kind: str) -> str:
    """Select a creation kind (zeros/empty/arange/from_data)."""
    k = kind.strip().lower()
    if "empty" in k:
        return "empty"
    if "arange" in k or "range" in k:
        return "arange"
    if "from" in k or "data" in k:
        return "from_data"
    return "zeros"


def select_dtype_kind(kind: str) -> str:
    """Select a dtype kind (float64/float32/int/custom)."""
    k = kind.strip().lower()
    if "float32" in k or "f4" in k:
        return "float32"
    if "int" in k:
        return "int"
    if "custom" in k:
        return "custom"
    return "float64"


def select_indexing_kind(kind: str) -> str:
    """Select an indexing kind (slice/boolean/fancy/view)."""
    k = kind.strip().lower()
    if "boolean" in k or "mask" in k:
        return "boolean"
    if "fancy" in k:
        return "fancy"
    if "view" in k:
        return "view"
    return "slice"


def select_ufunc_kind(kind: str) -> str:
    """Select a ufunc kind (elementwise/broadcast/vectorize/out)."""
    k = kind.strip().lower()
    if "broadcast" in k:
        return "broadcast"
    if "vectorize" in k:
        return "vectorize"
    if "out" in k:
        return "out"
    return "elementwise"


def select_linalg_kind(kind: str) -> str:
    """Select a linalg kind (solve/eig/dot/svd)."""
    k = kind.strip().lower()
    if "eig" in k or "eigen" in k:
        return "eig"
    if "dot" in k or "matmul" in k or "product" in k:
        return "dot"
    if "svd" in k:
        return "svd"
    return "solve"


def select_random_kind(kind: str) -> str:
    """Select a random kind (seeded/default/generator/distribution)."""
    k = kind.strip().lower()
    if "generator" in k or "rng" in k:
        return "generator"
    if "distribution" in k:
        return "distribution"
    if "seed" in k:
        return "seeded"
    return "default"


def select_testing_kind(kind: str) -> str:
    """Select a testing kind (allclose/equal/approx/compare)."""
    k = kind.strip().lower()
    if "equal" in k or "array_equal" in k:
        return "equal"
    if "approx" in k:
        return "approx"
    if "compare" in k:
        return "compare"
    return "allclose"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "float_precision_loss": {
        "affirm": ("floating-point precision lost silently", "float precision lost", "precision loss on float", "silent float precision loss"),
        "guard": ("precision preserved", "high precision kept", "float precision maintained", "precision retained"),
    },
    "uninitialized_array": {
        "affirm": ("array used before it is initialized", "array used uninitialized", "uninitialized array used", "array read before initialization"),
        "guard": ("array initialized first", "array fully initialized", "array populated before use", "array initialized before use"),
    },
    "implicit_cast_dtype": {
        "affirm": ("dtype changes implicitly", "implicit dtype cast", "dtype changed implicitly in an operation", "implicit dtype coercion"),
        "guard": ("dtype cast explicit", "explicit dtype cast", "dtype controlled explicitly", "dtype preserved explicitly"),
    },
    "copy_vs_view": {
        "affirm": ("a view used where a copy was intended", "copy intended but a view used", "view used instead of a copy", "copy replaced by a view"),
        "guard": ("a copy used where needed", "explicit copy made", "copy used instead of a view", "copy made before mutation"),
    },
    "nan_handling": {
        "affirm": ("nans propagate and corrupt comparisons", "nan propagation corrupts results", "nans left unhandled in comparisons", "nan values propagate unhandled"),
        "guard": ("nans handled explicitly", "nan values checked", "nan-safe comparison used", "nans filtered before comparison"),
    },
    "in_place_mutation": {
        "affirm": ("an array mutated in place unexpectedly", "unexpected in-place mutation", "array mutated in place unintentionally", "in-place mutation of an input array"),
        "guard": ("array not mutated in place", "no in-place mutation", "mutation is explicit", "input array left unmodified"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def numpy_creation_decision(ok: bool) -> dict:
    """Decide the creation decision.

    Grounded in the numpy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"creation": bool, "reason": str}``.
    """
    if ok:
        return {"creation": True, "reason": "Create arrays explicitly with the intended shape"}
    return {"creation": False, "reason": "the creation idiom is not satisfied"}


def numpy_dtypes_decision(ok: bool) -> dict:
    """Decide the dtypes decision.

    Grounded in the numpy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dtypes": bool, "reason": str}``.
    """
    if ok:
        return {"dtypes": True, "reason": "Choose dtypes to preserve precision and intent"}
    return {"dtypes": False, "reason": "the dtypes idiom is not satisfied"}


def numpy_indexing_decision(ok: bool) -> dict:
    """Decide the indexing decision.

    Grounded in the numpy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"indexing": bool, "reason": str}``.
    """
    if ok:
        return {"indexing": True, "reason": "Prefer views and explicit copies where needed"}
    return {"indexing": False, "reason": "the indexing idiom is not satisfied"}


def numpy_ufuncs_decision(ok: bool) -> dict:
    """Decide the ufuncs decision.

    Grounded in the numpy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ufuncs": bool, "reason": str}``.
    """
    if ok:
        return {"ufuncs": True, "reason": "Use ufuncs and control broadcasting explicitly"}
    return {"ufuncs": False, "reason": "the ufuncs idiom is not satisfied"}


def numpy_linalg_decision(ok: bool) -> dict:
    """Decide the linalg decision.

    Grounded in the numpy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"linalg": bool, "reason": str}``.
    """
    if ok:
        return {"linalg": True, "reason": "Select the right linear-algebra routine for the problem"}
    return {"linalg": False, "reason": "the linalg idiom is not satisfied"}


def numpy_random_decision(ok: bool) -> dict:
    """Decide the random decision.

    Grounded in the numpy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"random": bool, "reason": str}``.
    """
    if ok:
        return {"random": True, "reason": "Seed and scope random generation for reproducibility"}
    return {"random": False, "reason": "the random idiom is not satisfied"}


def numpy_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the numpy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Compare arrays with array-aware assertions"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}


def numpy_anti_float_precision_decision(clean: bool) -> dict:
    """Decide the numpy anti-float_precision_loss decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: floating-point precision is lost silently"}
    return {"clean": False, "reason": "anti-pattern present: floating-point precision is lost silently"}


def numpy_anti_uninitialized_array_decision(clean: bool) -> dict:
    """Decide the numpy anti-uninitialized_array decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an array is used before it is initialized"}
    return {"clean": False, "reason": "anti-pattern present: an array is used before it is initialized"}


def numpy_anti_implicit_cast_dtype_decision(clean: bool) -> dict:
    """Decide the numpy anti-implicit_cast_dtype decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: dtype changes implicitly during an operation"}
    return {"clean": False, "reason": "anti-pattern present: dtype changes implicitly during an operation"}


def numpy_anti_copy_vs_view_decision(clean: bool) -> dict:
    """Decide the numpy anti-copy_vs_view decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a view is used where a copy was intended"}
    return {"clean": False, "reason": "anti-pattern present: a view is used where a copy was intended"}


def numpy_anti_nan_handling_decision(clean: bool) -> dict:
    """Decide the numpy anti-nan_handling decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: NaNs propagate and corrupt comparisons"}
    return {"clean": False, "reason": "anti-pattern present: NaNs propagate and corrupt comparisons"}


def numpy_anti_in_place_mutation_decision(clean: bool) -> dict:
    """Decide the numpy anti-in_place_mutation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an array is mutated in place unexpectedly"}
    return {"clean": False, "reason": "anti-pattern present: an array is mutated in place unexpectedly"}


@dataclass(frozen=True)
class NumpyReview:
    """A deterministic numpy review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: NumpyReview) -> str:
    """Render the numpy review report."""
    lines = ["# numpy Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class NumpyPlan:
    """A deterministic numpy plan."""

    concern: str
    area: str
    creation_kind: str
    dtype_kind: str
    indexing_kind: str
    ufunc_kind: str
    linalg_kind: str
    random_kind: str
    testing_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_computing(
    concern: str,
    creation: str = "",
    dtype: str = "",
    indexing: str = "",
    ufunc: str = "",
    linalg: str = "",
    random_kind: str = "",
    testing: str = "",
) -> NumpyPlan:
    """Compose a deterministic numpy plan from the inputs."""
    area = classify_pattern_area(concern)
    creation_text = creation or concern
    dtype_text = dtype or concern
    indexing_text = indexing or concern
    ufunc_text = ufunc or concern
    linalg_text = linalg or concern
    random_text = random_kind or concern
    testing_text = testing or concern
    hits = detect_anti_pattern(concern + " " + dtype + " " + creation)
    return NumpyPlan(
        concern=concern,
        area=area,
        creation_kind=select_creation_kind(creation_text),
        dtype_kind=select_dtype_kind(dtype_text),
        indexing_kind=select_indexing_kind(indexing_text),
        ufunc_kind=select_ufunc_kind(ufunc_text),
        linalg_kind=select_linalg_kind(linalg_text),
        random_kind=select_random_kind(random_text),
        testing_kind=select_testing_kind(testing_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: NumpyPlan) -> str:
    """Render the numpy plan."""
    lines = ["# numpy Computing Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- creation: {plan.creation_kind}")
    lines.append(f"- dtype: {plan.dtype_kind}")
    lines.append(f"- indexing: {plan.indexing_kind}")
    lines.append(f"- ufunc: {plan.ufunc_kind}")
    lines.append(f"- linalg: {plan.linalg_kind}")
    lines.append(f"- random: {plan.random_kind}")
    lines.append(f"- testing: {plan.testing_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
