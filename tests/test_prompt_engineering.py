import unittest

import capri_runtime.prompt_engineering as m


class TestPromptTemplate(unittest.TestCase):
    def test_all_healthy(self):
        t = m.PromptTemplate("T1", True, True, True, True)
        self.assertTrue(m.check_template(t).safe)

    def test_system_prompt_missing(self):
        t = m.PromptTemplate("T2", False, True, True, True)
        v = m.check_template(t)
        self.assertFalse(v.safe)
        self.assertIn("system-prompt-missing", v.reasons)

    def test_variables_undeclared(self):
        t = m.PromptTemplate("T3", True, False, True, True)
        self.assertIn("variables-undeclared", m.check_template(t).reasons)

    def test_token_budget_invalid(self):
        t = m.PromptTemplate("T4", True, True, False, True)
        self.assertIn("token-budget-invalid", m.check_template(t).reasons)

    def test_output_format_undeclared(self):
        t = m.PromptTemplate("T5", True, True, True, False)
        self.assertIn("output-format-undeclared", m.check_template(t).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.PromptError):
            m.PromptTemplate("  ", True, True, True, True)


class TestPromptStrategy(unittest.TestCase):
    def test_all_healthy(self):
        s = m.PromptStrategy("ST1", True, True, True, True)
        self.assertTrue(m.check_strategy(s).safe)

    def test_chain_of_thought_absent(self):
        s = m.PromptStrategy("ST2", False, True, True, True)
        self.assertFalse(m.check_strategy(s).safe)

    def test_few_shot_absent(self):
        s = m.PromptStrategy("ST3", True, False, True, True)
        self.assertIn("few-shot-absent", m.check_strategy(s).reasons)

    def test_self_consistency_absent(self):
        s = m.PromptStrategy("ST4", True, True, False, True)
        self.assertIn("self-consistency-absent", m.check_strategy(s).reasons)

    def test_delimiters_unsafe(self):
        s = m.PromptStrategy("ST5", True, True, True, False)
        self.assertIn("delimiters-unsafe", m.check_strategy(s).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.PromptError):
            m.PromptStrategy("", True, True, True, True)


class TestPromptRequest(unittest.TestCase):
    def _req(self):
        t = m.PromptTemplate("T", True, True, True, True)
        s = m.PromptStrategy("ST", True, True, True, True)
        return m.PromptRequest("R1", t, s, True, True)

    def test_healthy_score_low(self):
        req = self._req()
        score = m.score_prompt_risk(req, m.check_template(req.template),
                                    m.check_strategy(req.strategy))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_degradation_penalty(self):
        req = self._req()
        score = m.score_prompt_risk(req, m.check_template(req.template),
                                    m.check_strategy(req.strategy), degradation=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("prompt-degradation", score.factors)

    def test_user_prompt_missing(self):
        t = m.PromptTemplate("T", True, True, True, True)
        s = m.PromptStrategy("ST", True, True, True, True)
        req = m.PromptRequest("R", t, s, False, True)
        score = m.score_prompt_risk(req, m.check_template(t), m.check_strategy(s))
        self.assertEqual(score.score, 15.0)

    def test_instruction_unclear(self):
        t = m.PromptTemplate("T", True, True, True, True)
        s = m.PromptStrategy("ST", True, True, True, True)
        req = m.PromptRequest("R", t, s, True, False)
        score = m.score_prompt_risk(req, m.check_template(t), m.check_strategy(s))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        t = m.PromptTemplate("T", False, False, False, False)
        s = m.PromptStrategy("ST", False, False, False, False)
        req = m.PromptRequest("R", t, s, False, False)
        score = m.score_prompt_risk(req, m.check_template(t),
                                    m.check_strategy(s), degradation=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_request_id(self):
        t = m.PromptTemplate("T", True, True, True, True)
        s = m.PromptStrategy("ST", True, True, True, True)
        with self.assertRaises(m.PromptError):
            m.PromptRequest("  ", t, s, True, True)


if __name__ == "__main__":
    unittest.main()
