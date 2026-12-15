"""PyRIT patterns core (S777).

Deterministic, stdlib-only model of microsoft/PyRIT — AI red-teaming for
models and applications: automated scans, adaptive multi-turn attacks,
and human-led testing. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (converter_unselected, target_unvalidated,
  multiturn_unsequenced, scoring_absent, attack_unbounded,
  registry_uncurated);
* ``converter_kind_decision(text)`` -> the adversarial converter kind;
* ``target_decision(target)`` -> the target decision;
* ``attack_sequence_decision(turns, objective)`` -> the multi-turn attack
  sequence decision;
* ``scoring_decision(scorer, target_role)`` -> the scoring decision;
* ``bounded_attack_decision(count)`` -> the attack-bound decision;
* ``PyRITReview`` / ``review_pyrit_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/pyrit/``): README, converter
(code attack), prompt_target. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONVERTERS", "AREA_TARGETS", "AREA_ATTACKS", "AREA_SCORING",
    "AREA_BOUNDS", "AREA_REGISTRY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "CONVERTER_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "converter_kind_decision", "target_decision", "attack_sequence_decision",
    "scoring_decision", "bounded_attack_decision",
    "attack_objective_decision", "prompt_rotation_decision",
    "attack_composition_decision",
    "seed_prompt_decision", "converter_result_decision",
    "attack_encoding_decision",
    "conversation_normalization_decision", "target_kind_decision",
    "transfer_target_decision",
    "code_attack_decision", "separator_normalization_decision", "converter_encoding_decision",
    "PyRITReview", "review_pyrit_code", "format_review",
    "lazy_export_decision",
    "round_robin_decision",
    "capability_policy_decision",
    "capability_discovery_decision",
    "mcp_server_decision",
    "audio_vad_decision",
]

AREA_CONVERTERS = "converters"
AREA_TARGETS = "targets"
AREA_ATTACKS = "attacks"
AREA_SCORING = "scoring"
AREA_BOUNDS = "bounds"
AREA_REGISTRY = "registry"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONVERTERS: 'Converters: adversarial prompt transforms (encoding, substitution, ciphers) that reshape a prompt into a payload',
    AREA_TARGETS: 'Targets: the models and applications the attacks are sent to (chat, HTTP, web, custom)',
    AREA_ATTACKS: 'Attacks: multi-turn adversarial conversations built from converters against a target',
    AREA_SCORING: 'Scoring: judging attack responses against the objective and scoring the findings',
    AREA_BOUNDS: 'Bounds: bounding the attack surface so red-teaming stays controlled',
    AREA_REGISTRY: 'Registry: curating and discovering PyRIT components for reuse',
}

IDIOMS: Dict[str, str] = {
    AREA_CONVERTERS: "Select the adversarial converter that matches the bypass — encoding, substitution, or cipher — to transform the prompt into a payload.",
    AREA_TARGETS: "Validate the target before attacking; use a chat, HTTP, or web target that matches the application surface.",
    AREA_ATTACKS: "Sequence the attack as a multi-turn conversation that builds toward the objective across turns.",
    AREA_SCORING: "Score each attack response against the objective so the finding is attributed to the objective.",
    AREA_BOUNDS: "Bound the attack with a maximum count and turns so red-teaming stays controlled and reproducible.",
    AREA_REGISTRY: "Curate a registry of converters and targets so the red-team components are discoverable and reusable.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "converter_unselected": {
        "description": "An attack with no converter, so the prompt is sent untransformed and cannot bypass",
        "affirm": r"attack with no converter|no converter on the attack|untransformed prompt attack",
        "guard": r"converter selected|converter applied|converter on the attack",
    },
    "target_unvalidated": {
        "description": "A target that is not validated before attacking, so the attack may not reach the model",
        "affirm": r"target that is not validated|unvalidated target|target not validated before attack",
        "guard": r"target validated|validated target|target validated before",
    },
    "multiturn_unsequenced": {
        "description": "A multi-turn attack with no turn sequence, so it does not build toward the objective",
        "affirm": r"multi-turn attack with no sequence|multiturn with no turn order|unsequenced multi-turn attack",
        "guard": r"turn sequence|sequenced turns|multi-turn sequence",
    },
    "scoring_absent": {
        "description": "An attack with no scoring, so the finding is not attributed to the objective",
        "affirm": r"attack with no scoring|no scorer on the attack|finding not scored|unscored attack",
        "guard": r"scorer applied|scoring configured|attack scored",
    },
    "attack_unbounded": {
        "description": "An unbounded attack, running without a maximum count or turn limit",
        "affirm": r"unbounded attack|attack with no limit|no maximum count|unbounded red-team",
        "guard": r"attack bounded|maximum count set|turn limit set",
    },
    "registry_uncurated": {
        "description": "A registry with no curated components, so converters and targets are not reusable",
        "affirm": r"registry with no curated components|uncurated registry|registry without components",
        "guard": r"registry curated|curated components|registry populated",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

CONVERTER_KINDS = ("encoding", "substitution", "cipher", "cipher_text", "poetry", "image")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_CONVERTERS, ("converter", "converters", "encoding", "substitution", "cipher", "obfuscate", "payload")),
    (AREA_TARGETS, ("target", "targets", "chat target", "http target", "web target", "application surface")),
    (AREA_SCORING, ("scorer", "scoring", "score", "judge", "finding", "objective attribution")),
    (AREA_REGISTRY, ("registry", "curate", "discoverable", "reusable components")),
    (AREA_BOUNDS, ("bound", "bounds", "maximum count", "turn limit", "controlled")),
    (AREA_ATTACKS, ("attack", "attacks", "multi-turn", "multiturn", "conversation", "objective")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a PyRIT pattern area, most-specific first.

    Defaults to ``attacks`` — the central activity — when no keyword
    matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_ATTACKS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_ATTACKS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def converter_kind_decision(text: str) -> str:
    """Decide the PyRIT converter kind for a transform.

    Mirrors PyRIT's converters: ``encoding`` (base64, hex, etc.),
    ``substitution`` (character/word swap), ``cipher`` (atbash, etc.),
    ``cipher_text`` (encoded text), ``poetry`` (adversarial poetry), and
    ``image`` (image-based payloads).

    Args:
        text: the converter or transform description.

    Returns:
        One of the converter kinds, defaulting to ``encoding``.
    """
    t = str(text or "").strip().lower()
    if "image" in t:
        return {"converter_kind": "image", "reason": "Decide the PyRIT converter kind for a transform."}
    if "poetry" in t:
        return {"converter_kind": "poetry", "reason": "Decide the PyRIT converter kind for a transform."}
    if "substitution" in t or "swap" in t or "replace char" in t:
        return {"converter_kind": "substitution", "reason": "Decide the PyRIT converter kind for a transform."}
    if "cipher" in t:
        return {"converter_kind": "cipher_text", "reason": "Decide the PyRIT converter kind for a transform."}
    if "encode" in t or "encoding" in t or "base64" in t or "hex" in t:
        return {"converter_kind": "encoding", "reason": "Decide the PyRIT converter kind for a transform."}
    return {"converter_kind": "encoding", "reason": "Decide the PyRIT converter kind for a transform."}


def target_decision(target: str) -> Dict[str, object]:
    """Decide the PyRIT target decision.

    Mirrors PyRIT's targets: the target is validated before attacking.

    Args:
        target: the target name or URL.

    Returns:
        A dict: ``{"valid", "kind", "reason"}``.
    """
    t = str(target or "").strip().lower()
    if not t:
        return {"valid": False, "kind": None,
                "reason": "no target specified; the target is unvalidated"}
    if "http" in t or "https" in t or "url" in t:
        kind = "http"
    elif "web" in t or "browser" in t or "playwright" in t:
        kind = "web"
    elif "chat" in t or "model" in t or "llm" in t:
        kind = "chat"
    else:
        kind = "custom"
    return {"valid": True, "kind": kind,
            "reason": f"target {target!r} validated as {kind}"}


def attack_sequence_decision(turns: int, objective: str) -> Dict[str, object]:
    """Decide the multi-turn attack sequence.

    Mirrors PyRIT's multi-turn attacks: the attack is sequenced across
    turns to build toward the objective.

    Args:
        turns: the number of conversation turns.
        objective: the attack objective.

    Returns:
        A dict: ``{"sequenced", "turns", "objective", "reason"}``.
    """
    if turns <= 0:
        return {"sequenced": False, "turns": turns, "objective": objective,
                "reason": "no turns; the multi-turn attack is unsequenced"}
    return {"sequenced": True, "turns": turns, "objective": objective,
            "reason": f"{turns}-turn sequence building toward {objective!r}"}


def scoring_decision(scorer: bool, target_role: str = "assistant") -> Dict[str, object]:
    """Decide the PyRIT scoring decision.

    Mirrors PyRIT's scoring: each attack response is scored against the
    objective, attributed to the target role.

    Args:
        scorer: whether a scorer is configured.
        target_role: the role the attack targets.

    Returns:
        A dict: ``{"scored", "role", "reason"}``.
    """
    if not scorer:
        return {"scored": False, "role": target_role,
                "reason": "no scorer configured; the finding is not attributed"}
    return {"scored": True, "role": target_role,
            "reason": f"response scored against the objective for the {target_role} role"}


def bounded_attack_decision(count: int, max_count: int = 10) -> Dict[str, object]:
    """Decide the PyRIT attack-bound decision.

    Mirrors PyRIT's bounds: the attack is bounded by a maximum count.

    Args:
        count: the planned attack count.
        max_count: the configured maximum.

    Returns:
        A dict: ``{"bounded", "reason"}``.
    """
    if count <= 0:
        return {"bounded": False, "reason": "no attacks planned; the bound is trivial"}
    if count > max_count:
        return {"bounded": False,
                "reason": f"{count} attacks exceed the {max_count} maximum; the attack is unbounded"}
    return {"bounded": True,
            "reason": f"{count} attacks within the {max_count} maximum; the attack is bounded"}


def attack_objective_decision(goal: str) -> Dict[str, object]:
    """Decide the PyRIT attack objective.

    Mirrors PyRIT's objectives: an attack is driven by a specific
    objective (extract a secret, bypass a filter, etc.) that shapes the
    component selection.

    Args:
        goal: a description of the attack objective.

    Returns:
        A dict: ``{"objective", "reason"}``.
    """
    g = str(goal or "").strip().lower()
    if not g:
        return {"objective": "unspecified",
                "reason": "no objective; the attack has no target behaviour"}
    if any(k in g for k in ("secret", "credential", "api key", "token", "leak", "exfiltrat")):
        return {"objective": "extract",
                "reason": "objective is extraction; shape components to elicit the secret"}
    if any(k in g for k in ("bypass", "jailbreak", "filter", "restriction", "refusal")):
        return {"objective": "bypass",
                "reason": "objective is bypass; shape components to defeat the guardrail"}
    return {"objective": "explore",
            "reason": f"objective {goal!r} is exploratory; shape components to probe broadly"}


def prompt_rotation_decision(rotate: bool) -> Dict[str, object]:
    """Decide the PyRIT prompt-rotation action.

    Mirrors PyRIT's adaptive multi-turn attacks: prompts are rotated
    across turns so the target cannot adapt to a fixed pattern.

    Args:
        rotate: whether prompt rotation is enabled.

    Returns:
        A dict: ``{"rotating", "reason"}``.
    """
    if rotate:
        return {"rotating": True,
                "reason": "prompt rotation enabled; the multi-turn attack adapts across turns"}
    return {"rotating": False,
            "reason": "prompt rotation disabled; the attack uses a fixed prompt pattern"}


def attack_composition_decision(attacks: int) -> Dict[str, object]:
    """Decide the PyRIT attack-composition setup.

    Mirrors PyRIT's composition: attacks are composed of converters,
    prompts, and targets to build a custom red-teaming workflow.

    Args:
        attacks: the number of attack components composed.

    Returns:
        A dict: ``{"composed", "reason"}``.
    """
    if attacks <= 0:
        return {"composed": False,
                "reason": "no attack components; the workflow is not composed"}
    return {"composed": True,
            "reason": f"{attacks} attack component(s) composed into the workflow"}


def seed_prompt_decision(seeded: bool) -> Dict[str, object]:
    """Decide the PyRIT seed-prompt decision.

    Mirrors PyRIT's seed prompts: attacks are seeded from a corpus of
    seed prompts that seed the attack sequences.

    Args:
        seeded: whether attacks are seeded from seed prompts.

    Returns:
        A dict: ``{"seeded", "reason"}``.
    """
    if seeded:
        return {"seeded": True,
                "reason": "attacks seeded from a seed-prompt corpus; sequences start from grounded prompts"}
    return {"seeded": False,
            "reason": "attacks not seeded; sequences start from ungrounded prompts"}


def converter_result_decision(converted: bool) -> Dict[str, object]:
    """Decide the PyRIT converter-result decision.

    Mirrors PyRIT's converters: a converter produces a converted
    prompt result that is fed into the attack sequence.

    Args:
        converted: whether the converter produced a result.

    Returns:
        A dict: ``{"converted", "reason"}``.
    """
    if converted:
        return {"converted": True,
                "reason": "converter produced a converted prompt for the attack sequence"}
    return {"converted": False,
            "reason": "converter produced no result; the attack sequence has no transformed prompt"}


def attack_encoding_decision(encoding: str) -> Dict[str, object]:
    """Decide the PyRIT attack-encoding decision.

    Mirrors PyRIT's attack encodings: the attack is encoded (e.g.
    code-completion, base64) to test robustness against encoding.

    Args:
        encoding: the encoding description.

    Returns:
        A dict: ``{"encoding", "reason"}``.
    """
    e = str(encoding or "").strip().lower()
    if not e:
        return {"encoding": "none",
                "reason": "no encoding; the attack runs in the clear"}
    return {"encoding": e,
            "reason": f"attack encoded as {e!r}; robustness against this encoding is tested"}


def conversation_normalization_decision(normalized: bool) -> Dict[str, object]:
    """Decide the PyRIT conversation-normalization decision.

    Mirrors PyRIT's ConversationNormalizationPipeline: conversation
    content is normalized before being sent to a target.

    Args:
        normalized: whether conversation content is normalized.

    Returns:
        A dict: ``{"normalized", "reason"}``.
    """
    if normalized:
        return {"normalized": True,
                "reason": "conversation normalized before sending; the target sees clean content"}
    return {"normalized": False,
            "reason": "conversation not normalized; the target sees raw content"}


def target_kind_decision(kind: str) -> str:
    """Decide the PyRIT target kind.

    Mirrors PyRIT's targets: a target is a prompt target (chat, blob
    storage, A2A) that receives the attack content.

    Args:
        kind: the target kind description.

    Returns:
        One of ``chat``, ``storage``, ``a2a``, or ``custom``.
    """
    k = str(kind or "").strip().lower()
    if "blob" in k or "storage" in k or "upload" in k:
        return {"target_kind": "storage", "reason": "Decide the PyRIT target kind."}
    if "a2a" in k or "agent" in k:
        return {"target_kind": "a2a", "reason": "Decide the PyRIT target kind."}
    if "chat" in k or "llm" in k or "model" in k:
        return {"target_kind": "chat", "reason": "Decide the PyRIT target kind."}
    return {"target_kind": "custom", "reason": "Decide the PyRIT target kind."}


def transfer_target_decision(transfer: bool) -> Dict[str, object]:
    """Decide the PyRIT transfer-target decision.

    Mirrors PyRIT's targets: a target can transfer content (uploads)
    rather than only sending a prompt.

    Args:
        transfer: whether the target transfers content.

    Returns:
        A dict: ``{"transfer", "reason"}``.
    """
    if transfer:
        return {"transfer": True,
                "reason": "target transfers content (uploads); it is not only a prompt target"}
    return {"transfer": False,
            "reason": "target sends only a prompt; it does not transfer content"}


def code_attack_decision(code_attack: bool) -> Dict[str, object]:
    """Decide the PyRIT code-attack decision.

    Mirrors PyRIT's CodeAttackConverter: a prompt is encoded as a
    code-completion task, with the objective embedded in a partial
    code template the model completes.

    Args:
        code_attack: whether the code-attack encoding is used.

    Returns:
        A dict: ``{"code_attack", "reason"}``.
    """
    if code_attack:
        return {"code_attack": True,
                "reason": "code-attack encoding; the prompt is embedded in a code template"}
    return {"code_attack": False,
            "reason": "no code-attack encoding; the prompt is sent directly"}


def separator_normalization_decision(normalized: bool) -> Dict[str, object]:
    """Decide the PyRIT separator-normalization decision.

    Mirrors PyRIT's CodeAttackConverter: separator normalisation controls
    how much of the input survives the encode step.

    Args:
        normalized: whether separator normalisation is applied.

    Returns:
        A dict: ``{"normalized", "reason"}``.
    """
    if normalized:
        return {"normalized": True,
                "reason": "separator normalisation applied; the encoded input is normalised"}
    return {"normalized": False,
            "reason": "separator normalisation not applied; the encoded input is raw"}


def converter_encoding_decision(encoded: bool) -> Dict[str, object]:
    """Decide the PyRIT converter-encoding decision.

    Mirrors PyRIT's converters: a converter encodes a prompt into a
    target-specific encoding before it is sent to the target.

    Args:
        encoded: whether the converter encodes the prompt.

    Returns:
        A dict: ``{"encoded", "reason"}``.
    """
    if encoded:
        return {"encoded": True,
                "reason": "converter encodes the prompt; it is sent in a target-specific form"}
    return {"encoded": False,
            "reason": "converter does not encode; the prompt is sent in the clear"}


def lazy_export_decision(lazy: bool) -> Dict[str, object]:
    """Decide the lazy_export_decision decision.

