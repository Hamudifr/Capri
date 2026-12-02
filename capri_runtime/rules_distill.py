"""Rules distillation core (S364).

Deterministic, stdlib-only model of ECC's rules-distill skill: scan skills to
extract cross-cutting principles and distill them into rules - append, revise,
or create new rule files. The skill applies "deterministic collection + LLM
judgment"; the adoptable deterministic core is the **candidate validation,
verdict assignment, dedup/merge, and reporting machinery**:

* ``extraction_criteria`` - the four hard criteria a candidate must satisfy
  (appears in 2+ skills, actionable "do X"/"don't do Y", clear violation risk,
  not already in rules);
* ``validate_candidate`` - deterministically checks a candidate against the
  criteria (the 2+ skills and actionable-form checks are mechanical);
* ``VERDICTS`` / ``assign_verdict`` - the six-verdict decision (Append /
  Revise / New Section / New File / Already Covered / Too Specific);
* ``dedupe_candidates`` / ``merge_batches`` - cross-batch deduplication and the
  re-check of the "2+ skills" requirement using combined evidence;
* ``candidate_id`` - kebab-case ID derived from the principle;
* ``distillation_report`` - the summary table + details composition.

The LLM cross-read judgment is modeled as supplied candidate data, so the
distillation is fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

__all__ = [
    "VERDICT_APPEND",
    "VERDICT_REVISE",
    "VERDICT_NEW_SECTION",
    "VERDICT_NEW_FILE",
    "VERDICT_ALREADY_COVERED",
    "VERDICT_TOO_SPECIFIC",
    "VERDICTS",
    "Candidate",
    "extraction_criteria",
    "validate_candidate",
    "assign_verdict",
    "dedupe_candidates",
    "merge_batches",
    "candidate_id",
    "DistillationReport",
    "distillation_report",
]

VERDICT_APPEND = "Append"
VERDICT_REVISE = "Revise"
VERDICT_NEW_SECTION = "New Section"
VERDICT_NEW_FILE = "New File"
VERDICT_ALREADY_COVERED = "Already Covered"
VERDICT_TOO_SPECIFIC = "Too Specific"

VERDICTS = (
    VERDICT_APPEND, VERDICT_REVISE, VERDICT_NEW_SECTION, VERDICT_NEW_FILE,
    VERDICT_ALREADY_COVERED, VERDICT_TOO_SPECIFIC,
)

# The four extraction criteria (deterministic checks where possible).
def extraction_criteria() -> Tuple[str, ...]:
    """The four hard criteria a candidate must satisfy."""
    return (
        "appears_in_2plus_skills",
        "actionable_behavior_change",
        "clear_violation_risk",
        "not_already_in_rules",
    )


@dataclass(frozen=True)
class Candidate:
    """A distilled rule candidate."""

    principle: str
    evidence: Tuple[str, ...]
    violation_risk: str
    verdict: str
    target: str = ""
    confidence: str = "medium"
    draft: str = ""


def validate_candidate(
    principle: str,
    evidence: Sequence[str],
    violation_risk: str,
    already_in_rules: bool = False,
) -> dict:
    """Deterministically validate a candidate against the extraction criteria.

    Returns a dict of criterion -> bool. The mechanical checks (2+ skills,
    actionable form, violation risk present, not already in rules) are evaluated
    here; the "not already in rules" semantic check is supplied as a flag.
    """
    # Actionable form: "do X" or "don't do Y" (or "never X" / "always X").
    actionable = bool(
        re.search(r"\b(do|don't|never|always|avoid|ensure)\b", principle, re.IGNORECASE)
    )
    return {
        "appears_in_2plus_skills": len(evidence) >= 2,
        "actionable_behavior_change": actionable,
        "clear_violation_risk": bool(violation_risk.strip()),
        "not_already_in_rules": not already_in_rules,
    }


def assign_verdict(
    validation: dict,
    already_covered: bool = False,
    too_specific: bool = False,
) -> str:
    """Assign a verdict from the validation results and semantic flags.

    Precedence: Too Specific and Already Covered short-circuit; otherwise a
    candidate meeting all criteria gets a structural verdict (the caller picks
    Append/Revise/New Section/New File based on the target).
    """
    if too_specific:
        return VERDICT_TOO_SPECIFIC
    if already_covered:
        return VERDICT_ALREADY_COVERED
    if all(validation.values()):
        return VERDICT_APPEND  # default structural verdict; refine by target
    return VERDICT_TOO_SPECIFIC


def dedupe_candidates(candidates: Sequence[Candidate]) -> List[Candidate]:
    """Deduplicate candidates with the same or overlapping principles.

    Two candidates with the same normalized principle (or the same candidate ID)
    are merged, keeping the first and unioning their evidence.
    """
    seen: dict = {}
    result: List[Candidate] = []
    for c in candidates:
        cid = candidate_id(c.principle)
        if cid in seen:
            prev = seen[cid]
            merged_evidence = tuple(dict.fromkeys(prev.evidence + c.evidence))
            merged = Candidate(
                principle=prev.principle,
                evidence=merged_evidence,
                violation_risk=prev.violation_risk,
                verdict=prev.verdict,
                target=prev.target,
                confidence=prev.confidence,
                draft=prev.draft,
            )
            result[result.index(prev)] = merged
            seen[cid] = merged  # keep the pointer current for further merges
        else:
            seen[cid] = c
            result.append(c)
    return result


def merge_batches(batches: Sequence[Sequence[Candidate]]) -> List[Candidate]:
    """Merge candidates across batches, then re-check the 2+ skills requirement.

    A principle found in 1 skill per batch but 2+ skills total is valid - the
    combined evidence is unioned before the 2+ check.
    """
    all_candidates: List[Candidate] = []
    for batch in batches:
        all_candidates.extend(batch)
    deduped = dedupe_candidates(all_candidates)
    # Re-check the 2+ skills requirement using combined evidence.
    kept: List[Candidate] = []
    for c in deduped:
        if len(c.evidence) >= 2:
            kept.append(c)
    return kept


def candidate_id(principle: str) -> str:
    """Derive a kebab-case candidate ID from a principle."""
    # Lowercase, collapse non-alphanumerics to hyphens, strip, collapse repeats.
    cid = re.sub(r"[^a-z0-9]+", "-", principle.lower()).strip("-")
    cid = re.sub(r"-{2,}", "-", cid)
    return cid or "unnamed"


@dataclass(frozen=True)
class DistillationReport:
    """The rules distillation summary report."""

    skills_scanned: int
    rules_scanned: int
    candidates: Tuple[Candidate, ...]

    def summary_table(self) -> str:
        """Render the summary table."""
        lines = [
            "# Rules Distillation Report",
            "",
            "## Summary",
            f"Skills scanned: {self.skills_scanned} | "
            f"Rules: {self.rules_scanned} files | "
            f"Candidates: {len(self.candidates)}",
            "",
            "| # | Principle | Verdict | Target | Confidence |",
            "|---|-----------|---------|--------|------------|",
        ]
        for i, c in enumerate(self.candidates, 1):
            target = c.target or "—"
            lines.append(
                f"| {i} | {c.principle} | {c.verdict} | {target} | {c.confidence} |"
            )
        return "\n".join(lines)


def distillation_report(
    skills_scanned: int,
    rules_scanned: int,
    candidates: Sequence[Candidate],
) -> DistillationReport:
    """Compose the distillation report."""
    return DistillationReport(
        skills_scanned=skills_scanned,
        rules_scanned=rules_scanned,
        candidates=tuple(candidates),
    )
