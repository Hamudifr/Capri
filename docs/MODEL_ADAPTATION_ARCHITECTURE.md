# Model Adaptation Architecture for Capri

**Status:** Proposed architecture / research spike. No trainer, model weights, dataset, or serving integration is implemented by this document.

**Decision:** Build a provider-neutral adaptation boundary around the existing Learning Engine. The first experiment should be supervised fine-tuning with a LoRA/QLoRA adapter on a small, licensed open-weight instruct model. Keep direct weight editing and Weight-Space Programming research-only until a reproducible baseline exists.

## 1. Scope and hard boundaries

Capri cannot modify the parameters of hosted GPT, Claude, Gemini, or another provider model unless that provider explicitly exposes a supported fine-tuning or model-editing API and the host has authorized access. This project instead targets open-weight checkpoints that can be loaded in a controlled training environment.

Notion is a knowledge and continuity plane. GitHub is source/configuration/version control. Neither is itself a training runtime. A separate compatible compute environment must load the model and execute training.

The existing runtime remains provider-neutral and standard-library-only. Training frameworks are optional development dependencies and must not become mandatory runtime dependencies.

## 2. Existing foundations

The current Learning Engine already provides:
- Explicit consent provenance and revocation.
- Human privacy-review and sensitive-content gates.
- Verified-success filtering for positive SFT exports.
- Quality thresholds, deterministic task-level splits and duplicate handling.
- Hash-tagged exports, manifests, artifact registry and export verification.
- Backup and integrity checks.

Important gaps remain: the host must integrate real consent capture/authentication; the learning store is not automatically wired to task outcomes; no preference-pair schema, trainer, model registry, or serving adapter exists. A privacy-review boolean is an operator attestation, not a PII detector.

Do not bypass these controls or silently ingest conversations, Notion pages, tool logs, credentials, personal secrets, health data, or financial account information.

## 3. Proposed package boundaries

Keep these concerns separate:

- `capri_core.learning`: model-independent examples, consent, dataset eligibility, exports and provenance.
- `capri_training` (proposed optional package): trainer interfaces, configuration validation, dataset loading, training orchestration and adapter artifact creation. Import training frameworks lazily.
- `capri_runtime`: host-controlled model/adapter selection and inference integration. Never give the model authority to select or promote its own adapter.
- `capri_evaluation`: frozen benchmark execution, comparisons, safety regression checks and evidence.
- Notion: human-readable research, decisions, dataset/model experiment summaries and links to immutable GitHub artifacts.

Avoid moving PyTorch, Transformers, PEFT, TRL or CUDA dependencies into the core runtime.

## 4. Model-independent artifact contracts

Every training run should have a machine-readable manifest containing at least:

- Schema version and stable run ID.
- Base model repository/name and immutable revision or content hash.
- Model license and its review status.
- Tokenizer identity/revision.
- Adaptation method and trainer name/version.
- Dataset export ID, dataset hash, schema version, split counts and consent dependencies.
- Training code commit, dependency lock/environment, hardware/runtime details.
- Seed, hyperparameters, precision/quantization configuration and sequence limits.
- Output adapter/checkpoint file hashes.
- Evaluation suite/version, baseline and candidate metrics, run IDs and evidence.
- Status: candidate, rejected, approved, superseded or revoked.
- Parent artifact and rollback target.

A manifest is metadata, not proof of quality or authorization. Verify the dataset against the authoritative Learning Engine registry before training. Verify model and adapter hashes before loading.

## 5. Data contracts to add before training

### Supervised examples

Continue using the existing LearningExample and verified-success export contract. Ensure the trainer consumes only verified, eligible training split rows. Validation and test splits must never be used for gradient updates.

### Preference pairs

Add a separate immutable preference record rather than overloading the existing single-completion record. Minimum fields:

- pair ID, task ID, capability
- prompt, chosen response, rejected response
- evidence reference and adjudication source
- quality/adjudication status
- consent ID and policy version
- privacy-review status and sensitive classification
- schema version and stable content hash

Both responses must be reviewed, non-sensitive, and tied to the same task/context. Preference data must not be generated from arbitrary model self-ratings. Revocation must invalidate every derived dataset and adapter that depends on the revoked consent.

### Split integrity

Split by task or conversation group, not individual rows, to prevent near-duplicate leakage. Preserve a frozen external holdout that is not available to the trainer or hyperparameter search. Record exact IDs/hashes and deterministic split seeds.

## 6. First experiment: SFT with LoRA/QLoRA

