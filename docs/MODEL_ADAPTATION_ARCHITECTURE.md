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


## 13. Current-main implementation readiness review — 2026-12-06

This review was performed against the current default-branch `capri_core/learning.py`, `tests/test_learning.py`, `docs/LEARNING_ENGINE_V1.md` and `pyproject.toml`. It supersedes assumptions based only on older Learning Engine snapshots.

### Verified current contracts and constraints

- `LearningConsent` currently accepts exactly one scope: `curated_training_examples`. The trusted host verifier authenticates the supplied consent object, but the library itself does not provide a production consent UI or identity/session integration.
- `LearningExample` stores one prompt/completion pair. Existing export eligibility is restricted to `verified_success`; failed and unverified outcomes are excluded from positive SFT exports.
- The current export path records row counts for train/validation/test, consent IDs and policy versions, artifact hash, export ID and creation time. The manifest does not currently record the split algorithm/version, source snapshot hash, dataset schema identifier, or a minimum-coverage decision.
- The deterministic task split is assigned during export. Existing tests verify determinism and that examples sharing a task ID land in the same split.
- Export publication and registry verification already bind artifacts to consent dependencies. Revocation invalidates dependent exports and deletes source examples.
- Backup validation currently treats the Learning Engine as four tables and accepts only `jsonl` and `zip` export kinds. A new persisted preference table or export kind must update backup validation, integrity checks, migration tests, restore behavior and export verification together.
- The current `pyproject.toml` keeps runtime dependencies empty and package discovery limited to `capri_core` and `capri_runtime`. Training libraries must remain outside mandatory runtime dependencies.

### Consequence for preference learning

Do not implement preference pairs by simply adding `chosen` and `rejected` fields to `LearningExample`. That would blur the existing verified-success/failure semantics and risk letting a preference pair enter the positive SFT export path.

The safe design is a separate immutable preference record and separate export contract. Before storing preference text, the host must authenticate consent for the exact preference-learning purpose. The current single-scope consent validator does not yet express that distinction. The implementation must therefore explicitly decide whether to add a narrowly named preference scope or use a separately versioned consent type; it must not silently reuse the SFT scope.

A preference pair should bind both responses to one prompt/task/capability and retain an evidence reference, adjudication source, schema version, quality/adjudication status, stable content hash and consent provenance. Reject pairs with mismatched task/context, missing evidence, ambiguous adjudication, sensitive content, or unverified chosen/rejected outcomes. Never treat a model's unreviewed self-rating as ground truth.

### Required migration and regression work

When implementation begins, make the schema and lifecycle change as one coherent unit:

1. Add a versioned preference-pair record/table with strict field and size bounds, content hashing and foreign-key relationships to its consent record.
2. Extend consent validation only for the exact new scope, and test that the host verifier receives and authenticates that exact scope. Keep default-deny behavior.
3. Ensure consent revocation deletes dependent source preference pairs and invalidates every registered export that depends on that consent. Already distributed copies remain outside local recall.
4. Extend SQLite migration, backup snapshot validation, integrity checking, backup/restore round trips and concurrent revocation tests for the new table.
5. Add a distinct preference export format or an explicit typed manifest format. Do not let preference rows pass through the existing SFT JSONL eligibility query.
6. Verify exported pair counts, unique task grouping, consent IDs/policy versions, content hashes and registry dependencies from the artifact bytes before downstream use.
7. Keep the trainer loader separate and allow it to read only the train partition for gradient updates. Validation is evaluation-only; test and frozen external holdout data must not be exposed to training or hyperparameter search.

### SFT dataset readiness gap

The existing export manifest records split counts but does not reject a dataset whose validation or test partition is empty. This is acceptable for a general-purpose evidence export, but it is not sufficient authorization for a training run. Add a separate fail-closed training-readiness validator (or an explicit opt-in export mode) that checks all required partitions, minimum sample/group counts, task-level isolation, exact manifest-to-artifact consistency and current registry status. Preserve ordinary archival exports rather than breaking existing callers and tests.

The first implementation slice should therefore be a tested training-readiness contract and its manifest metadata, followed by preference-pair persistence and export. Do not begin with a trainer or a model download.

### Validation status