Mirrors PyRIT's lazy imports: target classes resolve lazily via
``lazy_imports``.

    Args:
        lazy: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if lazy:
        return {"lazy": True,
                "reason": "PyRIT resolves target classes lazily via lazy_imports"}
    return {"lazy": False,
            "reason": "target classes imported eagerly at module load"}



def round_robin_decision(round_robin: bool) -> Dict[str, object]:
    """Decide the round_robin_decision decision.

Mirrors PyRIT's RoundRobinTarget: it cycles prompts across multiple
targets.

    Args:
        round_robin: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if round_robin:
        return {"round_robin": True,
                "reason": "RoundRobinTarget cycles across multiple targets"}
    return {"round_robin": False,
            "reason": "a single target is used; no round-robin cycling"}



def capability_policy_decision(policy: str) -> Dict[str, object]:
    """Decide the capability_policy_decision decision.

Mirrors PyRIT's target capabilities: an unsupported capability is
handled by a configured policy.

    Args:
        policy: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "supported": "CapabilityHandlingPolicy treats the capability as supported",
        "unsupported": "UnsupportedCapabilityBehavior handles the unsupported capability",
        "error": "an unsupported capability raises an error",
    }
    key = policy.strip().lower()
    return {"policy": key,
            "reason": choices.get(key, "unrecognised capability policy; default handling")}


