import dataclasses

import pytest

from capri_runtime.pytorch_patterns import (
    AREA_DEVICE, AREA_REPRO, AREA_MODEL, AREA_TRAINING,
    AREA_DATA, AREA_CHECKPOINT, AREA_PERF,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    PytorchReview, review_pytorch_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 7
        assert set(PATTERN_AREAS) == {
            AREA_DEVICE, AREA_REPRO, AREA_MODEL, AREA_TRAINING,
            AREA_DATA, AREA_CHECKPOINT, AREA_PERF,
        }

    def test_device(self):
        assert classify_pattern_area("device device-agnostic cuda cpu to(device) device placement") == AREA_DEVICE

    def test_repro(self):
        assert classify_pattern_area("reproducib seed manual_seed deterministic cudnn random seed") == AREA_REPRO

    def test_model(self):
        assert classify_pattern_area("model architecture nn.module model structure weight init forward module") == AREA_MODEL

    def test_training(self):
        assert classify_pattern_area("training loop train optimizer criterion backward gradient clip eval loop") == AREA_TRAINING

    def test_data(self):
        assert classify_pattern_area("data pipeline dataset dataloader collate transform num_workers pin_memory") == AREA_DATA

    def test_checkpoint(self):
        assert classify_pattern_area("checkpoint state_dict save load checkpoint torch.save") == AREA_CHECKPOINT

    def test_perf(self):
        assert classify_pattern_area("performance optimization mixed precision amp gradient checkpointing torch.compile autocast") == AREA_PERF

    def test_default_model(self):
        assert classify_pattern_area("some unrelated topic") == AREA_MODEL


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_device_idiom(self):
        assert "device" in select_idiom(AREA_DEVICE)

    def test_checkpoint_idiom(self):
        assert "state_dict" in select_idiom(AREA_CHECKPOINT)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_MODEL]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "hardcoded_device", "missing_eval_mode", "inplace_ops_break_autograd",
            "moving_model_in_loop", "item_before_backward", "saving_entire_model",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            'device = torch.device("cuda" if torch.cuda.is_available() else "cpu")\n'
            'model = MyModel().to(device)\n'
            'model.eval()\n'
            'with torch.no_grad():\n'
            '  output = model(val_data)\n'
            'loss = criterion(output, target)\n'
            'loss.backward()\n'
            'print(loss.item())\n'
            'torch.save(model.state_dict(), "model.pt")\n'
        )
        assert detect_anti_pattern(code) == []

    def test_hardcoded_device(self):
        code = 'model = MyModel().cuda()\ndata = data.cuda()'
        assert "hardcoded_device" in detect_anti_pattern(code)

    def test_device_agnostic_not_flagged(self):
        code = 'device = torch.device("cuda" if torch.cuda.is_available() else "cpu")\nmodel = MyModel().to(device)'
        assert "hardcoded_device" not in detect_anti_pattern(code)

    def test_missing_eval_mode(self):
        code = 'with torch.no_grad():\n  output = model(val_data)'
        assert "missing_eval_mode" in detect_anti_pattern(code)

    def test_eval_mode_not_flagged(self):
        code = 'model.eval()\nwith torch.no_grad():\n  output = model(val_data)'
        assert "missing_eval_mode" not in detect_anti_pattern(code)

    def test_inplace_ops_break_autograd(self):
        code = 'x = F.relu(x, inplace=True)\nx += residual'
        assert "inplace_ops_break_autograd" in detect_anti_pattern(code)

    def test_out_of_place_not_flagged(self):
        code = 'x = F.relu(x)\nx = x + residual'
        assert "inplace_ops_break_autograd" not in detect_anti_pattern(code)

    def test_moving_model_in_loop(self):
        code = 'for data, target in dataloader:\n  model = model.cuda()'
        assert "moving_model_in_loop" in detect_anti_pattern(code)

    def test_move_before_loop_not_flagged(self):
        code = 'model = model.to(device)\nfor data, target in dataloader:\n  data, target = data.to(device), target.to(device)'
        assert "moving_model_in_loop" not in detect_anti_pattern(code)

    def test_item_before_backward(self):
        code = 'loss = criterion(output, target).item()\nloss.backward()'
        assert "item_before_backward" in detect_anti_pattern(code)

    def test_item_after_backward_not_flagged(self):
        code = 'loss = criterion(output, target)\nloss.backward()\nprint(loss.item())'
        assert "item_before_backward" not in detect_anti_pattern(code)

    def test_saving_entire_model(self):
        code = 'torch.save(model, "model.pt")'
        assert "saving_entire_model" in detect_anti_pattern(code)

    def test_state_dict_not_flagged(self):
        code = 'torch.save(model.state_dict(), "model.pt")'
        assert "saving_entire_model" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            'model = MyModel().cuda()\n'
            'for data, target in dataloader:\n'
            '  model = model.cuda()\n'
            '  loss = criterion(output, target).item()\n'
            '  loss.backward()\n'
            'torch.save(model, "model.pt")\n'
        )
        review = review_pytorch_code(code)
        assert "hardcoded_device" in review.anti_patterns
        assert "moving_model_in_loop" in review.anti_patterns
        assert "item_before_backward" in review.anti_patterns
        assert "saving_entire_model" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            'device = torch.device("cuda" if torch.cuda.is_available() else "cpu")\n'
            'model = MyModel().to(device)\n'
        )
        review = review_pytorch_code(code)
        assert review.area == AREA_DEVICE
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_pytorch_code("model = MyModel()")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_pytorch_code("data pipeline dataset dataloader collate transform num_workers pin_memory")
        assert review.area == AREA_DATA
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = PytorchReview(
            area=AREA_PERF,
            anti_patterns=("inplace_ops_break_autograd",),
            idiom="Optimize with mixed precision, gradient checkpointing, and torch.compile",
        )
        text = format_review(review)
        assert "PyTorch Pattern Review" in text
        assert "performance" in text
        assert "inplace_ops_break_autograd" in text
        assert "torch.compile" in text

    def test_format_review_no_anti_patterns(self):
        review = PytorchReview(area=AREA_REPRO, anti_patterns=(), idiom="Set all seeds and deterministic backends for reproducibility")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_pytorch_patterns_device_management_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_device_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_device_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_reproducibility_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_reproducibility_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_reproducibility_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_model_architecture_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_model_architecture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_model_architecture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_training_loop_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_training_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_training_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_data_pipeline_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_data_pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_data_pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_checkpointing_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_checkpointing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_checkpointing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_performance_optimization_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_performance_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_performance_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_anti_hardcoded_device_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_anti_hardcoded_device_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_anti_hardcoded_device_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_anti_missing_eval_mode_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_anti_missing_eval_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_anti_missing_eval_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_anti_inplace_ops_break_autograd_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_anti_inplace_ops_break_autograd_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_anti_inplace_ops_break_autograd_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_anti_moving_model_in_loop_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_anti_moving_model_in_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_anti_moving_model_in_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_anti_item_before_backward_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_anti_item_before_backward_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_anti_item_before_backward_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_pytorch_patterns_anti_saving_entire_model_decision():
    import capri_runtime.pytorch_patterns as m
    r1 = m.pytorch_patterns_anti_saving_entire_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.pytorch_patterns_anti_saving_entire_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
