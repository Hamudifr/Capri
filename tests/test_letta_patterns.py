"""Tests for letta_patterns."""

import pytest

from capri_runtime import letta_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 7
    assert len(m.MEMORY_TIERS) == 5
    for area in (
        m.AREA_CORE, m.AREA_DEFERRED, m.AREA_RECALL,
        m.AREA_SHARED, m.AREA_SKILLS, m.AREA_CONSTRAINTS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_CORE", "AREA_DEFERRED", "AREA_RECALL",
        "AREA_SHARED", "AREA_SKILLS", "AREA_CONSTRAINTS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area("Keep core memory lean: behavioral rules and indexes, not bulk detail.") == m.AREA_CORE
    assert m.classify_pattern_area("Organize deferred memory by subject with a live MEMORY.md index chain.") == m.AREA_DEFERRED
    assert m.classify_pattern_area("Search recall memory for past experience instead of duplicating it.") == m.AREA_RECALL
    assert m.classify_pattern_area("Share context across agents via git repos with per-agent projection roots.") == m.AREA_SHARED
    assert m.classify_pattern_area("Store procedures with a trigger in skills, not as knowledge.") == m.AREA_SKILLS
    assert m.classify_pattern_area("Validate every memory tree against its constraints before committing.") == m.AREA_CONSTRAINTS


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated request") == m.AREA_CORE


def test_select_idiom_by_area():
    for area in (
        m.AREA_CORE, m.AREA_DEFERRED, m.AREA_RECALL,
        m.AREA_SHARED, m.AREA_SKILLS, m.AREA_CONSTRAINTS,
    ):
        assert m.select_idiom(area) == m.IDIOMS[area]
    assert m.select_idiom("unknown") == m.IDIOMS[m.AREA_CORE]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("core memory bloated with derivable or transient detail", ["core_bloated"]),
        ("a stale MEMORY.md index that does not name new topics", ["index_stale"]),
        ("deferred memory storing a log of events instead of analysis", ["log_not_analysis"]),
        ("storing a secret or credential in memory", ["secret_stored"]),
        ("duplicating context that belongs to the environment", ["duplicate_context"]),
        ("a memory file whose path has no MEMORY.md on the way", ["depth_overflow"]),
        ("a memory tree committed without constraint validation", ["constraint_unvalidated"]),
    ],
)
def test_detect_anti_pattern_fires(text, expected):
    assert m.detect_anti_pattern(text) == expected


def test_detect_anti_pattern_guard_suppresses():
    assert m.detect_anti_pattern("core memory kept lean with detail moved to deferred memory") == []
    assert m.detect_anti_pattern("the index is updated whenever memory changes") == []


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern("core memory holds behavioral rules and indexes") == []


def test_memory_tier():
    assert m.memory_tier("a procedure with a trigger for running tests") == "skill"
    assert m.memory_tier("context shared across multiple agents") == "shared"
    assert m.memory_tier("search the past conversation history") == "recall"
    assert m.memory_tier("knowledge needed only when the subject comes up") == "deferred"
    assert m.memory_tier("identity and core behavior on every turn") == "core"


def test_memory_tier_default():
    assert m.memory_tier("some unspecified memory item") == "core"


def test_progressive_disclosure_stay():
    assert m.progressive_disclosure("orientation", shallow_has=True) == "stay"


def test_progressive_disclosure_open():
    assert m.progressive_disclosure("a specific topic", shallow_has=False, deep_has=True) == "open"


def test_progressive_disclosure_unavailable():
    assert m.progressive_disclosure("a missing topic", shallow_has=False, deep_has=False) == "unavailable"


def test_memory_index_valid_clean():
    tree = ["MEMORY.md", "projects/MEMORY.md", "projects/acme.md"]
    result = m.memory_index_valid(tree)
    assert result["valid"] is True
    assert result["root_present"] is True
    assert result["missing_indices"] == []


def test_memory_index_valid_missing_root():
    tree = ["projects/MEMORY.md", "projects/acme.md"]
    result = m.memory_index_valid(tree)
    assert result["valid"] is False
    assert result["root_present"] is False


def test_memory_index_valid_missing_intermediate():
    tree = ["MEMORY.md", "projects/acme.md"]
    result = m.memory_index_valid(tree)
    assert result["valid"] is False
    assert "projects/MEMORY.md" in result["missing_indices"]


def test_memory_budget_within():
    result = m.memory_budget(5000, max_core=65536)
    assert result["within"] is True
    assert result["core_chars"] == 5000
    assert 0 < result["utilization"] < 1


def test_memory_budget_exceeds():
    result = m.memory_budget(70000, max_core=65536)
    assert result["within"] is False


