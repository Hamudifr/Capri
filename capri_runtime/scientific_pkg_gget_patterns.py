"""gget package patterns core (S466).

Deterministic, stdlib-only model of ECC's `scientific-pkg-gget` skill:
the gget CLI and Python workflow for quick genomic database queries,
sequence lookup, BLAST-style searches, enrichment checks, and
reproducible bioinformatics evidence logs. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> gget area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (gget not upgraded, docs not checked, no
  species/assembly, lost identifier prefixes, clinical interpretation,
  no reproducibility log);
* ``GgetReview`` / ``review_gget_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INSTALL", "AREA_CLI", "AREA_PYTHON", "AREA_MODULES", "AREA_LOG",
    "AREA_REVIEW", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "GgetReview", "review_gget_code", "format_review",
]

AREA_INSTALL = "installation"
AREA_CLI = "cli_patterns"
AREA_PYTHON = "python_patterns"
AREA_MODULES = "common_modules"
AREA_LOG = "reproducibility_log"
AREA_REVIEW = "review_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INSTALL: "gget installation in a clean Python environment",
    AREA_CLI: "gget CLI command shape and basic patterns",
    AREA_PYTHON: "gget Python package usage patterns",
    AREA_MODULES: "Common gget modules (search, info, seq, ref, blast, ...)",
    AREA_LOG: "Reproducible bioinformatics evidence logs",
    AREA_REVIEW: "gget review checklist",
}

IDIOMS: Dict[str, str] = {
    AREA_INSTALL: "Install/upgrade gget in a clean venv before relying on it",
    AREA_CLI: "Use gget <module> [arguments] [options] with explicit output files",
    AREA_PYTHON: "Call gget.search/info/seq with species and explicit identifiers",
    AREA_MODULES: "Pick the right module (search, info, seq, ref, blast, blat) for the task",
    AREA_LOG: "Record module, version, query, species, and output for replay",
    AREA_REVIEW: "Run the review checklist before treating output as evidence",
}


def _gget_not_upgraded(code: str) -> bool:
    return bool(re.search(r"(?i)(gget|pip install)", code)) and bool(
        re.search(r"(?i)(install|requirements|pip)", code)
    ) and not bool(re.search(r"(?i)(upgrade|--upgrade|--version|latest)", code))


def _docs_not_checked(code: str) -> bool:
    return bool(re.search(r"(?i)(gget\s+\w+|gget\.\w+)", code)) and bool(
        re.search(r"(?i)(arg|argument|option|param)", code)
    ) and not bool(re.search(r"(?i)(docs|documentation|help|--help)", code))


def _no_species_assembly(code: str) -> bool:
    return bool(re.search(r"(?i)(gget\s+\w+|gget\.\w+)", code)) and not bool(
        re.search(r"(?i)(species|assembly|-s\s|human|mouse)", code)
    )


def _lost_identifier_prefixes(code: str) -> bool:
    return bool(re.search(r"(?i)(ensembl|uniprot|ensg|ens|up|uniprot)", code)) and bool(
        re.search(r"(?i)(strip|replace|split|int\(|\.split)", code)
    ) and not bool(re.search(r"(?i)(preserve|keep|prefix|exact)", code))


def _clinical_interpretation(code: str) -> bool:
    return bool(re.search(r"(?i)(diagnos|clinical|treatment|patient|prognosis)", code)) and bool(
        re.search(r"(?i)(gget|result|output|variant)", code)
    ) and not bool(re.search(r"(?i)(database output|first.pass|not clinical|research)", code))


def _no_reproducibility_log(code: str) -> bool:
    return bool(re.search(r"(?i)(gget|blast|seq|search|enrich)", code)) and bool(
        re.search(r"(?i)(def\s+\w+|gget\.|subprocess)", code)
    ) and not bool(re.search(r"(?i)(log|record|reproduc|output file|evidence)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "gget_not_upgraded": "gget not upgraded/verified before use",
    "docs_not_checked": "gget module arguments used without checking docs",
    "no_species_assembly": "gget query without an explicit species/assembly",
    "lost_identifier_prefixes": "Ensembl/UniProt identifier prefixes stripped",
    "clinical_interpretation": "gget output treated as clinical interpretation",
    "no_reproducibility_log": "gget query not recorded in a reproducibility log",
}
_ANTI_CHECKS = {
    "gget_not_upgraded": _gget_not_upgraded,
    "docs_not_checked": _docs_not_checked,
    "no_species_assembly": _no_species_assembly,
    "lost_identifier_prefixes": _lost_identifier_prefixes,
    "clinical_interpretation": _clinical_interpretation,
    "no_reproducibility_log": _no_reproducibility_log,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_INSTALL: ("install", "installation", "pip install", "venv"),
        AREA_CLI: ("cli", "command line", "gget <module>", "cli pattern"),
        AREA_PYTHON: ("python", "python package", "gget.search", "python pattern"),
        AREA_MODULES: ("module", "common modules", "search, info, seq", "blast", "blat"),
        AREA_LOG: ("reproducibility", "evidence log", "reproducibility log", "log"),
        AREA_REVIEW: ("review checklist", "checklist", "review"),
    }
    for area in (AREA_INSTALL, AREA_CLI, AREA_PYTHON, AREA_MODULES, AREA_LOG, AREA_REVIEW):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INSTALL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INSTALL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class GgetReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_gget_code(code: str) -> GgetReview:
    area = classify_pattern_area(code)
    return GgetReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: GgetReview) -> str:
    lines = ["# gget Package Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
