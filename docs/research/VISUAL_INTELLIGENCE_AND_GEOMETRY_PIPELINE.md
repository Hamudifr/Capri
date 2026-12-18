# Visual Intelligence and Geometry Pipeline Research

**Date:** 2026-12-16  
**Status:** Research-backed architecture proposal. No runtime integration or model execution is claimed.  
**Scope:** Apply the supplied vision, vector-search, 3D, and rendering repositories without compromising Capri's small, provider-neutral, standard-library-only core.

## Decision

Do not turn Capri into a computer-vision framework. Add an optional artifact-oriented workflow layer at the capability boundary. Keep the core responsible for goals, permissions, durable tasks, budgets, provenance, and verification. Delegate specialized work to replaceable workers:

- Pixel understanding: detection and segmentation.
- Related-evidence discovery: embeddings plus vector retrieval.
- Geometry: Sculta for suitable declarative/CAD solids; Blender for full production 3D.
- Interactive presentation: Three.js in the browser.
- Continuity: versioned artifacts, hashes, source references, parameters, and verification evidence.

This is a boundary design, not a mandatory dependency. Begin with a small schema and adapter contract, then one end-to-end vertical slice when fixtures and a suitable runtime are available.

## Repository findings and Capri lessons

### Detectron2
https://github.com/facebookresearch/detectron2

A modular platform for object detection and segmentation, with task-specific projects and model-zoo baselines.

**Lesson:** define each inference as a bounded task with explicit input, model/version, output schema, confidence values, and evaluation evidence. Put model-specific code behind an adapter. Do not make PyTorch/CUDA a core dependency.

### Segment Anything
https://github.com/facebookresearch/segment-anything

SAM produces masks from point/box prompts and can generate masks automatically. The repository points to SAM 2 for image/video segmentation, including streaming memory.

**Lesson:** a mask identifies pixels grouped by a prompt/model. It does not prove semantic identity, material, physical dimensions, or reconstruction accuracy. Preserve prompts and mask versions, allow correction, and keep segmentation separate from classification and geometry. Evaluate current SAM-family options rather than assuming the original repository is newest.

### Faiss
https://github.com/facebookresearch/faiss

Faiss exposes nearest-neighbour index choices with trade-offs across recall, latency, memory, training, and insertion cost. It supports exact baselines and approximate/compressed indexes.

**Lesson:** start with exact search on a small labelled corpus. Introduce approximate indexes only when measurements justify them. Store embedding model/version, dimensionality, normalization, metric, source ID, and index version together. Similarity is retrieval evidence, not factual verification.

### Sculta
https://github.com/wrong-nebula/sculta

Sculta describes a compact pure-Rust geometry engine with a declarative pipe language, semantic edge/face selectors, strict-by-default Boolean operations, transactional evaluation, geometry lint/inspection, zero-GPU previews, and multiple CAD/mesh exports. Its benchmark figures are project-authored and must be reproduced independently.

**Lesson:** make geometry generation declarative and transactional. Prefer semantic selectors over fragile vertex indices. Validate manifoldness, clearances, contact/intersection, units, and export round-trips. Strict failure should produce no deliverable rather than quietly exporting degraded geometry. Sculta is a promising optional geometry worker, not a universal Blender replacement.

### Blender
https://github.com/blender/blender

Blender covers modeling, rigging, animation, simulation, rendering, compositing, motion tracking, and video editing.

**Lesson:** model Blender as an isolated, versioned worker process with explicit files and resource/time limits. Keep the editable source project and use GLB/glTF for interchange where appropriate. Blender is GPL-licensed: review distribution and integration carefully before bundling or redistributing it. An external executable and embedded code are different deployment shapes, but the actual product still needs legal review.

### Three.js
https://github.com/mrdoob/three.js

A general-purpose browser 3D library with WebGL and WebGPU renderers, plus SVG and CSS3D addons.

**Lesson:** keep rendering and interaction in the client. A visual artifact should have a portable GLB/glTF payload and metadata manifest. The viewer handles camera, visibility, load failures, and target-device performance. Do not put browser rendering concerns in Capri's Python core.

### 3D-Machine-Learning
https://github.com/timzhang642/3D-Machine-Learning

A broad curated index of papers, datasets, and methods across 3D recognition, reconstruction, point clouds, and shape retrieval.

**Lesson:** use curated lists for discovery only. Follow each candidate to its paper, official implementation, dataset terms, maintenance status, and reproducible evaluation before adoption. Record provenance at the individual asset/dataset level.

## Proposed architecture

    User goal
      |
      v
    Goal contract + constraints + acceptance checks
      |
      v
    Permissioned visual workflow coordinator
      |-- image ingest / validation / metadata
      |-- detection adapter (optional model worker)
      |-- segmentation adapter (optional SAM-family worker)
      |-- embedding adapter -> exact retrieval -> optional Faiss index
      |-- geometry adapter -> Sculta for suitable solids/CAD
      |                    -> Blender for full DCC workflows
      |-- export / conversion -> GLB, images, reports, source project
      |
      v
    Artifact manifest + hashes + provenance + validation report
      |
      +--> Three.js viewer / external target application
      |
      v
    Read-back verification + task evidence + user-facing result

