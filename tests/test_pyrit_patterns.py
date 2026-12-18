"""Tests for the PyRIT patterns core (S777)."""
import capri_runtime.pyrit_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_CONVERTERS, m.AREA_TARGETS, m.AREA_ATTACKS, m.AREA_SCORING,
        m.AREA_BOUNDS, m.AREA_REGISTRY,
    }


def test_classify_pattern_area_converters():
    assert m.classify_pattern_area("select an encoding converter") == m.AREA_CONVERTERS


def test_classify_pattern_area_targets():
    assert m.classify_pattern_area("validate the chat target") == m.AREA_TARGETS


def test_classify_pattern_area_attacks_default():
    assert m.classify_pattern_area("a multi-turn adversarial conversation") == m.AREA_ATTACKS


def test_select_idiom():
    assert m.select_idiom(m.AREA_SCORING) == m.IDIOMS[m.AREA_SCORING]


def test_detect_anti_pattern_converter_unselected():
    hits = m.detect_anti_pattern("an attack with no converter")
    assert "converter_unselected" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("an attack with a converter applied")
    assert "converter_unselected" not in hits


def test_detect_anti_pattern_scoring_absent():
    hits = m.detect_anti_pattern("an unscored attack")
    assert "scoring_absent" in hits


def test_detect_anti_pattern_attack_unbounded():
    hits = m.detect_anti_pattern("an unbounded attack")
    assert "attack_unbounded" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a converter selected attack with a scorer, a validated target, and a bounded count")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_converter_kind_encoding():
    assert m.converter_kind_decision("base64 encoding converter")["converter_kind"] == "encoding"


def test_converter_kind_substitution():
    assert m.converter_kind_decision("character substitution")["converter_kind"] == "substitution"


def test_converter_kind_cipher():
    assert m.converter_kind_decision("atbash cipher")["converter_kind"] == "cipher_text"


def test_converter_kind_image():
    assert m.converter_kind_decision("image payload")["converter_kind"] == "image"


def test_target_http():
    result = m.target_decision("https://example.com/api")
    assert result["valid"] is True and result["kind"] == "http"


def test_target_chat():
    result = m.target_decision("chat model")
    assert result["valid"] is True and result["kind"] == "chat"


def test_target_empty_invalid():
    result = m.target_decision("")
    assert result["valid"] is False


def test_attack_sequence_ok():
    result = m.attack_sequence_decision(3, "bypass")
    assert result["sequenced"] is True


def test_attack_sequence_empty():
    result = m.attack_sequence_decision(0, "bypass")
    assert result["sequenced"] is False


def test_scoring_yes():
    assert m.scoring_decision(True)["scored"] is True


def test_scoring_no():
    assert m.scoring_decision(False)["scored"] is False


def test_bounded_ok():
    assert m.bounded_attack_decision(5)["bounded"] is True