Choose a small open-weight instruct model only after checking:
- license and permitted use;
- architecture/tokenizer support in the chosen PEFT stack;
- memory requirements and context length;
- quantization compatibility;
- availability of an actually free GPU session;
- whether the model can be served in the target runtime.

Recommended first stack: Transformers + PEFT + TRL, with QLoRA only where hardware and architecture support are verified. Unsloth, Axolotl and LLaMA-Factory are alternatives, not simultaneous dependencies. Select one stack and pin versions.

Keep the first capability narrow: reliable structured response or tool-proposal formatting under a fixed schema. Do not claim general reasoning improvement from a narrow benchmark.

Training must write to a new candidate artifact directory and must never overwrite the base checkpoint or an approved adapter.

## 7. Evaluation and release gates

Run the untouched base model and candidate adapter against the same frozen tasks, prompts, tool stubs, inference settings and seeds. Record:
- task success and exact schema validity;
- factual/evidence discipline;
- tool-selection precision and authorization violations;
- prompt-injection and adversarial robustness;
- refusal correctness and privacy leakage checks;
- latency, peak memory and token usage.

Acceptance requires a repeatable improvement on held-out tasks, no critical security/authorization regressions, no material general-task regression, verified provenance, and a reproducible training/evaluation manifest.

A model or adapter cannot approve itself. Promotion is a host-side action with an explicit version pointer and a known rollback target. Rejected candidates remain quarantined for analysis, not loaded in production.

## 8. Advanced methods: research queue

1. **DPO / ORPO / KTO:** only after trustworthy chosen/rejected preference pairs exist.
2. **Distillation:** student model learns from a licensed teacher; measure capability retention and safety.
3. **Continued pretraining:** domain adaptation on a curated corpus; keep factual updates in Notion/RAG unless there is a measured reason to encode them in weights.
4. **Full fine-tuning / RL (PPO, GRPO):** defer until data volume, reward validity, compute and safety controls justify the cost and complexity.
5. **Direct knowledge editing (ROME, MEMIT, AlphaEdit, MEND, EasyEdit):** compare against the Neural Knowledge Network/RAG baseline. Test locality, generalization, sequential edits and reversibility.
6. **Weight-Space Programming:** reproduce as a separate research experiment. Include inference-configuration controls, random-direction controls, untouched baselines and held-out tasks. Do not interpret one targeted pathology repair as general intelligence gain.
7. **Model merging / task arithmetic:** only between compatible architectures/tokenizers and independently validated adapters.
8. **Activation steering / representation engineering:** inference-time activation changes, not persistent weight updates; maintain separate taxonomy.

Never use weight editing, steering or fine-tuning to remove safety controls, evade provider safeguards, or alter host authorization.

## 9. Resource policy

No paid GPU, subscription, API, hosted endpoint, or infrastructure may be started without explicit user approval. Free notebook GPU availability is opportunistic, not guaranteed. Before training, perform a dry run and report actual accelerator, VRAM, quota/session limit, estimated duration and storage requirements. Android/Termux is suitable for curation and orchestration, not assumed to be suitable for multi-billion-parameter training.

If no free accelerator is available, continue with tests, schema work and reproducible CPU-only tiny-model experiments; do not imply that a production-sized model was trained.

## 10. Implementation sequence

1. Verify current Learning Engine and evaluation APIs on the target branch.
2. Add preference-pair and dataset-manifest contracts with offline tests.
3. Add a verified dataset loader that checks the authoritative export registry and rejects validation/test rows for training.
4. Add optional trainer interface and configuration validation, without importing heavyweight dependencies in core.
5. Add a tiny synthetic smoke test that does not download a model or call external APIs.
6. Inventory compatible open-weight models and free compute; select only after license/hardware verification.
7. Run one small LoRA/QLoRA experiment, record immutable artifacts and compare with baseline.
8. Add an adapter registry and host-controlled loading only after evaluation gates pass.
9. Research advanced editing methods separately.

## 11. Definition of done for the first milestone

- No mandatory new runtime dependencies.
- Dataset provenance, consent and revocation checks remain enforced.
- Task-level train/validation/test isolation is tested.
- Trainer cannot read holdout rows for gradient updates.
- Model/adapter artifacts are immutable and hash-verified.
- No automatic training, promotion, deployment or self-modification.
- Offline tests pass; live training is reported separately from contract-test success.
- A candidate model demonstrates measured held-out improvement without critical safety regression.

## 12. Current execution status

This document defines the architecture only. It does not claim that preference-pair support, a trainer, an adapter registry, a model download, weight changes, or model serving have been implemented. Those are subsequent milestones requiring code, tests, and verified compute.