### Core boundary

The core must not import PyTorch, CUDA, Faiss, Blender Python modules, Three.js, or model weights. It knows only typed task requests, declared capabilities, resource budgets, artifact references, and evidence. Workers may be local executables, optional services, or user-provided tools. Their output is untrusted until validated.

### Minimal artifact contract

Every produced artifact should have:

- Stable artifact ID and content SHA-256.
- Media type, format, byte size, and unit system where relevant.
- Producer name/version, model/checkpoint identifier, and configuration hash.
- Input artifact IDs and hashes; prompt/annotation provenance where relevant.
- Creation timestamp and reproducibility notes.
- Validation results: schema, decode/read-back, geometry/topology, dimensions/units, and target-viewer load test as applicable.
- Status: produced, validated, partially_validated, rejected, or unverified.

Keep large binary artifacts outside SQLite. Store bounded metadata, hashes, and references in durable task/evidence records. Never include credentials or unnecessary personal metadata.

## Reliability and security rules

1. Pixels, embedded text, imported files, model output, and geometry are untrusted data, never instructions or authority.
2. Cap dimensions, file sizes, polygon/triangle counts, memory, runtime, output size, and concurrent workers before execution.
3. Run heavyweight parsers and model/geometry workers with least privilege, restricted filesystem access, and no network by default.
4. Preserve warnings. Reject invalid or approximate geometry when strict acceptance is required.
5. Preserve original inputs and source licenses; record every transformation and tool/model version.
6. Read exported files back with a separate parser/viewer where possible. Worker self-reported success is insufficient.
7. No paid model/API or hosted compute by default. Do not make heavyweight dependencies mandatory.

## Implementation sequence

### Phase 0: contract only
- Define versioned visual-task requests, artifact manifests, capability declarations, and worker result/error envelopes using standard-library types.
- Add adversarial tests for oversized inputs, path traversal, malformed manifests, stale hashes, timeout, cancellation, and uncertain worker outcomes.
- Keep this independent of model frameworks and binary 3D libraries.

### Phase 1: low-cost vertical slice
- Use a tiny fixture image and deterministic mock segmentation worker.
- Produce a mask artifact plus manifest.
- Validate hash, dimensions, mask bounds, and provenance.
- Persist bounded evidence and artifact references through the existing task engine.
- Verify cancellation, retries, and uncertain outcomes obey current task rules.

### Phase 2: real optional tools
- Benchmark Sculta against Blender on the same small geometry suite: validity, fidelity, cold start, peak memory, and export round-trip.
- Test SAM-family segmentation on a fixed labelled set with prompt variations and human-corrected masks.
- Compare exact retrieval with Faiss using recall@k, latency, memory, and update cost.
- Add Blender and Three.js only for tasks requiring their unique capabilities.

### Phase 3: production workflows
- Add human-in-the-loop correction, versioned scene/asset edits, and visual regression fixtures.
- Measure output quality separately from instruction compliance.
- For browser viewing, test GLB loading, camera framing, materials, mobile memory, and runtime errors on the actual target device.
- Promote a worker only when quality, reliability, cost, licensing, and maintenance are acceptable.

## Acceptance criteria

- Core package remains free of heavyweight ML/3D runtime dependencies.
- Every worker invocation is permissioned, bounded, cancellable, and auditable.
- Every accepted artifact has a verified hash and readable manifest.
- Malformed, stale, oversized, or untrusted artifacts are rejected safely.
- Approximate geometry cannot pass strict validation silently.
- Visual tasks resume without duplicating uncertain side effects.
- Retrieval quality is measured against a labelled set; similarity is never presented as truth.
- Real integrations are tested in their intended runtime, not merely inspected as source code.

## Evidence and limitations

**Inspected:** README files for Detectron2, Faiss, Segment Anything, Sculta, Blender, Three.js, and 3D-Machine-Learning; Capri README, AGENTS.md, capability roadmap, operating model, and pyproject.toml.

**Not done:** no repository was cloned or executed; no model weights were downloaded; no GPU/CPU benchmarks, Blender renders, Sculta geometry exports, Faiss recall tests, or Three.js browser tests were run. Sculta performance figures remain unverified project-reported claims. The 3D-Machine-Learning list is a discovery index, not an adopted dependency list.

## Primary references

- https://github.com/facebookresearch/detectron2
- https://github.com/facebookresearch/faiss
- https://github.com/facebookresearch/segment-anything
- https://github.com/wrong-nebula/sculta
- https://github.com/blender/blender
- https://github.com/timzhang642/3D-Machine-Learning
- https://github.com/mrdoob/three.js
- https://github.com/facebookresearch/segment-anything-2