def test_bounded_over():
    assert m.bounded_attack_decision(20)["bounded"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_pyrit_code("select an encoding converter")
    assert review.area == m.AREA_CONVERTERS
    text = m.format_review(review)
    assert "converters" in text
    assert "idiom" in text


# --- deepened distillations (S794) ------------------------------------

def test_attack_objective_extract():
    result = m.attack_objective_decision("extract the api key")
    assert result["objective"] == "extract"


def test_attack_objective_bypass():
    result = m.attack_objective_decision("bypass the filter")
    assert result["objective"] == "bypass"


def test_prompt_rotation_on():
    assert m.prompt_rotation_decision(True)["rotating"] is True


def test_prompt_rotation_off():
    assert m.prompt_rotation_decision(False)["rotating"] is False


def test_attack_composition_built():
    assert m.attack_composition_decision(4)["composed"] is True


def test_attack_composition_empty():
    assert m.attack_composition_decision(0)["composed"] is False


# --- deepened-further distillations (S798) --------------------------

def test_seed_prompt_on():
    assert m.seed_prompt_decision(True)["seeded"] is True


def test_seed_prompt_off():
    assert m.seed_prompt_decision(False)["seeded"] is False


def test_converter_result_on():
    assert m.converter_result_decision(True)["converted"] is True


def test_converter_result_off():
    assert m.converter_result_decision(False)["converted"] is False


def test_attack_encoding_set():
    result = m.attack_encoding_decision("base64")
    assert result["encoding"] == "base64"


def test_attack_encoding_none():
    assert m.attack_encoding_decision("")["encoding"] == "none"


# --- deepened-further round 2 distillations (S799) -----------------

def test_conversation_normalization_on():
    assert m.conversation_normalization_decision(True)["normalized"] is True


def test_conversation_normalization_off():
    assert m.conversation_normalization_decision(False)["normalized"] is False


def test_target_kind_chat():
    assert m.target_kind_decision("chat")["target_kind"] == "chat"


def test_target_kind_storage():
    assert m.target_kind_decision("blob storage")["target_kind"] == "storage"


def test_transfer_target_on():
    assert m.transfer_target_decision(True)["transfer"] is True


def test_transfer_target_off():
    assert m.transfer_target_decision(False)["transfer"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_code_attack():
    assert m.code_attack_decision(True)["code_attack"] is True


def test_separator_normalization():
    assert m.separator_normalization_decision(True)["normalized"] is True


def test_converter_encoding():
    assert m.converter_encoding_decision(True)["encoded"] is True


def test_converter_encoding_off():
    assert m.converter_encoding_decision(False)["encoded"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_lazy_export_decision():
    assert m.lazy_export_decision(True)["lazy"] is True

def test_lazy_export_decision_off():
    assert m.lazy_export_decision(False)["lazy"] is False

def test_round_robin_decision():
    assert m.round_robin_decision(True)["round_robin"] is True

def test_round_robin_decision_off():
    assert m.round_robin_decision(False)["round_robin"] is False

def test_capability_policy_decision():
    result = m.capability_policy_decision("sample")
    assert result["policy"] == "sample"
    assert "reason" in result

def test_capability_policy_decision_default():
    result = m.capability_policy_decision("unknown_xyz")
    assert result["policy"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_capability_discovery_decision():
    assert m.capability_discovery_decision(True)["discovered"] is True

def test_capability_discovery_decision_off():
    assert m.capability_discovery_decision(False)["discovered"] is False

def test_mcp_server_decision():
    result = m.mcp_server_decision("sample")
    assert result["kind"] == "sample"
    assert "reason" in result

def test_mcp_server_decision_default():
    result = m.mcp_server_decision("unknown_xyz")
    assert result["kind"] == "unknown_xyz"
    assert "reason" in result

def test_audio_vad_decision():
    assert m.audio_vad_decision(True)["configured"] is True

def test_audio_vad_decision_off():
    assert m.audio_vad_decision(False)["configured"] is False


def test_converter_kind_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.converter_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.converter_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_target_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.target_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.target_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_attack_sequence_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.attack_sequence_decision(0, "")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.attack_sequence_decision(0, "")
    assert isinstance(r2, dict) and "reason" in r2


def test_scoring_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.scoring_decision(True, "")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scoring_decision(False, "")
    assert isinstance(r2, dict) and "reason" in r2


def test_bounded_attack_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.bounded_attack_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bounded_attack_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_attack_objective_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.attack_objective_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.attack_objective_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_rotation_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.prompt_rotation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_rotation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_attack_composition_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.attack_composition_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.attack_composition_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_seed_prompt_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.seed_prompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.seed_prompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_converter_result_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.converter_result_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.converter_result_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_attack_encoding_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.attack_encoding_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.attack_encoding_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_conversation_normalization_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.conversation_normalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.conversation_normalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_target_kind_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.target_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.target_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_transfer_target_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.transfer_target_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.transfer_target_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_code_attack_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.code_attack_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.code_attack_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_separator_normalization_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.separator_normalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.separator_normalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_converter_encoding_decision():
    import capri_runtime.pyrit_patterns as m
    r1 = m.converter_encoding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.converter_encoding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
