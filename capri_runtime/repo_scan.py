"""Cross-stack repo surface scan core (S363).

Deterministic, stdlib-only model of ECC's repo-scan skill: a cross-stack
source-code asset audit that tells you how much code is actually yours, what's
third-party, and what's dead weight. The skill installs an external tool and
produces HTML reports; the adoptable deterministic core is the **classification
and scoring machinery**:

* ``classify_file`` / ``classify_files`` - tag each file as project code,
  embedded third-party code, or build artifact;
* ``detect_libraries`` - identify bundled dependencies from directory names,
  header/license markers, and version markers, with likely versions;
* ``score_module`` - assign one of the four verdicts (Core Asset / Extract &
  Merge / Rebuild / Deprecate) based on ownership, duplication, and
  maintenance cost;
* ``scan_repo`` - the full pipeline: classify the surface, detect libraries,
  score modules, and highlight structural risks;
* ``ScanReport`` - the concise summary (counts, library inventory, module
  verdicts, structural risks).

The HTML report rendering is external; the core is the deterministic
classification/detection/scoring logic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

__all__ = [
    "PROJECT_CODE",
    "THIRD_PARTY",
    "BUILD_ARTIFACT",
    "FileClass",
    "classify_file",
    "classify_files",
    "LibraryHit",
    "detect_libraries",
    "VERDICT_CORE",
    "VERDICT_EXTRACT",
    "VERDICT_REBUILD",
    "VERDICT_DEPRECATE",
    "ModuleScore",
    "score_module",
    "StructuralRisk",
    "ScanReport",
    "scan_repo",
]

PROJECT_CODE = "project_code"
THIRD_PARTY = "third_party"
BUILD_ARTIFACT = "build_artifact"

# Build-artifact directory/file markers.
_BUILD_MARKERS = (
    "debug", "release", "obj", "ipch", "bin", "build", "dist", "out",
    ".next", ".nuxt", ".svelte-kit", "target", "node_modules/.cache",
)
# Third-party / vendored directory markers.
_THIRD_PARTY_MARKERS = (
    "vendor", "third_party", "thirdparty", "deps", "external", "node_modules",
    "bower_components", "pods", "frameworks",
)
# Known library names for detection.
_KNOWN_LIBRARIES = (
    "ffmpeg", "boost", "openssl", "openssl", "sqlite", "curl", "zlib",
    "jsoncpp", "rapidjson", "protobuf", "grpc", "spdlog", "fmt", "eigen",
    "opencv", "qt", "gtk", "sdl", "lua", "nginx", "redis", "mongo",
)
_VERSION_RE = re.compile(r"(\d+\.\d+(?:\.\d+)?)")


@dataclass(frozen=True)
class FileClass:
    """A file's classification."""

    path: str
    kind: str  # PROJECT_CODE / THIRD_PARTY / BUILD_ARTIFACT


def classify_file(path: str) -> FileClass:
    """Classify a single file path as project code, third-party, or build artifact."""
    parts = [p.lower() for p in path.replace("\\", "/").split("/")]
    name = parts[-1] if parts else ""

    # Build artifacts: path contains a build marker, or the file is a binary
    # artifact by extension.
    if any(marker in parts for marker in _BUILD_MARKERS):
        return FileClass(path, BUILD_ARTIFACT)
    if name.endswith((".o", ".a", ".so", ".dll", ".dylib", ".exe", ".obj",
                      ".pdb", ".map", ".min.js", ".min.css")):
        return FileClass(path, BUILD_ARTIFACT)

    # Third-party: vendored/dependency directories.
    if any(marker in parts for marker in _THIRD_PARTY_MARKERS):
        return FileClass(path, THIRD_PARTY)

    return FileClass(path, PROJECT_CODE)


def classify_files(paths: Sequence[str]) -> List[FileClass]:
    """Classify a sequence of file paths."""
    return [classify_file(p) for p in paths]


@dataclass(frozen=True)
class LibraryHit:
    """A detected embedded library with a likely version."""

    name: str
    version: Optional[str]
    evidence: str


def detect_libraries(surface: Sequence[str]) -> List[LibraryHit]:
    """Detect embedded libraries from directory names, headers, and version markers.

    ``surface`` is a sequence of path/content strings (e.g. directory names,
    license file contents, header paths). Returns LibraryHit objects for each
    known library found, with an extracted version when a version marker is
    present.
    """
    hits: List[LibraryHit] = []
    seen = set()
    for item in surface:
        text = item.lower()
        for lib in _KNOWN_LIBRARIES:
            if lib in text and lib not in seen:
                seen.add(lib)
                m = _VERSION_RE.search(text)
                version = m.group(1) if m else None
                hits.append(LibraryHit(name=lib, version=version, evidence=item))
    return hits


