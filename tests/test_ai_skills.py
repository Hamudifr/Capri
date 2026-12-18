import unittest

from capri_runtime.ai_skills import (
    AiSkillsError, SkillAcquisition, SkillDefinition, SkillLibrary,
    check_skill, check_library, score_skills_risk,
)


def _skill(**over):
    base = dict(skill_id="sk-1", capability_specified=True,
                inputs_documented=True, outputs_documented=True,
                safety_assessed=True)
    base.update(over)
    return SkillDefinition(**base)


def _library(**over):
    base = dict(library_id="lib-1", skills_catalogued=True,
                composition_supported=True, retrieval_verified=True,
                version_controlled=True)
    base.update(over)
    return SkillLibrary(**base)


def _acq(skill, library, **over):
    base = dict(acquisition_id="aq-1", skill=skill, library=library,
                practice_verified=True, composition_tested=True)
    base.update(over)
    return SkillAcquisition(**base)


class TestS226AiSkills(unittest.TestCase):

    def test_check_skill_pass(self):
        self.assertTrue(check_skill(_skill()).safe)

    def test_check_skill_fail_capability(self):
        v = check_skill(_skill(capability_specified=False))
        self.assertFalse(v.safe)
        self.assertIn("capability-unspecified", v.reasons)

    def test_check_skill_fail_inputs(self):
        v = check_skill(_skill(inputs_documented=False))
        self.assertIn("inputs-undocumented", v.reasons)

    def test_check_skill_fail_outputs(self):
        v = check_skill(_skill(outputs_documented=False))
        self.assertIn("outputs-undocumented", v.reasons)

    def test_check_skill_fail_safety(self):
        v = check_skill(_skill(safety_assessed=False))
        self.assertIn("safety-unassessed", v.reasons)

    def test_check_library_pass(self):
        self.assertTrue(check_library(_library()).safe)

    def test_check_library_fail_catalogued(self):
        v = check_library(_library(skills_catalogued=False))
        self.assertFalse(v.safe)
        self.assertIn("skills-uncatalogued", v.reasons)

    def test_check_library_fail_composition(self):
        v = check_library(_library(composition_supported=False))
        self.assertIn("composition-unsupported", v.reasons)

    def test_check_library_fail_retrieval(self):
        v = check_library(_library(retrieval_verified=False))
        self.assertIn("retrieval-unverified", v.reasons)

    def test_check_library_fail_version(self):
        v = check_library(_library(version_controlled=False))
        self.assertIn("version-uncontrolled", v.reasons)

    def test_score_low_clean(self):
        risk = score_skills_risk(_acq(_skill(), _library()),
                                 check_skill(_skill()), check_library(_library()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_degradation_critical(self):
        risk = score_skills_risk(_acq(_skill(), _library()),
                                 check_skill(_skill()), check_library(_library()),
                                 degradation=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("skill-degradation", risk.factors)

    def test_score_skill_reason_weight(self):
        v = check_skill(_skill(safety_assessed=False))
        risk = score_skills_risk(_acq(_skill(safety_assessed=False), _library()),
                                 v, check_library(_library()))
        self.assertIn("safety-unassessed", risk.factors)

    def test_score_library_reason_weight(self):
        v = check_library(_library(composition_supported=False))
        risk = score_skills_risk(_acq(_skill(), _library(composition_supported=False)),
                                 check_skill(_skill()), v)
        self.assertIn("composition-unsupported", risk.factors)

    def test_score_practice_unverified(self):
        risk = score_skills_risk(_acq(_skill(), _library(), practice_verified=False),
                                 check_skill(_skill()), check_library(_library()))
        self.assertIn("practice-unverified", risk.factors)

    def test_score_composition_untested(self):
        risk = score_skills_risk(_acq(_skill(), _library(), composition_tested=False),
                                 check_skill(_skill()), check_library(_library()))
        self.assertIn("composition-untested", risk.factors)

    def test_score_capped(self):
        risk = score_skills_risk(
            _acq(_skill(capability_specified=False, inputs_documented=False,
                        outputs_documented=False, safety_assessed=False),
                _library(skills_catalogued=False, composition_supported=False,
                         retrieval_verified=False, version_controlled=False),
                practice_verified=False, composition_tested=False),
            check_skill(_skill(capability_specified=False, inputs_documented=False,
                               outputs_documented=False, safety_assessed=False)),
            check_library(_library(skills_catalogued=False,
                                   composition_supported=False,
                                   retrieval_verified=False,
                                   version_controlled=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_skill_id(self):
        with self.assertRaises(AiSkillsError):
            SkillDefinition(skill_id="", capability_specified=True,
                            inputs_documented=True, outputs_documented=True,
                            safety_assessed=True)


if __name__ == "__main__":
    unittest.main()