def test_memory_budget_no_limit():
    result = m.memory_budget(10_000_000)
    assert result["within"] is True
    assert result["max_core"] is None


def test_constraint_check_clean():
    files = [
        {"path": "MEMORY.md", "chars": 500},
        {"path": "persona.md", "chars": 1000},
        {"path": "projects/MEMORY.md", "chars": 300},
        {"path": "projects/acme.md", "chars": 5000},
    ]
    result = m.constraint_check(files)
    assert result["valid"] is True
    assert result["errors"] == []
    assert result["core_chars"] == 1500


def test_constraint_check_depth_exceeds():
    files = [{"path": "a/b/c/d.md", "chars": 100}]
    result = m.constraint_check(files, max_depth=2)
    assert result["valid"] is False
    assert any("maxDepth" in e for e in result["errors"])


def test_constraint_check_file_exceeds():
    files = [{"path": "MEMORY.md", "chars": 30000}]
    result = m.constraint_check(files, max_file_chars=20000)
    assert result["valid"] is False
    assert any("maxFileCharacters" in e for e in result["errors"])


def test_constraint_check_core_exceeds():
    files = [{"path": "MEMORY.md", "chars": 70000}]
    result = m.constraint_check(files, max_core_chars=65536)
    assert result["valid"] is False
    assert any("maxCoreMemoryCharacters" in e for e in result["errors"])


def test_memory_commit_self():
    msg = m.memory_commit("self", "Always use uv for Python", sources="conv 1 (msg 4), Charles, 2026-11-26")
    assert msg.startswith("memory(self): Always use uv for Python")
    assert "Sources:" in msg
    assert "conv 1" in msg


def test_memory_commit_dream():
    msg = m.memory_commit("dream", "Be concise", sources="transcript t7")
    assert msg.startswith("memory(dream): Be concise")


def test_memory_commit_normalizes_origin():
    msg = m.memory_commit("other", "Some learning")
    assert msg.startswith("memory(self): Some learning")


def test_frontmatter_valid_memory_file():
    text = "---\nname: acme\ndescription: How the Acme integration works.\n---\nbody"
    result = m.frontmatter_valid(text)
    assert result["valid"] is True
    assert result["keys"] == ["name", "description"]


def test_frontmatter_valid_index_no_frontmatter():
    text = "# MEMORY.md\n\nAn index of memory."
    result = m.frontmatter_valid(text)
    assert result["valid"] is True
    assert result["is_index"] is True


def test_frontmatter_invalid_missing_key():
    text = "---\nname: acme\n---\nbody"
    result = m.frontmatter_valid(text)
    assert result["valid"] is False


def test_frontmatter_invalid_extra_key():
    text = "---\nname: acme\ndescription: d\nextra: x\n---\nbody"
    result = m.frontmatter_valid(text)
    assert result["valid"] is False


def test_review_letta_code():
    text = "Keep core memory lean: behavioral rules and indexes, not bulk detail."
    review = m.review_letta_code(text)
    assert review.area == m.AREA_CORE
    assert review.idiom == m.IDIOMS[m.AREA_CORE]
    assert review.anti_patterns == ()


def test_review_letta_code_detects_anti():
    text = "core memory bloated with derivable or transient detail"
    review = m.review_letta_code(text)
    assert "core_bloated" in review.anti_patterns


def test_format_review():
    review = m.LettaReview(
        area=m.AREA_DEFERRED,
        anti_patterns=("index_stale",),
        idiom=m.IDIOMS[m.AREA_DEFERRED],
    )
    out = m.format_review(review)
    assert "Letta Review" in out
    assert "area: deferred" in out
    assert "index_stale" in out
    assert "idiom:" in out


def test_format_review_no_anti():
    review = m.LettaReview(area=m.AREA_CONSTRAINTS, anti_patterns=(), idiom=m.IDIOMS[m.AREA_CONSTRAINTS])
    out = m.format_review(review)
    assert "anti-patterns: none" in out


# --- S765 deepening: revision, discovery & priority distillations ----------

def test_revision_decision_no_failure():
    result = m.revision_decision(ac_failed=False)
    assert result["action"] == "none"
    assert result["revised"] is False
    assert result["confirmation_required"] is False


def test_revision_decision_constraint_blocking():
    result = m.revision_decision(ac_failed=True, constraint_found=True, blocking=True)
    assert result["action"] == "revise"
    assert result["revised"] is True
    assert result["confirmation_required"] is True
    assert "constraint" in result["reason"]


def test_revision_decision_constraint_not_blocking():
    result = m.revision_decision(ac_failed=True, constraint_found=True, blocking=False)
    assert result["revised"] is True
    assert result["confirmation_required"] is False


