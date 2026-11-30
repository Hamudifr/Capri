import unittest

import capri_runtime.finetuning_engineering as m


class TestFinetuneConfig(unittest.TestCase):
    def test_all_healthy(self):
        c = m.FineTuningConfig("C1", True, True, True, True)
        self.assertTrue(m.check_config(c).safe)

    def test_method_invalid(self):
        c = m.FineTuningConfig("C2", False, True, True, True)
        v = m.check_config(c)
        self.assertFalse(v.safe)
        self.assertIn("method-invalid", v.reasons)

    def test_learning_rate_invalid(self):
        c = m.FineTuningConfig("C3", True, False, True, True)
        self.assertIn("learning-rate-invalid", m.check_config(c).reasons)

    def test_epochs_nonpositive(self):
        c = m.FineTuningConfig("C4", True, True, False, True)
        self.assertIn("epochs-nonpositive", m.check_config(c).reasons)

    def test_regularization_unset(self):
        c = m.FineTuningConfig("C5", True, True, True, False)
        self.assertIn("regularization-unset", m.check_config(c).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.FinetuneError):
            m.FineTuningConfig("  ", True, True, True, True)


class TestFinetuneDataset(unittest.TestCase):
    def test_all_healthy(self):
        d = m.TrainingDataset("D1", True, True, True, True)
        self.assertTrue(m.check_dataset(d).safe)

    def test_samples_missing(self):
        d = m.TrainingDataset("D2", False, True, True, True)
        self.assertFalse(m.check_dataset(d).safe)

    def test_labels_imbalanced(self):
        d = m.TrainingDataset("D3", True, False, True, True)
        self.assertIn("labels-imbalanced", m.check_dataset(d).reasons)

    def test_leakage_unchecked(self):
        d = m.TrainingDataset("D4", True, True, False, True)
        self.assertIn("leakage-unchecked", m.check_dataset(d).reasons)

    def test_quality_unverified(self):
        d = m.TrainingDataset("D5", True, True, True, False)
        self.assertIn("quality-unverified", m.check_dataset(d).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.FinetuneError):
            m.TrainingDataset("", True, True, True, True)


class TestFinetuneOperation(unittest.TestCase):
    def _op(self):
        c = m.FineTuningConfig("C", True, True, True, True)
        d = m.TrainingDataset("D", True, True, True, True)
        return m.FinetuneOperation("O1", c, d, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_finetune_risk(op, m.check_config(op.config),
                                      m.check_dataset(op.dataset))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_alignment_failure_penalty(self):
        op = self._op()
        score = m.score_finetune_risk(op, m.check_config(op.config),
                                      m.check_dataset(op.dataset), alignment_failure=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("alignment-failure", score.factors)

    def test_alignment_procedure_unset(self):
        c = m.FineTuningConfig("C", True, True, True, True)
        d = m.TrainingDataset("D", True, True, True, True)
        op = m.FinetuneOperation("O", c, d, False, True)
        score = m.score_finetune_risk(op, m.check_config(c), m.check_dataset(d))
        self.assertEqual(score.score, 15.0)

    def test_checkpointing_disabled(self):
        c = m.FineTuningConfig("C", True, True, True, True)
        d = m.TrainingDataset("D", True, True, True, True)
        op = m.FinetuneOperation("O", c, d, True, False)
        score = m.score_finetune_risk(op, m.check_config(c), m.check_dataset(d))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        c = m.FineTuningConfig("C", False, False, False, False)
        d = m.TrainingDataset("D", False, False, False, False)
        op = m.FinetuneOperation("O", c, d, False, False)
        score = m.score_finetune_risk(op, m.check_config(c), m.check_dataset(d),
                                      alignment_failure=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        c = m.FineTuningConfig("C", True, True, True, True)
        d = m.TrainingDataset("D", True, True, True, True)
        with self.assertRaises(m.FinetuneError):
            m.FinetuneOperation("  ", c, d, True, True)


if __name__ == "__main__":
    unittest.main()