VERDICT_CORE = "core_asset"
VERDICT_EXTRACT = "extract_merge"
VERDICT_REBUILD = "rebuild"
VERDICT_DEPRECATE = "deprecate"


@dataclass(frozen=True)
class ModuleScore:
    """A module's scoring verdict."""

    module: str
    verdict: str  # one of the four VERDICT_* constants
    rationale: str


def score_module(
    module: str,
    project_files: int,
    third_party_files: int,
    duplicated: bool = False,
    outdated: bool = False,
    maintenance_cost: int = 1,
) -> ModuleScore:
    """Assign a module one of the four verdicts.

    - Core Asset: mostly project code, low maintenance cost, not duplicated.
    - Extract & Merge: duplicated wrappers or mixed ownership worth consolidating.
    - Rebuild: outdated vendored code or high maintenance cost to keep.
    - Deprecate: dead weight (build artifacts / unused third-party).
    """
    if duplicated:
        return ModuleScore(module, VERDICT_EXTRACT, "duplicated wrapper worth consolidating")
    if outdated or maintenance_cost >= 4:
        return ModuleScore(module, VERDICT_REBUILD, "outdated or high maintenance cost")
    if third_party_files > project_files and third_party_files > 0:
        return ModuleScore(module, VERDICT_DEPRECATE, "mostly third-party dead weight")
    return ModuleScore(module, VERDICT_CORE, "core project asset")


@dataclass(frozen=True)
class StructuralRisk:
    """A highlighted structural risk."""

    kind: str
    detail: str


@dataclass(frozen=True)
class ScanReport:
    """The concise repo-scan summary."""

    total_files: int
    project_code: int
    third_party: int
    build_artifact: int
    libraries: Tuple[LibraryHit, ...]
    modules: Tuple[ModuleScore, ...]
    risks: Tuple[StructuralRisk, ...]

    def format(self) -> str:
        """Render the concise summary."""
        lines = ["REPO SCAN SUMMARY", "=" * 17]
        lines.append(f"Total files:    {self.total_files}")
        lines.append(f"Project code:   {self.project_code}")
        lines.append(f"Third-party:    {self.third_party}")
        lines.append(f"Build artifact: {self.build_artifact}")
        lines.append("")
        lines.append("Detected libraries:")
        for lib in self.libraries:
            ver = lib.version or "unknown"
            lines.append(f"  - {lib.name} ({ver})")
        if not self.libraries:
            lines.append("  (none)")
        lines.append("")
        lines.append("Module verdicts:")
        for m in self.modules:
            lines.append(f"  - [{m.verdict}] {m.module}: {m.rationale}")
        lines.append("")
        lines.append("Structural risks:")
        for r in self.risks:
            lines.append(f"  - [{r.kind}] {r.detail}")
        if not self.risks:
            lines.append("  (none)")
        return "\n".join(lines)


def scan_repo(
    paths: Sequence[str],
    module_specs: Optional[Sequence[Tuple[str, int, int, bool, bool, int]]] = None,
) -> ScanReport:
    """Run the full scan pipeline: classify, detect libraries, score, summarize.

    ``paths`` is the repo file surface. ``module_specs`` is an optional
    sequence of (module, project_files, third_party_files, duplicated,
    outdated, maintenance_cost) for per-module scoring; when omitted, a single
    module covering the whole surface is scored.
    """
    classes = classify_files(paths)
    project = sum(1 for c in classes if c.kind == PROJECT_CODE)
    third = sum(1 for c in classes if c.kind == THIRD_PARTY)
    build = sum(1 for c in classes if c.kind == BUILD_ARTIFACT)

    libraries = detect_libraries(paths)

    if module_specs:
        modules = tuple(
            score_module(m, p, t, d, o, c)
            for (m, p, t, d, o, c) in module_specs
        )
    else:
        modules = (
            score_module("(root)", project, third,
                         duplicated=False, outdated=False,
                         maintenance_cost=1 if project else 3),
        )

    risks: List[StructuralRisk] = []
    if build > 0:
        risks.append(StructuralRisk("build_artifacts", f"{build} build artifacts committed"))
    if third > 0:
        risks.append(StructuralRisk("third_party", f"{third} third-party/vendored files"))
    dupes = [m for m in modules if m.verdict == VERDICT_EXTRACT]
    if dupes:
        risks.append(StructuralRisk("duplication", f"{len(dupes)} module(s) flagged for extract/merge"))
    rebuilds = [m for m in modules if m.verdict == VERDICT_REBUILD]
    if rebuilds:
        risks.append(StructuralRisk("outdated", f"{len(rebuilds)} module(s) flagged for rebuild"))

    return ScanReport(
        total_files=len(classes),
        project_code=project,
        third_party=third,
        build_artifact=build,
        libraries=tuple(libraries),
        modules=modules,
        risks=tuple(risks),
    )