This is a source-level architecture review, not an executed test run. No source code or database schema was changed by this review. The current main-branch implementation and test files were fetched successfully; repository-wide tests, package installation and runtime integration were not run in this session.


## 14. First implementation slice — SFT training-readiness gate

Implemented on the research branch as a separate validation API. It does not change the existing archive/export contract or introduce a trainer.

### Contract

`LearningStore.validate_training_readiness(export_id, artifact_path, ...)`:

- Requires a registered JSONL or ZIP export and verifies artifact bytes against the export registry.
- Requires an active export. Revoked, invalidated, failed, missing, or unregistered artifacts fail closed.
- Requires explicit dataset schema and split algorithm identifiers in the manifest.
- Parses the dataset and independently checks the exact v1 row-field allowlist, row schema version, bounded text fields, finite quality scores, row count, split counts, deterministic task-to-split assignment, and task-level isolation. Unknown fields or malformed values fail closed.
- Requires configurable minimum examples and distinct task groups in every train, validation, and test partition. Defaults: 20 examples and 5 task groups per partition.
- Re-verifies the registered artifact and active status after inspection to detect revocation or artifact changes during validation.
- Returns a structured readiness report; it does not export data, start training, or authorize an external trainer by itself.

New manifests identify `capri.sft.v1` and `sha256-task-id-bucket-80-10-10-v1`. Existing archival exports remain verifiable, but manifests without the explicit schema/split contract are not training-ready. This preserves compatibility while requiring new evidence for training.

### Regression coverage added

Eight focused tests cover empty partitions, complete JSONL coverage, ZIP coverage, task-split tampering with a self-consistent re-hashed artifact/manifest, unsupported row-schema tampering, revoked exports, legacy manifests without the split contract, and invalid thresholds.

### Current implementation status

- Source implementation: committed on the research branch.
- Test additions: committed on the research branch.
- GitHub readback: pending final verification after latest commit.
- CI: pending for latest commits.
- No local test runner was available through the connected GitHub workflow; do not report tests passed until CI concludes.
- No training, model download, dataset export, weight modification, or paid compute occurred.

### Limitations

This gate checks structural readiness and provenance, not semantic quality, representativeness, bias, leakage through external information, or expected model improvement. It is not a substitute for human dataset review, evaluation baselines, or host authorization. A downstream trainer must still consume only the train partition for gradient updates and reserve validation/test for their stated purposes.


## 15. Second implementation slice — semantic dataset-review contract

Implemented on the research branch as a separate, standard-library-only module: capri_core/learning_review.py.

### Review contract

DatasetReview binds one human review attestation to the exact export ID and artifact SHA-256. The versioned rubric requires explicit results for all eight dimensions:

1. Factual correctness.
2. Evidence support.
3. Consent and provenance.
4. Privacy and sensitivity.
5. Licensing and usage rights.
6. Duplication and contamination.
7. Coverage and representativeness.
8. Label reliability.

validate_dataset_reviews(...) requires at least two distinct pseudonymous reviewer IDs, bounded review/evidence references, timezone-aware review timestamps, the exact rubric version, complete dimension results, and a trusted host-supplied reviewer-verification callback. It rejects duplicate reviewers, mismatched export/hash bindings, missing dimensions, invalid approval/failure combinations, unauthenticated attestations, verifier errors, and oversized review collections. Its canonical review digest is deterministic regardless of input review order.

### Trust boundary and limitations

- The verifier callback must authenticate the attestation, establish reviewer eligibility, and enforce independence/conflict-of-interest rules. A reviewer ID string is not proof of identity.
- This module validates attestations; it does not inspect the dataset and cannot establish that a reviewer actually performed a competent review. Persisted attestations are stored by the Learning Engine and bound to the exact registered export/hash. The host verifier is re-run when review status is queried. Consent revocation invalidates the dependent export, making its review unusable.
- The review report still does not authorize training. A separate host-side training authorization gate remains required.
- A successful review report is not training authorization. Structural readiness, current consent/export status, semantic review, model/license approval, and explicit host authorization remain separate gates.
- No raw prompt/completion text, reviewer names, email addresses, or free-form notes are added to the review record. References are opaque host-side identifiers.

### Regression coverage and verification

