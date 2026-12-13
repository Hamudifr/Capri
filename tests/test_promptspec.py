"""Tests for the deterministic PromptSpec compiler."""
import unittest

from capri_core.promptspec import (
    CompilerProfile,
    Entity,
    PromptSpec,
    Relation,
    Reference,
    Requirement,
    compile_prompt,
    prompt_spec_from_dict,
    validate,
)


class PromptSpecValidationTests(unittest.TestCase):
    def test_detects_missing_owner(self):
        issues = validate(PromptSpec(requirements=(
            Requirement("r1", "red jacket", owner="missing"),
        )))
        self.assertIn("unknown_requirement_owner", {item.code for item in issues})

    def test_detects_direction_without_frame(self):
        spec = PromptSpec(
            entities=(Entity("a", "A"), Entity("b", "B")),
            relations=(Relation("rel", "left_of", "a", "b"),),
        )
        issues = validate(spec)
        self.assertIn("missing_coordinate_frame", {item.code for item in issues})

    def test_detects_crop_contradiction(self):
        spec = PromptSpec(
            requirements=(
                Requirement("feet", "Show both feet", requires_visible=("feet",)),
            ),
            crop_excludes=("feet",),
        )
        issues = validate(spec)
        self.assertIn("required_detail_outside_crop", {item.code for item in issues})

    def test_detects_dangling_relation(self):
        spec = PromptSpec(relations=(Relation("r", "touching", "a", "b"),))
        self.assertIn("dangling_relation", {item.code for item in validate(spec)})

    def test_hybrid_must_be_explicit(self):
        spec = PromptSpec(style_modes=("PBR", "cel shading"))
        self.assertIn("ambiguous_style_mix", {item.code for item in validate(spec)})
        accepted = PromptSpec(
            style_modes=("PBR", "cel shading"),
            allow_hybrid_style=True,
        )
        self.assertNotIn("ambiguous_style_mix", {item.code for item in validate(accepted)})

    def test_strict_compile_rejects_errors(self):
        with self.assertRaises(ValueError):
            compile_prompt(PromptSpec(requirements=(
                Requirement("r", "attribute", owner="absent"),
            )))

    def test_non_strict_compile_keeps_diagnostics(self):
        result = compile_prompt(
            PromptSpec(requirements=(Requirement("r", "detail", owner="absent"),)),
            strict=False,
        )
        self.assertTrue(result.issues)
        self.assertIn("detail", result.text)

    def test_priority_order_is_stable(self):
        spec = PromptSpec(requirements=(
            Requirement("z", "optional", priority="P3"),
            Requirement("b", "identity", priority="P0"),
            Requirement("a", "pose", priority="P1"),
        ))
        result = compile_prompt(spec)
        self.assertEqual(result.requirement_order, ("b", "a", "z"))

    def test_global_priority_precedes_section_order(self):
        spec = PromptSpec(requirements=(
            Requirement("low", "optional style", priority="P3", category="style"),
            Requirement("critical", "preserve identity", priority="P0", category="identity"),
        ))
        output = compile_prompt(spec).text
        self.assertLess(output.index("critical"), output.index("low"))

    def test_entity_attributes_are_immutable(self):
        entity = Entity("e", "Mira", {"hair": "violet"})
        with self.assertRaises(TypeError):
            entity.attributes["hair"] = "blue"

    def test_attributes_are_bound_to_named_entity(self):
        spec = PromptSpec(entities=(
            Entity("e1", "Mira", {"hair": "violet", "coat": "black"}),
            Entity("e2", "Noah", {"hair": "white"}),
        ))
        output = compile_prompt(spec).text
        self.assertIn("Mira [entity e1] — coat: black; hair: violet", output)
        self.assertIn("Noah [entity e2] — hair: white", output)

    def test_dict_loader_normalizes_sequence_fields(self):
        spec = prompt_spec_from_dict({
            "entities": [{"id": "a", "name": "A"}],
            "requirements": [{
                "id": "r", "text": "show face", "requires_visible": ["face"],
            }],
            "crop_includes": ["head"],
        })
        self.assertEqual(spec.requirements[0].requires_visible, ("face",))
        self.assertEqual(spec.crop_includes, ("head",))

    def test_profile_is_labeled_and_not_claimed_as_model_fact(self):
        profile = CompilerProfile(name="local-test", evidence_status="assumed")
        result = compile_prompt(PromptSpec(), profile)
        self.assertEqual(result.profile_name, "local-test")
        self.assertEqual(result.profile_evidence_status, "assumed")

    def test_spec_normalizes_mutable_input_collections(self):
        entities = [Entity("a", "A")]
        spec = PromptSpec(entities=entities)
        entities.append(Entity("b", "B"))
        self.assertEqual(tuple(item.id for item in spec.entities), ("a",))


    def test_reference_ids_are_checked_for_duplicates(self):
        spec = PromptSpec(references=(
            Reference("ref", "identity"),
            Reference("ref", "pose"),
        ))
        self.assertIn("duplicate_reference_id", {item.code for item in validate(spec)})

    def test_requirement_visibility_input_is_immutable(self):
        visible = ["face", "hands"]
        requirement = Requirement("r", "show face and hands", requires_visible=visible)
        visible.append("feet")
        self.assertEqual(requirement.requires_visible, ("face", "hands"))

    def test_string_is_not_accepted_as_a_sequence_field(self):
        with self.assertRaises(TypeError):
            PromptSpec(style_modes="cel shading")

    def test_non_string_entity_attributes_are_rejected(self):
        with self.assertRaises(TypeError):
            Entity("e", "Mira", {"age": 20})

    def test_dict_loader_rejects_string_boolean_coercion(self):
        with self.assertRaises(TypeError):
            prompt_spec_from_dict({"allow_hybrid_style": "false"})

    def test_dict_loader_rejects_text_for_sequence_fields(self):
        with self.assertRaises(ValueError):
            prompt_spec_from_dict({"style_modes": "cel shading"})

    def test_compiler_profile_rejects_unknown_sections(self):
        with self.assertRaises(ValueError):
            CompilerProfile(section_order=("identity", "made_up"))

    def test_compiler_profile_normalizes_mutable_order(self):
        order = ["identity", "composition"]
        profile = CompilerProfile(section_order=order)
        order.append("lighting")
        self.assertEqual(profile.section_order, ("identity", "composition"))

    def test_prompt_spec_rejects_wrong_record_types(self):
        with self.assertRaises(TypeError):
            PromptSpec(entities=("not-an-entity",))

    def test_empty_requirement_identifier_is_reported(self):
        issues = validate(PromptSpec(requirements=(Requirement("", "show face"),)))
        self.assertIn("empty_requirement_id", {item.code for item in issues})


if __name__ == "__main__":
    unittest.main()
