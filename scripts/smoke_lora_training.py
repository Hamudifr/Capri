"""End-to-end CPU smoke test using a randomly initialized local Llama model.

No pretrained weights, external datasets, network downloads, or secrets are used.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace
from tokenizers.processors import TemplateProcessing
from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast

from capri_core.adaptation import authorize_training, hash_local_model_directory
from capri_core.learning import LearningConsent, LearningExample, LearningStore
from capri_core.learning_review import (
    DatasetReview,
    REQUIRED_REVIEW_DIMENSIONS,
    REVIEW_RUBRIC_VERSION,
)
from capri_core.lora_training import run_local_lora_sft


def task_id_for_split(split: str) -> str:
    for index in range(100_000):
        task_id = f"smoke-task-{index}"
        if LearningStore._split(task_id) == split:
            return task_id
    raise RuntimeError(f"unable to find deterministic task ID for {split}")


def main() -> None:
    vocabulary = {
        "[UNK]": 0,
        "[PAD]": 1,
        "[BOS]": 2,
        "[EOS]": 3,
        "Prompt": 4,
        "for": 5,
        "train": 6,
        "validation": 7,
        "test": 8,
        "Verified": 9,
        "completion": 10,
        "from": 11,
        "Capri": 12,
    }
    with tempfile.TemporaryDirectory(prefix="capri-lora-smoke-") as temporary:
        root = Path(temporary)
        store = LearningStore(
            root / "learning.sqlite3",
            consent_verifier=lambda consent: consent.evidence_ref.startswith("smoke://consent/"),
            reviewer_verifier=lambda review: review.attestation_ref.startswith("smoke://review/"),
        )
        store.record_consent(LearningConsent(
            consent_id="smoke-consent",
            scope="curated_training_examples",
            policy_version="learning-consent-v1",
            evidence_ref="smoke://consent/approved",
            granted_at="2026-12-08T10:00:00+00:00",
        ))
        for split in ("train", "validation", "test"):
            store.record(LearningExample(
                example_id=f"smoke-example-{split}",
                task_id=task_id_for_split(split),
                capability="smoke_test",
                prompt=f"Prompt for {split}",
                completion=f"Verified completion from Capri",
                outcome="verified_success",
                evidence_ref=f"smoke://evidence/{split}",
                quality_score=0.99,
                consent=True,
                privacy_reviewed=True,
                sensitive=False,
                consent_id="smoke-consent",
            ))

        dataset_path = root / "dataset.jsonl"
        export = store.export_jsonl(dataset_path, minimum_quality=0.0)
        verified = store.verify_export(export["export_id"], dataset_path)
        reviews = [
            DatasetReview(
                review_id=f"smoke-review-{reviewer}",
                export_id=export["export_id"],
                artifact_sha256=verified["artifact_sha256"],
                reviewer_id=reviewer,
                rubric_version=REVIEW_RUBRIC_VERSION,
                reviewed_at="2026-12-08T10:01:00+00:00",
                decision="approve",
                dimension_results={
                    dimension: "pass" for dimension in REQUIRED_REVIEW_DIMENSIONS
                },
                attestation_ref=f"smoke://review/{reviewer}",
                evidence_refs=(f"smoke://evidence-review/{reviewer}",),
            )
            for reviewer in ("reviewer-a", "reviewer-b")
        ]
        store.record_dataset_reviews(export["export_id"], dataset_path, reviews)

        model_path = root / "tiny-random-llama"
        model_path.mkdir()
        tokenizer = Tokenizer(WordLevel(vocabulary, unk_token="[UNK]"))
        tokenizer.pre_tokenizer = Whitespace()
        tokenizer.post_processor = TemplateProcessing(
            single="[BOS] $A",
            pair="[BOS] $A [BOS] $B",
            special_tokens=[("[BOS]", vocabulary["[BOS]"])],
        )
        fast_tokenizer = PreTrainedTokenizerFast(
            tokenizer_object=tokenizer,
            unk_token="[UNK]",
            pad_token="[PAD]",
            bos_token="[BOS]",
            eos_token="[EOS]",
        )
        fast_tokenizer.save_pretrained(model_path)
        config = LlamaConfig(
            vocab_size=len(vocabulary),
            hidden_size=32,
            intermediate_size=64,
            num_hidden_layers=1,
            num_attention_heads=4,
            num_key_value_heads=2,
            max_position_embeddings=64,
            pad_token_id=vocabulary["[PAD]"],
            bos_token_id=vocabulary["[BOS]"],
            eos_token_id=vocabulary["[EOS]"],
            attention_dropout=0.0,
        )
        LlamaForCausalLM(config).save_pretrained(model_path, safe_serialization=True)

        authorization = authorize_training(
            store,
            export["export_id"],
            dataset_path,
            model_path=model_path,
            model_id="smoke/tiny-random-llama",
            license_id="test-only",
            license_verifier=lambda model_id, license_id, path, digest: (
                model_id == "smoke/tiny-random-llama"
                and license_id == "test-only"
                and Path(path) == model_path
                and len(digest) == 64
            ),
            training_authorizer=lambda request: "smoke-host-approval",
            min_examples_per_split=1,
            min_task_groups_per_split=1,
        )
        base_hash_before = hash_local_model_directory(model_path)
        result = run_local_lora_sft(
            store,
            dataset_path,
            authorization,
            model_path=model_path,
            output_dir=root / "adapter-output",
            epochs=1,
            batch_size=1,
            gradient_accumulation_steps=1,
            learning_rate=0.001,
            max_length=32,
            lora_rank=2,
            lora_alpha=4,
            lora_dropout=0.0,
            seed=7,
            device="cpu",
        )
        base_hash_after = hash_local_model_directory(model_path)
        manifest = json.loads(
            (root / "adapter-output" / "capri_training_run.json").read_text(encoding="utf-8")
        )
        assert result["trained"] is True
        assert result["optimizer_steps"] > 0
        assert result["train_examples"] == 1
        assert result["validation_examples"] == 1
        assert result["test_partition_exposed"] is False
        assert base_hash_before == base_hash_after == authorization.model_artifact_sha256
        assert manifest["test_partition_exposed"] is False
        assert manifest["training_partition"] == "train"
        assert manifest["evaluation_partition"] == "validation"
        assert (root / "adapter-output" / "adapter_config.json").is_file()
        assert (root / "adapter-output" / "adapter_model.safetensors").is_file()
        print(json.dumps({
            "status": "passed",
            "optimizer_steps": result["optimizer_steps"],
            "train_examples": result["train_examples"],
            "validation_examples": result["validation_examples"],
            "base_model_unchanged": True,
            "adapter_saved": True,
            "test_partition_exposed": False,
        }, sort_keys=True))


if __name__ == "__main__":
    main()