def test_revision_decision_no_constraint():
    result = m.revision_decision(ac_failed=True, constraint_found=False, blocking=False)
    assert result["action"] == "revise"
    assert result["revised"] is True
    assert "constraint" not in result["reason"]


def test_discovery_path_found():
    result = m.discovery_path(["architecture", "gotchas"], "architecture")
    assert result["discoverable"] is True
    assert result["entry"] == "architecture"


def test_discovery_path_lost():
    result = m.discovery_path(["architecture", "gotchas"], "incidents")
    assert result["discoverable"] is False
    assert result["entry"] == ""
    assert "effectively lost" in result["reason"]


def test_discovery_path_case_insensitive():
    result = m.discovery_path(["Architecture"], "architecture")
    assert result["discoverable"] is True


def test_priority_kind_required():
    assert m.priority_kind("Priority: Required") == "Required"
    assert m.priority_kind("This must pass") == "Required"


def test_priority_kind_important():
    assert m.priority_kind("Important to handle") == "Important"
    assert m.priority_kind("should be reviewed") == "Important"


def test_priority_kind_optional():
    assert m.priority_kind("nice to have") == "Optional"
    assert m.priority_kind("Optional; can skip") == "Optional"


def test_priority_kind_default():
    assert m.priority_kind("an unspecified criterion") == "Required"


# --- Anvil standard deepening (S800) -----------------

def test_core_memory_role():
    assert m.core_memory_role_decision(True)["core"] is True


def test_memory_block_order():
    assert m.memory_block_order_decision(True)["ordered"] is True


def test_deferred_memory():
    assert m.deferred_memory_decision(True)["deferred"] is True


def test_memory_file_limit():
    assert m.memory_file_limit_decision(1000)["limit"] == 1000


def test_memory_file_limit_none():
    assert m.memory_file_limit_decision(None)["limit"] is None


def test_core_memory_limit():
    assert m.core_memory_limit_decision(5000)["limit"] == 5000


def test_duplicate_context():
    assert m.duplicate_context_decision(False)["duplicated"] is False


def test_memory_identity():
    assert m.memory_identity_decision(True)["identity"] is True


def test_generalize():
    assert m.generalize_decision(True)["generalized"] is True


def test_memory_frontmatter():
    assert m.memory_frontmatter_decision(False)["frontmatter"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_deferred_knowledge():
    assert m.deferred_knowledge_decision(True)["knowledge"] is True


def test_shared_memory():
    assert m.shared_memory_decision(True)["shared"] is True


def test_commit_message():
    assert m.commit_message_decision(True)["committed"] is True


def test_commit_message_off():
    assert m.commit_message_decision(False)["committed"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_memory_constraint_decision():
    result = m.memory_constraint_decision("sample")
    assert result["constraint"] == "sample"
    assert "reason" in result

def test_memory_constraint_decision_default():
    result = m.memory_constraint_decision("unknown_xyz")
    assert result["constraint"] == "unknown_xyz"
    assert "reason" in result

def test_memfs_layout_decision():
    result = m.memfs_layout_decision("sample")
    assert result["layout"] == "sample"
    assert "reason" in result

def test_memfs_layout_decision_default():
    result = m.memfs_layout_decision("unknown_xyz")
    assert result["layout"] == "unknown_xyz"
    assert "reason" in result

def test_init_flow_decision():
    result = m.init_flow_decision("sample")
    assert result["flow"] == "sample"
    assert "reason" in result

def test_init_flow_decision_default():
    result = m.init_flow_decision("unknown_xyz")
    assert result["flow"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_core_memory_shrink_decision():
    assert m.core_memory_shrink_decision(True)["shrunk"] is True

def test_core_memory_shrink_decision_off():
    assert m.core_memory_shrink_decision(False)["shrunk"] is False

def test_deferred_index_decision():
    assert m.deferred_index_decision(True)["indexed"] is True

def test_deferred_index_decision_off():
    assert m.deferred_index_decision(False)["indexed"] is False

def test_shared_repo_decision():
    assert m.shared_repo_decision(True)["managed"] is True

def test_shared_repo_decision_off():
    assert m.shared_repo_decision(False)["managed"] is False


def test_core_memory_role_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.core_memory_role_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.core_memory_role_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_block_order_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.memory_block_order_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_block_order_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deferred_memory_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.deferred_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deferred_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_duplicate_context_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.duplicate_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.duplicate_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_identity_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.memory_identity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_identity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generalize_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.generalize_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generalize_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_frontmatter_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.memory_frontmatter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_frontmatter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deferred_knowledge_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.deferred_knowledge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deferred_knowledge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_shared_memory_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.shared_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.shared_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_commit_message_decision():
    import capri_runtime.letta_patterns as m
    r1 = m.commit_message_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.commit_message_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
