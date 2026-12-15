"""PyTorch Patterns patterns core (S722).

Deterministic, stdlib-only model of ECC's `pytorch-patterns` skill: PyTorch deep learning patterns for device handling, reproducibility, model architecture, training loops, data pipelines, and performance optimization The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (hardcoded_device, no_seed_control, eval_mode_missing, inplace_autograd, item_before_backward, full_model_save);
* ``PyTorchPatternsReview`` / ``review_pytorch_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_DEVICE", "AREA_REPRO", "AREA_ARCH", "AREA_LOOP", "AREA_DATA", "AREA_PERF",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PyTorchPatternsReview", "review_pytorch_patterns_code", "format_review",
"pytorch_patterns_patterns_device_handling_decision", "pytorch_patterns_patterns_reproducibility_decision", "pytorch_patterns_patterns_model_architecture_decision", "pytorch_patterns_patterns_training_loop_decision", "pytorch_patterns_patterns_data_pipeline_decision", "pytorch_patterns_patterns_performance_optimization_decision", "pytorch_patterns_patterns_anti_hardcoded_device_decision", "pytorch_patterns_patterns_anti_no_seed_control_decision", "pytorch_patterns_patterns_anti_eval_mode_missing_decision", "pytorch_patterns_patterns_anti_inplace_autograd_decision", "pytorch_patterns_patterns_anti_item_before_backward_decision", "pytorch_patterns_patterns_anti_full_model_save_decision", ]

AREA_DEVICE = "device_handling"
AREA_REPRO = "reproducibility"
AREA_ARCH = "model_architecture"
AREA_LOOP = "training_loop"
AREA_DATA = "data_pipeline"
AREA_PERF = "performance_optimization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DEVICE: 'Device handling: device-agnostic code, to(device), and no hardcoded CUDA',
    AREA_REPRO: 'Reproducibility: seed setting, deterministic backends, and checkpoint state',
    AREA_ARCH: 'Model architecture: clean nn.Module structure, weight initialization, and shape tracking',
    AREA_LOOP: 'Training loop: train and eval modes, zero_grad, gradient clipping, and AMP',
    AREA_DATA: 'Data pipeline: Dataset and DataLoader configuration, collate functions, and workers',
    AREA_PERF: 'Performance optimization: mixed precision, gradient checkpointing, and torch.compile',
}

IDIOMS: Dict[str, str] = {
    AREA_DEVICE: 'Write device-agnostic code and move model and data to the device once',
    AREA_REPRO: 'Set all random seeds and deterministic backends before training',
    AREA_ARCH: 'Structure nn.Module with initialized weights and documented tensor shapes',
    AREA_LOOP: 'Set train and eval modes use zero_grad with set_to_none and clip gradients',
    AREA_DATA: 'Configure DataLoader with workers pin_memory and persistent_workers',
    AREA_PERF: 'Use mixed precision gradient checkpointing and torch.compile for speed',
}

ANTI_PATTERNS: Dict[str, str] = {
    'hardcoded_device': 'Hardcoded CUDA device calls',
    'no_seed_control': 'No seed or reproducibility control',
    'eval_mode_missing': 'Validation in train mode',
    'inplace_autograd': 'In-place ops breaking autograd',
    'item_before_backward': '.item() called before backward',
    'full_model_save': 'Saving entire model instead of state_dict',
}

def _check_hardcoded_device(code: str) -> bool:
    if not re.search(r"model\ or\ data\ moved\ to\ cuda\ with\ hardcoded\ device\ calls", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodel\ and\ data\ moved\ with\ device\ agnostic\ placement\b", code, re.IGNORECASE)

def _check_no_seed_control(code: str) -> bool:
    if not re.search(r"training\ run\ without\ seed\ or\ reproducibility\ setup", code, re.IGNORECASE):
        return False
    return not re.search(r"\btraining\ run\ with\ full\ seed\ and\ reproducibility\ setup\b", code, re.IGNORECASE)

def _check_eval_mode_missing(code: str) -> bool:
    if not re.search(r"validation\ executed\ in\ train\ mode\ without\ eval\ mode", code, re.IGNORECASE):
        return False
    return not re.search(r"\bvalidation\ executed\ in\ eval\ mode\b", code, re.IGNORECASE)

def _check_inplace_autograd(code: str) -> bool:
    if not re.search(r"in-place\ operations\ applied\ that\ break\ the\ autograd\ graph", code, re.IGNORECASE):
        return False
    return not re.search(r"\bout-of-place\ operations\ used\ to\ preserve\ the\ autograd\ graph\b", code, re.IGNORECASE)

def _check_item_before_backward(code: str) -> bool:
    if not re.search(r"item\ called\ on\ the\ loss\ before\ the\ backward\ pass", code, re.IGNORECASE):
        return False
    return not re.search(r"\bitem\ called\ on\ the\ loss\ only\ after\ the\ backward\ pass\b", code, re.IGNORECASE)

def _check_full_model_save(code: str) -> bool:
    if not re.search(r"entire\ model\ saved\ instead\ of\ the\ state\ dict", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstate\ dict\ saved\ instead\ of\ the\ entire\ model\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'hardcoded_device': _check_hardcoded_device,
    'no_seed_control': _check_no_seed_control,
    'eval_mode_missing': _check_eval_mode_missing,
    'inplace_autograd': _check_inplace_autograd,
    'item_before_backward': _check_item_before_backward,
    'full_model_save': _check_full_model_save
}

_CLASSIFY_SIGNALS = {
    AREA_DEVICE: ['device handling', 'device agnostic', 'device placement'],
    AREA_REPRO: ['reproducibility', 'random seeds', 'deterministic backends'],
    AREA_ARCH: ['model architecture', 'module structure', 'weight initialization'],
    AREA_LOOP: ['training loop', 'train eval modes', 'gradient clipping'],
    AREA_DATA: ['data pipeline', 'dataloader options', 'collate functions'],
    AREA_PERF: ['performance optimization', 'mixed precision', 'gradient checkpointing'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_DEVICE, AREA_REPRO, AREA_ARCH, AREA_LOOP, AREA_DATA, AREA_PERF):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_DEVICE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DEVICE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def pytorch_patterns_patterns_device_handling_decision(ok: bool) -> dict:
    """Decide the device_handling decision.

    Grounded in the pytorch_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"device_handling": bool, "reason": str}``.
    """
    if ok:
        return {"device_handling": True, "reason": "Write device-agnostic code and move model and data to the device once"}
    return {"device_handling": False, "reason": "the device_handling idiom is not satisfied"}
def pytorch_patterns_patterns_reproducibility_decision(ok: bool) -> dict:
    """Decide the reproducibility decision.

    Grounded in the pytorch_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reproducibility": bool, "reason": str}``.
    """
    if ok:
        return {"reproducibility": True, "reason": "Set all random seeds and deterministic backends before training"}
    return {"reproducibility": False, "reason": "the reproducibility idiom is not satisfied"}
def pytorch_patterns_patterns_model_architecture_decision(ok: bool) -> dict:
    """Decide the model_architecture decision.

    Grounded in the pytorch_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_architecture": bool, "reason": str}``.
    """
    if ok:
        return {"model_architecture": True, "reason": "Structure nn.Module with initialized weights and documented tensor shapes"}
    return {"model_architecture": False, "reason": "the model_architecture idiom is not satisfied"}
def pytorch_patterns_patterns_training_loop_decision(ok: bool) -> dict:
    """Decide the training_loop decision.

    Grounded in the pytorch_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"training_loop": bool, "reason": str}``.
    """
    if ok:
        return {"training_loop": True, "reason": "Set train and eval modes use zero_grad with set_to_none and clip gradients"}
    return {"training_loop": False, "reason": "the training_loop idiom is not satisfied"}
def pytorch_patterns_patterns_data_pipeline_decision(ok: bool) -> dict:
    """Decide the data_pipeline decision.

    Grounded in the pytorch_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_pipeline": bool, "reason": str}``.
    """
    if ok:
        return {"data_pipeline": True, "reason": "Configure DataLoader with workers pin_memory and persistent_workers"}
    return {"data_pipeline": False, "reason": "the data_pipeline idiom is not satisfied"}
def pytorch_patterns_patterns_performance_optimization_decision(ok: bool) -> dict:
    """Decide the performance_optimization decision.

    Grounded in the pytorch_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"performance_optimization": True, "reason": "Use mixed precision gradient checkpointing and torch.compile for speed"}
    return {"performance_optimization": False, "reason": "the performance_optimization idiom is not satisfied"}