Twelve focused tests cover two-reviewer approval, insufficient reviewers, duplicate reviewers, authentication failure, verifier exceptions, artifact mismatch, approval with failed dimensions, rejected reviews, missing dimensions, timezone enforcement, and deterministic digest generation.

Local isolated validation: 11/11 tests passed and compileall passed for the new module and test file. The isolated test used a minimal local stand-in for the existing contains_surrogate helper; exact GitHub readback and repository CI are the next verification steps. Pyflakes was unavailable in the isolated runtime. No full repository suite is claimed.

### Current status

- Added capri_core/learning_review.py and tests/test_learning_review.py to the existing research branch.
- Persisted review storage and export/hash binding are implemented. The review decision remains a separate gate and is not yet integrated into validate_training_readiness or an external trainer.
- No dataset was reviewed or exported; no trainer was run; no model was downloaded or trained; no weights were modified.


## 16. ZIP duplicate-member hardening — 2026-12-07

An exact-head review identified that comparing only set(archive.namelist()) with the expected two filenames does not reject duplicate ZIP members. Different archive readers may resolve duplicate names differently.

Both ZIP inspection paths now require exactly two entries and the exact expected name set:
- validate_training_readiness()
- _inspect_export_artifact()

Regression coverage was added for duplicate dataset.jsonl and duplicate manifest.json members. The tests update the registry's whole-artifact digest so the duplicate-member check, rather than the outer hash check, is exercised. They also isolate the readiness parser to verify its own defensive member-count check.

A local Python ZIP behavior check confirmed that each duplicate case produces three archive entries while the name set still contains only the two expected names. Full LearningStore regression execution and CI on the latest head remain pending.


## 17. Persisted review lifecycle and revocation binding — 2026-12-07

The semantic review contract is now integrated with LearningStore persistence.

### Storage and APIs

- A new learning_dataset_reviews SQLite table stores bounded reviewer attestations, rubric version, decision, dimension results, opaque attestation/evidence references, export ID and artifact SHA-256.
- The table has a foreign key to learning_exports and a uniqueness constraint on (export_id, artifact_sha256, reviewer_id).
- LearningStore accepts an optional trusted reviewer_verifier callback. Recording reviews fails closed if it is absent.
- record_dataset_reviews verifies the registered artifact, authenticates the complete review set, then inserts the entire set in one immediate transaction only if the export remains active and its hash is unchanged.
- Review sets are immutable for an export/hash. A revised review requires a new export artifact, preventing a later reviewer from silently changing the meaning of an already approved set.
- get_dataset_review_status reloads stored attestations, re-authenticates each reviewer, recomputes the deterministic review digest, and checks export status/hash both before and after review validation.
- Consent revocation invalidates the dependent export. Persisted reviews remain as audit history but get_dataset_review_status returns non-approved for the invalidated export.

### Backup and integrity

The Learning Engine backup contract now validates five tables, including learning_dataset_reviews. It checks export references, exact artifact hash binding, review schema/rubric, timestamps, unique review IDs/reviewers, and the maximum review count. Backup round-trip tests now preserve and re-authenticate review records.

### Remaining trust boundary

The reviewer verifier is supplied by the host and must authenticate the attestation, reviewer eligibility, and independence/conflict-of-interest policy. If no verifier is configured after restore, review status fails closed. Review persistence is not an external training authorization, and it does not atomically lock the dataset against revocation for the entire duration of a future training job. A trainer must re-check export status and consent immediately before loading data and define cancellation/withdrawal behavior for an active run.

### Tests and verification

Added LearningStore tests for review persistence/re-authentication, missing verifier rejection, consent-revocation invalidation, immutable reviewer sets, and backup round-trip. Existing ZIP duplicate-member tests remain included. The focused review module tests passed 12/12 in isolation earlier. The latest full repository contract and CodeQL runs for the persistence changes are pending; do not claim those changes validated until they complete.


## 18. First executable local training path — 2026-12-08

The branch now contains an optional, local-only LoRA fine-tuning path. This is the first implementation that can actually update trainable model parameters, rather than only preparing or reviewing data.

### Authorization API

capri_core.adaptation adds:

