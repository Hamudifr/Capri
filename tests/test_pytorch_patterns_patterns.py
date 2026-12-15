"""Tests for pytorch_patterns_patterns."""

import pytest

from capri_runtime import pytorch_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DEVICE, m.AREA_REPRO, m.AREA_ARCH,
        m.AREA_LOOP, m.AREA_DATA, m.AREA_PERF,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DEVICE", "AREA_REPRO", "AREA_ARCH",
        "AREA_LOOP", "AREA_DATA", "AREA_PERF",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Device handling moves models with device agnostic placement once.') == m.AREA_DEVICE
    assert m.classify_pattern_area('Reproducibility sets random seeds and deterministic backends before training.') == m.AREA_REPRO
    assert m.classify_pattern_area('Model architecture structures modules with weight initialization and shapes.') == m.AREA_ARCH
    assert m.classify_pattern_area('Training loop sets train eval modes and clips gradients.') == m.AREA_LOOP
    assert m.classify_pattern_area('Data pipeline configures dataloader options and collate functions.') == m.AREA_DATA
    assert m.classify_pattern_area('Performance optimization applies mixed precision and gradient checkpointing.') == m.AREA_PERF


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DEVICE) == m.IDIOMS[m.AREA_DEVICE]
    assert m.select_idiom(m.AREA_REPRO) == m.IDIOMS[m.AREA_REPRO]
    assert m.select_idiom(m.AREA_ARCH) == m.IDIOMS[m.AREA_ARCH]
    assert m.select_idiom(m.AREA_LOOP) == m.IDIOMS[m.AREA_LOOP]
    assert m.select_idiom(m.AREA_DATA) == m.IDIOMS[m.AREA_DATA]
    assert m.select_idiom(m.AREA_PERF) == m.IDIOMS[m.AREA_PERF]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('model or data moved to cuda with hardcoded device calls', ['hardcoded_device'])),
        (('training run without seed or reproducibility setup', ['no_seed_control'])),
        (('validation executed in train mode without eval mode', ['eval_mode_missing'])),
        (('in-place operations applied that break the autograd graph', ['inplace_autograd'])),
        (('item called on the loss before the backward pass', ['item_before_backward'])),
        (('entire model saved instead of the state dict', ['full_model_save'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Write device-agnostic code and move model and data to the device once; Set all random seeds and deterministic backends before training; Structure nn.Module with initialized weights and documented tensor shapes; Set train and eval modes use zero_grad with set_to_none and clip gradients; Configure DataLoader with workers pin_memory and persistent_workers; Use mixed precision gradient checkpointing and torch.compile for speed') == []


def test_review_is_frozen_dataclass():
    review = m.review_pytorch_patterns_code('Write device-agnostic code and move model and data to the device once; Set all random seeds and deterministic backends before training; Structure nn.Module with initialized weights and documented tensor shapes; Set train and eval modes use zero_grad with set_to_none and clip gradients; Configure DataLoader with workers pin_memory and persistent_workers; Use mixed precision gradient checkpointing and torch.compile for speed')
    assert review.area == m.classify_pattern_area('Write device-agnostic code and move model and data to the device once; Set all random seeds and deterministic backends before training; Structure nn.Module with initialized weights and documented tensor shapes; Set train and eval modes use zero_grad with set_to_none and clip gradients; Configure DataLoader with workers pin_memory and persistent_workers; Use mixed precision gradient checkpointing and torch.compile for speed')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_pytorch_patterns_code('Write device-agnostic code and move model and data to the device once; Set all random seeds and deterministic backends before training; Structure nn.Module with initialized weights and documented tensor shapes; Set train and eval modes use zero_grad with set_to_none and clip gradients; Configure DataLoader with workers pin_memory and persistent_workers; Use mixed precision gradient checkpointing and torch.compile for speed')
    out = m.format_review(review)
    assert "# PyTorch Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['model or data moved to cuda with hardcoded device calls', 'training run without seed or reproducibility setup', 'validation executed in train mode without eval mode', 'in-place operations applied that break the autograd graph', 'item called on the loss before the backward pass', 'entire model saved instead of the state dict'])
    review = m.review_pytorch_patterns_code(code)
    assert set(review.anti_patterns) == {'eval_mode_missing', 'no_seed_control', 'item_before_backward', 'hardcoded_device', 'inplace_autograd', 'full_model_save'}


def test_pytorch_patterns_patterns_device_handling_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_device_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_device_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_reproducibility_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_reproducibility_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_reproducibility_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_model_architecture_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_model_architecture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_model_architecture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_training_loop_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_training_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_training_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_data_pipeline_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_data_pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_data_pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_performance_optimization_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_performance_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_performance_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_anti_hardcoded_device_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_anti_hardcoded_device_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_anti_hardcoded_device_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_anti_no_seed_control_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_anti_no_seed_control_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_anti_no_seed_control_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_anti_eval_mode_missing_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_anti_eval_mode_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_anti_eval_mode_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_anti_inplace_autograd_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_anti_inplace_autograd_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_anti_inplace_autograd_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_anti_item_before_backward_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_anti_item_before_backward_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_anti_item_before_backward_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_patterns_anti_full_model_save_decision():
    import capri_runtime.pytorch_patterns_patterns as m
    r1 = m.pytorch_patterns_patterns_anti_full_model_save_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_patterns_anti_full_model_save_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