def pytorch_patterns_patterns_anti_hardcoded_device_decision(clean: bool) -> dict:
    """Decide the pytorch_patterns_patterns anti-hardcoded_device decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hardcoded CUDA device calls"}
    return {"clean": False, "reason": "anti-pattern present: Hardcoded CUDA device calls"}
def pytorch_patterns_patterns_anti_no_seed_control_decision(clean: bool) -> dict:
    """Decide the pytorch_patterns_patterns anti-no_seed_control decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No seed or reproducibility control"}
    return {"clean": False, "reason": "anti-pattern present: No seed or reproducibility control"}
def pytorch_patterns_patterns_anti_eval_mode_missing_decision(clean: bool) -> dict:
    """Decide the pytorch_patterns_patterns anti-eval_mode_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Validation in train mode"}
    return {"clean": False, "reason": "anti-pattern present: Validation in train mode"}
def pytorch_patterns_patterns_anti_inplace_autograd_decision(clean: bool) -> dict:
    """Decide the pytorch_patterns_patterns anti-inplace_autograd decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: In-place ops breaking autograd"}
    return {"clean": False, "reason": "anti-pattern present: In-place ops breaking autograd"}
def pytorch_patterns_patterns_anti_item_before_backward_decision(clean: bool) -> dict:
    """Decide the pytorch_patterns_patterns anti-item_before_backward decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: .item() called before backward"}
    return {"clean": False, "reason": "anti-pattern present: .item() called before backward"}
def pytorch_patterns_patterns_anti_full_model_save_decision(clean: bool) -> dict:
    """Decide the pytorch_patterns_patterns anti-full_model_save decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Saving entire model instead of state_dict"}
    return {"clean": False, "reason": "anti-pattern present: Saving entire model instead of state_dict"}


@dataclass(frozen=True)
class PyTorchPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_pytorch_patterns_code(code: str) -> PyTorchPatternsReview:
    area = classify_pattern_area(code)
    return PyTorchPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PyTorchPatternsReview) -> str:
    lines = ["# PyTorch Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
