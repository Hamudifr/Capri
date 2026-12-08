# Repository knowledge corpus

Repository-derived knowledge is a different provenance class from verified task outcomes. Do not insert documentation Q&A into the outcome-based `LearningStore` or label it `verified_success`.

## Current contract

`capri_core.repository_corpus.build_repository_corpus` validates candidate records against exact source bytes fetched from a full Git commit SHA. It produces canonical JSONL and a manifest containing. The returned artifact is immutable at the object boundary, and `validate_repository_corpus_artifact` rechecks canonical serialization, both payload hashes, source references, task splits, duplicate rules, and count metadata before review or authorization:

- Full source revision and SHA-256 for each source file
- Source path allowlist and exact source references per example
- Deterministic task-level 80/10/10 train/validation/test assignment
- Duplicate ID and normalized prompt/completion rejection
- Secret-pattern screening for source snapshots and candidate text
- Corpus digest, manifest digest, example/task counts and split counts
- Explicit `candidate_unreviewed_not_authorized` status
- Combined artifact digest that binds the exact JSONL and manifest bytes

Allowed sources are repository root guidance files (`README.md`, `AGENTS.md`, `CONTRIBUTING.md`) and files beneath `docs/`, `capri_core/`, and `tests/`. Secrets/config formats and paths outside this allowlist are rejected.

## What this contract does not do

Artifact revalidation proves internal consistency and tamper evidence only. It does not prove that the original source bytes still exist, that an answer is factually correct or entailed by its source, that a source is licensed for redistribution, that a reviewer is independent, or that training is authorized. It does not write into `LearningStore`, create consent records, create review attestations, export a trainable SFT bundle, or run training. The manifest status is deliberately non-trainable.

## Admission sequence

1. Fetch every source file at one immutable repository commit and pass its exact bytes to the builder.
2. Review all candidate records against those exact source snapshots. A source change requires a new corpus build and new review.
3. Complete human privacy and usage-rights review, including the repository's lack of a general LICENSE file.
4. Bind two authenticated independent semantic-review attestations to the exact corpus and manifest digests.
5. Implement a separate repository-corpus training authorization path. Do not reuse outcome-based task consent semantics.
6. Establish sufficient independent task groups per split and freeze the test partition before model selection.
7. Only then add a repository-corpus adapter loader/trainer path and compare against an untouched baseline.

The 40-example Notion seed is a review starter, not a training-ready dataset. No synthetic review, consent, or authorization evidence may be created to satisfy these gates.
