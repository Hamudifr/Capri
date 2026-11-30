import unittest

from capri_runtime.knowledge_engineering import (
    KnowledgeBase, KnowledgeEngineeringError, KnowledgeOperation,
    OntologySpec, check_knowledge_base, check_ontology, score_knowledge_risk,
)


def _ontology(**over):
    base = dict(ontology_id="ont-1", classes_defined=True,
                relations_defined=True, constraints_defined=True,
                versioned=True)
    base.update(over)
    return OntologySpec(**base)


def _base(**over):
    base = dict(base_id="kb-1", entries_curated=True, entities_resolved=True,
                freshness_verified=True, retrieval_indexed=True)
    base.update(over)
    return KnowledgeBase(**base)


def _op(ontology, base, **over):
    base_dict = dict(operation_id="op-1", ontology=ontology, base=base,
                     consistency_checked=True, provenance_tracked=True)
    base_dict.update(over)
    return KnowledgeOperation(**base_dict)


class TestS235KnowledgeEngineering(unittest.TestCase):

    def test_check_ontology_pass(self):
        self.assertTrue(check_ontology(_ontology()).safe)

    def test_check_ontology_fail_classes(self):
        v = check_ontology(_ontology(classes_defined=False))
        self.assertFalse(v.safe)
        self.assertIn("classes-undefined", v.reasons)

    def test_check_ontology_fail_relations(self):
        v = check_ontology(_ontology(relations_defined=False))
        self.assertIn("relations-undefined", v.reasons)

    def test_check_ontology_fail_constraints(self):
        v = check_ontology(_ontology(constraints_defined=False))
        self.assertIn("constraints-undefined", v.reasons)

    def test_check_ontology_fail_version(self):
        v = check_ontology(_ontology(versioned=False))
        self.assertIn("ontology-unversioned", v.reasons)

    def test_check_knowledge_base_pass(self):
        self.assertTrue(check_knowledge_base(_base()).safe)

    def test_check_knowledge_base_fail_curated(self):
        v = check_knowledge_base(_base(entries_curated=False))
        self.assertFalse(v.safe)
        self.assertIn("entries-uncurated", v.reasons)

    def test_check_knowledge_base_fail_resolved(self):
        v = check_knowledge_base(_base(entities_resolved=False))
        self.assertIn("entities-unresolved", v.reasons)

    def test_check_knowledge_base_fail_freshness(self):
        v = check_knowledge_base(_base(freshness_verified=False))
        self.assertIn("freshness-unverified", v.reasons)

    def test_check_knowledge_base_fail_indexed(self):
        v = check_knowledge_base(_base(retrieval_indexed=False))
        self.assertIn("retrieval-unindexed", v.reasons)

    def test_score_low_clean(self):
        risk = score_knowledge_risk(_op(_ontology(), _base()),
                                    check_ontology(_ontology()),
                                    check_knowledge_base(_base()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_inconsistency_critical(self):
        risk = score_knowledge_risk(_op(_ontology(), _base()),
                                    check_ontology(_ontology()),
                                    check_knowledge_base(_base()),
                                    inconsistent=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("knowledge-inconsistency", risk.factors)

    def test_score_ontology_reason_weight(self):
        v = check_ontology(_ontology(versioned=False))
        risk = score_knowledge_risk(_op(_ontology(versioned=False), _base()),
                                    v, check_knowledge_base(_base()))
        self.assertIn("ontology-unversioned", risk.factors)

    def test_score_base_reason_weight(self):
        v = check_knowledge_base(_base(entities_resolved=False))
        risk = score_knowledge_risk(_op(_ontology(), _base(entities_resolved=False)),
                                    check_ontology(_ontology()), v)
        self.assertIn("entities-unresolved", risk.factors)

    def test_score_consistency_unchecked(self):
        risk = score_knowledge_risk(_op(_ontology(), _base(), consistency_checked=False),
                                    check_ontology(_ontology()),
                                    check_knowledge_base(_base()))
        self.assertIn("consistency-unchecked", risk.factors)

    def test_score_provenance_untracked(self):
        risk = score_knowledge_risk(_op(_ontology(), _base(), provenance_tracked=False),
                                    check_ontology(_ontology()),
                                    check_knowledge_base(_base()))
        self.assertIn("provenance-untracked", risk.factors)

    def test_score_capped(self):
        risk = score_knowledge_risk(
            _op(_ontology(classes_defined=False, relations_defined=False,
                          constraints_defined=False, versioned=False),
                _base(entries_curated=False, entities_resolved=False,
                      freshness_verified=False, retrieval_indexed=False),
                consistency_checked=False, provenance_tracked=False),
            check_ontology(_ontology(classes_defined=False, relations_defined=False,
                                     constraints_defined=False, versioned=False)),
            check_knowledge_base(_base(entries_curated=False, entities_resolved=False,
                                       freshness_verified=False,
                                       retrieval_indexed=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_ontology_id(self):
        with self.assertRaises(KnowledgeEngineeringError):
            OntologySpec(ontology_id="", classes_defined=True,
                         relations_defined=True, constraints_defined=True,
                         versioned=True)


if __name__ == "__main__":
    unittest.main()
