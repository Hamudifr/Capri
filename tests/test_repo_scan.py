"""Tests for capri_runtime.repo_scan (S363)."""
import pytest

from capri_runtime.repo_scan import (
    PROJECT_CODE, THIRD_PARTY, BUILD_ARTIFACT, FileClass, classify_file,
    classify_files, LibraryHit, detect_libraries, VERDICT_CORE,
    VERDICT_EXTRACT, VERDICT_REBUILD, VERDICT_DEPRECATE, ModuleScore,
    score_module, StructuralRisk, ScanReport, scan_repo,
)


# --- classify_file ---------------------------------------------------

def test_classify_project_code():
    assert classify_file("src/app.py").kind == PROJECT_CODE
    assert classify_file("lib/utils.ts").kind == PROJECT_CODE


def test_classify_third_party():
    assert classify_file("vendor/ffmpeg/avcodec.c").kind == THIRD_PARTY
    assert classify_file("node_modules/react/index.js").kind == THIRD_PARTY
    assert classify_file("third_party/boost/config.hpp").kind == THIRD_PARTY


def test_classify_build_artifact_dir():
    assert classify_file("build/debug/app.o").kind == BUILD_ARTIFACT
    assert classify_file("dist/bundle.min.js").kind == BUILD_ARTIFACT


def test_classify_build_artifact_ext():
    assert classify_file("src/app.dll").kind == BUILD_ARTIFACT
    assert classify_file("src/lib.so").kind == BUILD_ARTIFACT


def test_classify_files():
    classes = classify_files(["src/a.py", "vendor/b.c", "build/c.o"])
    assert [c.kind for c in classes] == [PROJECT_CODE, THIRD_PARTY, BUILD_ARTIFACT]


def test_file_class_frozen():
    fc = classify_file("src/a.py")
    with pytest.raises(Exception):
        fc.kind = THIRD_PARTY


# --- detect_libraries -------------------------------------------------

def test_detect_libraries():
    surface = ["vendor/ffmpeg-4.2", "third_party/boost_1_75_0/libs",
               "deps/openssl/include", "src/app.py"]
    hits = detect_libraries(surface)
    names = [h.name for h in hits]
    assert "ffmpeg" in names
    assert "boost" in names
    assert "openssl" in names


def test_detect_libraries_version():
    hits = detect_libraries(["vendor/ffmpeg-4.2"])
    assert hits[0].version == "4.2"


def test_detect_libraries_no_version():
    hits = detect_libraries(["deps/openssl"])
    assert hits[0].version is None


def test_detect_libraries_none():
    assert detect_libraries(["src/app.py", "lib/x.c"]) == []


# --- score_module ----------------------------------------------------

def test_score_core():
    m = score_module("core", project_files=10, third_party_files=1)
    assert m.verdict == VERDICT_CORE


def test_score_extract():
    m = score_module("wrap", project_files=5, third_party_files=0, duplicated=True)
    assert m.verdict == VERDICT_EXTRACT


def test_score_rebuild_outdated():
    m = score_module("old", project_files=3, third_party_files=0, outdated=True)
    assert m.verdict == VERDICT_REBUILD


def test_score_rebuild_cost():
    m = score_module("costly", project_files=3, third_party_files=0, maintenance_cost=5)
    assert m.verdict == VERDICT_REBUILD


def test_score_deprecate():
    m = score_module("dead", project_files=1, third_party_files=10)
    assert m.verdict == VERDICT_DEPRECATE


def test_module_score_frozen():
    m = score_module("m", 1, 0)
    with pytest.raises(Exception):
        m.verdict = VERDICT_CORE


# --- scan_repo -------------------------------------------------------

def test_scan_repo_counts():
    paths = ["src/app.py", "src/utils.py", "vendor/ffmpeg-4.2/avcodec.c",
             "build/debug/app.o", "node_modules/react/index.js"]
    report = scan_repo(paths)
    assert report.total_files == 5
    assert report.project_code == 2
    assert report.third_party == 2
    assert report.build_artifact == 1


def test_scan_repo_libraries():
    report = scan_repo(["vendor/ffmpeg-4.2/avcodec.c"])
    assert any(h.name == "ffmpeg" for h in report.libraries)


def test_scan_repo_risks():
    report = scan_repo(["src/app.py", "build/debug/app.o", "vendor/x/y.c"])
    risk_kinds = [r.kind for r in report.risks]
    assert "build_artifacts" in risk_kinds
    assert "third_party" in risk_kinds


def test_scan_repo_no_risks():
    report = scan_repo(["src/app.py", "src/b.py"])
    assert report.risks == ()


def test_scan_repo_module_specs():
    specs = [
        ("core_mod", 10, 1, False, False, 1),
        ("dup_mod", 3, 0, True, False, 1),
        ("old_mod", 2, 0, False, True, 1),
        ("dead_mod", 1, 8, False, False, 1),
    ]
    report = scan_repo(["src/x.py"], specs)
    verdicts = {m.module: m.verdict for m in report.modules}
    assert verdicts["core_mod"] == VERDICT_CORE
    assert verdicts["dup_mod"] == VERDICT_EXTRACT
    assert verdicts["old_mod"] == VERDICT_REBUILD
    assert verdicts["dead_mod"] == VERDICT_DEPRECATE


def test_scan_repo_format():
    report = scan_repo(["src/app.py", "vendor/ffmpeg-4.2/x.c"])
    text = report.format()
    assert "REPO SCAN SUMMARY" in text
    assert "Project code:" in text
    assert "ffmpeg" in text
    assert "Module verdicts:" in text
    assert "Structural risks:" in text
