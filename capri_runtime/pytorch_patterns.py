"""PyTorch deep learning patterns core (S418).

Deterministic, stdlib-only model of ECC's `pytorch-patterns` skill:
PyTorch deep learning patterns and best practices for building robust,
efficient, and reproducible training pipelines, model architectures,
and data loading. The skill ships Python examples; the adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (hardcoded device, missing eval mode, in-place ops
  breaking autograd, moving the model inside the training loop,
  `.item()` before backward, saving the entire model);
* ``PytorchReview`` / ``review_pytorch_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The PyTorch runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DEVICE", "AREA_REPRO", "AREA_MODEL", "AREA_TRAINING",
    "AREA_DATA", "AREA_CHECKPOINT", "AREA_PERF",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PytorchReview", "review_pytorch_code", "format_review",
]

AREA_DEVICE = "device_management"
AREA_REPRO = "reproducibility"
AREA_MODEL = "model_architecture"
AREA_TRAINING = "training_loop"
AREA_DATA = "data_pipeline"
AREA_CHECKPOINT = "checkpointing"
AREA_PERF = "performance_optimization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DEVICE: "device-agnostic code, .to(device), cuda/cpu placement",
    AREA_REPRO: "seeds, manual_seed, deterministic backends",
    AREA_MODEL: "nn.Module structure, weight initialization, forward shape",
    AREA_TRAINING: "train/eval loops, optimizer, criterion, gradient clipping",
    AREA_DATA: "Dataset, DataLoader, collate_fn, transforms",
    AREA_CHECKPOINT: "save/load checkpoints, state_dict",
    AREA_PERF: "mixed precision, gradient checkpointing, torch.compile",
}

IDIOMS: Dict[str, str] = {
    AREA_DEVICE: "Write device-agnostic code with torch.device and .to(device)",
    AREA_REPRO: "Set all seeds and deterministic backends for reproducibility",
    AREA_MODEL: "Structure nn.Module cleanly with explicit weight initialization",
    AREA_TRAINING: "Use model.train()/eval(), zero_grad(set_to_none=True), and gradient clipping",
    AREA_DATA: "Build Datasets and DataLoaders with num_workers, pin_memory, and collate_fn",
    AREA_CHECKPOINT: "Save and load full state_dict checkpoints with weights_only=True",
    AREA_PERF: "Optimize with mixed precision, gradient checkpointing, and torch.compile",
}


def _hardcoded_device(code: str) -> bool:
    return bool(re.search(r"\.cuda\s*\(\s*\)|\.to\s*\(\s*['\"]cuda", code)) and not bool(
        re.search(r"torch\.device|is_available|\.to\s*\(\s*device\b", code)
    )


def _missing_eval_mode(code: str) -> bool:
    return bool(re.search(r"torch\.no_grad", code)) and bool(
        re.search(r"val|eval|inference|test", code, re.IGNORECASE)
    ) and not bool(re.search(r"\.eval\s*\(\s*\)", code))


def _inplace_ops_break_autograd(code: str) -> bool:
    return bool(re.search(r"inplace\s*=\s*True|x\s*\+=\s*residual|x\s*\*=\s*", code))


def _moving_model_in_loop(code: str) -> bool:
    # The anti-pattern: moving the model to GPU inside the training loop.
    return bool(re.search(r"for\s+[^:]+?in\s+dataloader", code, re.IGNORECASE)) and bool(
        re.search(r"model\s*=\s*model\.cuda\s*\(", code)
    )


def _item_before_backward(code: str) -> bool:
    # loss assigned via .item() (detaching from the graph) before a backward call.
    has_item_loss = bool(re.search(r"loss\s*=\s*[^=\n]*\.item\s*\(", code))
    has_backward = bool(re.search(r"\.backward\s*\(", code))
    return has_item_loss and has_backward


def _saving_entire_model(code: str) -> bool:
    return bool(re.search(r"torch\.save\s*\(\s*model\s*,", code)) and not bool(
        re.search(r"state_dict", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "hardcoded_device": "hardcoded .cuda() instead of device-agnostic .to(device)",
    "missing_eval_mode": "validation without model.eval() (dropout/BN active)",
    "inplace_ops_break_autograd": "in-place operations that can break the autograd graph",
    "moving_model_in_loop": "moving the model to device inside the training loop",
    "item_before_backward": "calling .item() on the loss before backward",
    "saving_entire_model": "torch.save(model, ...) instead of saving state_dict",
}
_ANTI_CHECKS = {
    "hardcoded_device": _hardcoded_device,
    "missing_eval_mode": _missing_eval_mode,
    "inplace_ops_break_autograd": _inplace_ops_break_autograd,
    "moving_model_in_loop": _moving_model_in_loop,
    "item_before_backward": _item_before_backward,
    "saving_entire_model": _saving_entire_model,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a PyTorch pattern area.

    Matches keyword signals; defaults to model_architecture for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_DEVICE: ("device", "device-agnostic", "cuda", "cpu", "to(device)", "device placement"),
        AREA_REPRO: ("reproducib", "seed", "manual_seed", "deterministic", "cudnn", "random seed"),
        AREA_MODEL: ("model architecture", "nn.module", "model structure", "weight init", "forward", "module"),
        AREA_TRAINING: ("training loop", "train", "optimizer", "criterion", "backward", "gradient clip", "eval loop"),
        AREA_DATA: ("data pipeline", "dataset", "dataloader", "collate", "transform", "num_workers", "pin_memory"),
        AREA_CHECKPOINT: ("state_dict", "torch.save", "save checkpoint", "load checkpoint", "checkpoint file"),
        AREA_PERF: ("performance optimization", "mixed precision", "amp", "gradient checkpointing", "torch.compile", "autocast"),
    }
    for area in (AREA_DEVICE, AREA_REPRO, AREA_MODEL, AREA_TRAINING,
                 AREA_DATA, AREA_CHECKPOINT, AREA_PERF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODEL


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_MODEL])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented PyTorch anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class PytorchReview:
    """A deterministic PyTorch code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_pytorch_code(code: str) -> PytorchReview:
    """Review PyTorch code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return PytorchReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PytorchReview) -> str:
    """Render the PyTorch code review report."""
    lines = ["# PyTorch Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