- authorize_training(...): requires a structurally ready active export, a currently approved persisted semantic review, a model-license verifier, and an explicit host training-authorizer callback.
- The authorization binds the exact export SHA-256, review digest, model ID, license ID, and a deterministic SHA-256 of every file in the local model directory.
- The model-license verifier receives (model_id, license_id, model_path, model_artifact_sha256) and must verify actual model provenance, license terms, and intended use.
- The host authorization callback receives the exact export/model hashes, review digest and readiness report. It must enforce operator approval, compute budget, privacy/consent policy, and holdout policy, then return a bounded authorization reference.
- Mutable export/review state is checked again after callbacks. A process-local capability is issued only after all checks pass.
- load_authorized_partition(...) exposes only train or validation; test is not an accepted partition value. It rechecks active export and review state before and after loading.
- check_training_export_active(...) performs a lightweight SQLite registry check before each training batch so consent revocation stops subsequent gradient updates promptly. Full artifact/reviewer verification runs before each epoch and before adapter publication.

### Actual LoRA trainer

capri_core.lora_training.run_local_lora_sft(...):

- Requires compatible torch, transformers, and peft packages in the training environment. Core Capri dependencies remain unchanged.
- Requires an already-downloaded local causal-language-model directory. Model and tokenizer loading use local_files_only=True and trust_remote_code=False; no model download or remote model code execution is requested.
- Re-hashes the local model before training, each epoch, and adapter publication. Any change to model files invalidates the authorization.
- Applies LoRA to recognized attention/MLP projection modules. Only LoRA parameters are optimized; base weights are not saved over or modified in place.
- Masks prompt tokens with -100 labels, so supervised loss is applied to completion tokens only.
- Uses the train partition for gradient updates and validation only for per-epoch loss. The test partition is not returned by the authorized loader and is never supplied to the model. The integrity verifier still scans the registered artifact as a whole; this is not a claim that the test bytes are never read by integrity checking.
- Saves a separate adapter directory and capri_training_run.json containing dataset/model hashes, review and authorization references, hyperparameters, package versions, train/validation counts, and epoch losses.
- Rechecks consent/review before publishing. The adapter is staged in a private temporary directory and atomically renamed into a previously nonexistent output path. It is not auto-promoted or deployed.

### Minimal host integration shape

    from capri_core.adaptation import authorize_training
    from capri_core.lora_training import run_local_lora_sft

    authorization = authorize_training(
        store,
        export_id,
        dataset_path,
        model_path=local_model_directory,
        model_id="your-local-model-id",
        license_id="the-verified-license-id",
        license_verifier=host_policy.verify_model_license,
        training_authorizer=host_policy.authorize_training_run,
    )

    result = run_local_lora_sft(
        store,
        dataset_path,
        authorization,
        model_path=local_model_directory,
        output_dir=adapter_output_directory,
        epochs=1,
        batch_size=1,
        gradient_accumulation_steps=4,
    )

The two host_policy callbacks are intentionally not fabricated in Capri core. A deployment must connect them to a real reviewer/identity system and an explicit operator approval policy. A callback that simply returns True is not a production policy.

### Current implementation boundary

- Authorization and partition-loader code is committed on the research branch.
- The local LoRA loop is implemented with lazy optional imports; importing Capri does not require PyTorch, Transformers or PEFT.
- Unit tests cover train/validation partition isolation, test-partition denial, model-hash binding, forged/stale capabilities, license/host denial, consent revocation during authorization, and completion-only loss masking.
- Exact-head repository CI and CodeQL are pending for this implementation.
- No real user dataset has been exported or approved for training. No compatible model weights are currently supplied to this workflow. No LoRA training run has been executed, no adapter exists, and no performance improvement is claimed.
- This does not modify hosted GPT-6. It is a path to train a separate local open-weight model once a real approved dataset, a locally available model, trusted host callbacks and adequate free hardware exist.

### Next execution

1. Complete exact-head CI and security checks; fix all failures.
2. Run the tests on the full package and validate the LoRA loop against a tiny locally initialized causal LM in a disposable test environment, without downloading a pretrained model.
3. Identify an actually available local model and inspect its license, memory requirements and hardware compatibility before attempting a real run.
4. Only after the user has supplied/approved a suitable dataset and model, execute a small baseline-versus-adapter experiment. Keep the frozen test set inaccessible until final evaluation.
