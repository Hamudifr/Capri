"""Small, dependency-free Capri execution ledger primitives."""

from .ledger import HashChainLedger, LedgerIntegrityError
from .health import HealthState, build_health_report
from .models import EvaluationRecord, EvidenceStage, EvaluatorType, Status
from .strategy import (
    StrategyEvaluation,
    StrategyEvaluationError,
    StrategyMetrics,
    StrategyObservation,
    evaluate_strategies,
    verify_strategy_evaluation,
)
from .strategy_promotion import (
    CohortPromotionResult,
    PromotionCohort,
    StrategyPromotionAssessment,
    StrategyPromotionError,
    assess_strategy_canary,
)
from .action_capsule import (
    ActionCapsule,
    ActionCapsuleError,
    CapsuleEvent,
    CapsuleIntegrityError,
    CapsuleState,
    create_action_capsule,
    transition_action_capsule,
    verify_action_capsule_history,
)

from .canonical_json import (
    CanonicalJsonError,
    canonical_json,
    canonical_json_bytes,
    content_digest,
)
from .validation import RecordValidationError, contains_surrogate, validate_record

__all__ = [
    "EvaluationRecord", "EvidenceStage", "EvaluatorType", "Status",
    "RecordValidationError", "contains_surrogate", "validate_record",
    "CanonicalJsonError", "canonical_json", "canonical_json_bytes", "content_digest",
    "HashChainLedger",
    "LedgerIntegrityError", "HealthState", "build_health_report",
    "StrategyEvaluation", "StrategyEvaluationError", "StrategyMetrics",
    "StrategyObservation", "evaluate_strategies", "verify_strategy_evaluation",
    "PromotionCohort", "CohortPromotionResult", "StrategyPromotionAssessment",
    "StrategyPromotionError", "assess_strategy_canary",
    "ActionCapsule", "ActionCapsuleError", "CapsuleEvent", "CapsuleIntegrityError",
    "CapsuleState", "create_action_capsule", "transition_action_capsule",
    "verify_action_capsule_history",
]