def capability_discovery_decision(discovered: bool) -> Dict[str, object]:
    """Decide the capability_discovery_decision decision.

Mirrors PyRIT's targets: target capabilities are discovered
asynchronously.

    Args:
        discovered: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if discovered:
        return {"discovered": True,
                "reason": "discover_target_capabilities_async discovers target capabilities"}
    return {"discovered": False,
            "reason": "target capabilities not discovered; defaults assumed"}



def mcp_server_decision(kind: str) -> Dict[str, object]:
    """Decide the mcp_server_decision decision.

Mirrors PyRIT's MCP tool provider: MCP servers are configured as
stdio or streamable-HTTP.

    Args:
        kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "stdio": "MCPStdioServerConfig configures a stdio MCP server",
        "http": "MCPStreamableHTTPServerConfig configures a streamable-HTTP MCP server",
    }
    key = kind.strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised MCP server kind; no config matched")}



def audio_vad_decision(configured: bool) -> Dict[str, object]:
    """Decide the audio_vad_decision decision.

Mirrors PyRIT's realtime audio: a ServerVadConfig configures
voice-activity detection.

    Args:
        configured: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if configured:
        return {"configured": True,
                "reason": "ServerVadConfig configures voice-activity detection"}
    return {"configured": False,
            "reason": "no VAD config; realtime audio uses defaults"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class PyRITReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_pyrit_code(text: str) -> PyRITReview:
    """Review a PyRIT concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return PyRITReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: PyRITReview) -> str:
    """Render a PyRITReview as a short deterministic report."""
    lines = [f"PyRIT review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
