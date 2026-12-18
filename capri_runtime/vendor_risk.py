"""Third-party / vendor risk management (S107): vendor assessment,
risk scoring, questionnaires, and contract security checks.

A dependency-free reference model of the third-party-risk layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Vendors: vendor profiles with data access and criticality
- Assessments: assessment checklists with weighted questions
- Risk scoring: composite vendor risk from assessment answers
- Questionnaires: security questionnaire templates and responses
- Contract checks: security clauses in contracts (encryption,
  breach notification, audit rights)
- Remediation: vendor remediation tracking and status
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "VendorRiskError",
    "Vendor",
    "AssessmentQuestion",
    "VendorAssessment",
    "AssessmentVerdict",
    "QuestionnaireTemplate",
    "QuestionnaireResponse",
    "ContractClause",
    "ContractCheck",
    "VendorRiskManager",
    "VendorRiskScore",
]


class VendorRiskError(Exception):
    """Raised on invalid vendor-risk inputs."""


@dataclass
class Vendor:
    """A third-party vendor."""

    name: str
    criticality: str = "standard"    # critical, high, standard, low
    data_access: str = "none"        # none, internal, restricted, pii
    contact: str = ""

    def __post_init__(self) -> None:
        if self.criticality not in ("critical", "high", "standard", "low"):
            raise VendorRiskError(f"unknown criticality: {self.criticality}")


@dataclass
class AssessmentQuestion:
    """A weighted assessment question."""

    question: str
    weight: float = 10.0
    required: bool = True


@dataclass
class VendorAssessment:
    """A vendor assessment with answers."""

    vendor: str
    questions: list[AssessmentQuestion] = field(default_factory=list)
    answers: dict[str, bool] = field(default_factory=dict)

    def add_question(self, question: AssessmentQuestion) -> None:
        self.questions.append(question)

    def answer(self, question_text: str, value: bool) -> None:
        self.answers[question_text] = value

    @property
    def missing_required(self) -> list[str]:
        return [q.question for q in self.questions
                if q.required and q.question not in self.answers]


@dataclass
class AssessmentVerdict:
    """Result of scoring a vendor assessment."""

    score: float
    level: str
    missing: list[str] = field(default_factory=list)


def score_assessment(assessment: VendorAssessment) -> AssessmentVerdict:
    """Score a vendor assessment: weighted fraction of affirmative
    answers, penalized by missing required questions."""
    total_weight = sum(q.weight for q in assessment.questions)
    if total_weight == 0:
        return AssessmentVerdict(0.0, "low", assessment.missing_required)
    affirmed = sum(q.weight for q in assessment.questions
                   if assessment.answers.get(q.question, False))
    score = 100.0 * affirmed / total_weight
    missing = assessment.missing_required
    score -= 20.0 * len(missing)
    score = max(0.0, min(score, 100.0))
    if score >= 75:
        level = "low"
    elif score >= 50:
        level = "medium"
    elif score >= 25:
        level = "high"
    else:
        level = "critical"
    return AssessmentVerdict(score, level, missing)


@dataclass
class QuestionnaireTemplate:
    """A security questionnaire template."""

    name: str
    questions: list[AssessmentQuestion] = field(default_factory=list)

    def add(self, question: AssessmentQuestion) -> None:
        self.questions.append(question)


@dataclass
class QuestionnaireResponse:
    """A vendor's response to a questionnaire."""

    vendor: str
    template: str
    responses: dict[str, bool] = field(default_factory=dict)
    submitted: bool = False

    def answer(self, question_text: str, value: bool) -> None:
        self.responses[question_text] = value

    def completion(self, template: QuestionnaireTemplate) -> float:
        if not template.questions:
            return 0.0
        answered = sum(1 for q in template.questions
                       if q.question in self.responses)
        return answered / len(template.questions)


@dataclass
class ContractClause:
    """A security clause expected in a vendor contract."""

    name: str            # encryption, breach-notification, audit-rights
    required: bool = True


@dataclass
class ContractCheck:
    """A contract security check result."""

    clause: str
    present: bool
    required: bool = True


@dataclass
class VendorRiskScore:
    """A composite vendor risk score."""

    vendor: str
    score: float
    level: str
    factors: list[str] = field(default_factory=list)


@dataclass
class VendorRiskManager:
    """A vendor-risk manager."""

    vendors: dict[str, Vendor] = field(default_factory=dict)
    assessments: dict[str, VendorAssessment] = field(default_factory=dict)
    contracts: dict[str, list[ContractCheck]] = field(default_factory=dict)

    def register(self, vendor: Vendor) -> None:
        self.vendors[vendor.name] = vendor

    def assess(self, assessment: VendorAssessment) -> AssessmentVerdict:
        self.assessments[assessment.vendor] = assessment
        return score_assessment(assessment)

    def check_contract(self, vendor: str,
                       checks: list[ContractCheck]) -> None:
        self.contracts[vendor] = checks

    def composite_score(self, vendor_name: str) -> VendorRiskScore:
        """Composite risk: assessment score adjusted by vendor
        criticality and missing contract clauses."""
        vendor = self.vendors.get(vendor_name)
        if vendor is None:
            return VendorRiskScore(vendor_name, 0.0, "low",
                                   ["unknown-vendor"])
        factors: list[str] = []
        assessment = self.assessments.get(vendor_name)
        base = 50.0
        if assessment is not None:
            base = score_assessment(assessment).score
            factors.append("assessment")
        # Criticality modifier.
        criticality_penalty = {"critical": 20.0, "high": 10.0,
                               "standard": 0.0, "low": -10.0}
        base += criticality_penalty[vendor.criticality]
        if vendor.criticality != "low":
            factors.append(f"criticality:{vendor.criticality}")
        # Missing required contract clauses.
        checks = self.contracts.get(vendor_name, [])
        missing = [c.clause for c in checks
                   if c.required and not c.present]
        if missing:
            base -= 15.0 * len(missing)
            factors.append("missing-contract-clauses")
        score = max(0.0, min(base, 100.0))
        if score >= 75:
            level = "low"
        elif score >= 50:
            level = "medium"
        elif score >= 25:
            level = "high"
        else:
            level = "critical"
        return VendorRiskScore(vendor_name, score, level, factors)
