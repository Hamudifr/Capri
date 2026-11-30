import unittest

from capri_runtime.speech_engineering import (
    SpeechConfig, SpeechEngineeringError, SpeechOperation, SpeechRun,
    check_config, check_run, score_speech_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", acoustic_model_selected=True,
                speech_tokenization_set=True, synthesis_configured=True,
                recognition_configured=True)
    base.update(over)
    return SpeechConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, quality_verified=True,
                intelligibility_checked=True, latency_verified=True)
    base.update(over)
    return SpeechRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, voice_consistency_checked=True,
                robustness_checked=True)
    base.update(over)
    return SpeechOperation(**base)


class TestS250Speech(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_acoustic(self):
        v = check_config(_config(acoustic_model_selected=False))
        self.assertFalse(v.safe)
        self.assertIn("acoustic-model-unselected", v.reasons)

    def test_check_config_fail_tokenization(self):
        v = check_config(_config(speech_tokenization_set=False))
        self.assertIn("tokenization-unset", v.reasons)

    def test_check_config_fail_synthesis(self):
        v = check_config(_config(synthesis_configured=False))
        self.assertIn("synthesis-unconfigured", v.reasons)

    def test_check_config_fail_recognition(self):
        v = check_config(_config(recognition_configured=False))
        self.assertIn("recognition-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_quality(self):
        v = check_run(_run(_config(), quality_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("quality-unverified", v.reasons)

    def test_check_run_fail_intelligibility(self):
        v = check_run(_run(_config(), intelligibility_checked=False))
        self.assertIn("intelligibility-unchecked", v.reasons)

    def test_check_run_fail_latency(self):
        v = check_run(_run(_config(), latency_verified=False))
        self.assertIn("latency-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_speech_risk(_op(_run(_config())),
                                 check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_degradation_critical(self):
        risk = score_speech_risk(_op(_run(_config())),
                                 check_config(_config()), check_run(_run(_config())),
                                 degradation=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("speech-degradation", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(recognition_configured=False))
        risk = score_speech_risk(_op(_run(_config(recognition_configured=False))),
                                 v, check_run(_run(_config())))
        self.assertIn("recognition-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), latency_verified=False))
        risk = score_speech_risk(_op(_run(_config(), latency_verified=False)),
                                 check_config(_config()), v)
        self.assertIn("latency-unverified", risk.factors)

    def test_score_voice_consistency_unchecked(self):
        risk = score_speech_risk(_op(_run(_config()), voice_consistency_checked=False),
                                 check_config(_config()), check_run(_run(_config())))
        self.assertIn("voice-consistency-unchecked", risk.factors)

    def test_score_robustness_unchecked(self):
        risk = score_speech_risk(_op(_run(_config()), robustness_checked=False),
                                 check_config(_config()), check_run(_run(_config())))
        self.assertIn("robustness-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_speech_risk(
            _op(_run(_config(acoustic_model_selected=False, speech_tokenization_set=False,
                            synthesis_configured=False, recognition_configured=False),
                    quality_verified=False, intelligibility_checked=False,
                    latency_verified=False),
                voice_consistency_checked=False, robustness_checked=False),
            check_config(_config(acoustic_model_selected=False,
                                 speech_tokenization_set=False,
                                 synthesis_configured=False,
                                 recognition_configured=False)),
            check_run(_run(_config(acoustic_model_selected=False,
                                   speech_tokenization_set=False,
                                   synthesis_configured=False,
                                   recognition_configured=False),
                           quality_verified=False, intelligibility_checked=False,
                           latency_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(SpeechEngineeringError):
            SpeechConfig(config_id="", acoustic_model_selected=True,
                         speech_tokenization_set=True, synthesis_configured=True,
                         recognition_configured=True)


if __name__ == "__main__":
    unittest.main()
