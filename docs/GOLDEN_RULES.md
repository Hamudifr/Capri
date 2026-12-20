# GOLDEN RULES — QUALITY BEFORE IMPLEMENTATION
WARM, current. Precedence: AGENTS.md operational rules > this quality bar > contracts > principles detail.

**This rule has priority over speed, convenience, and the urge to start coding immediately.**

For every substantial build, especially visual, web, 3D, animation, game, or creative work:

1. **Understand before building.** Inspect the user's actual goal, constraints, existing project state, prior attempts, assets, target devices, and source-of-truth records. Do not ask the user to repeat context already available.
2. **Research the craft before choosing the method.** Read current primary documentation and inspect high-quality, relevant open-source projects, production examples, and implementation details. Study the actual pipeline, not just screenshots or marketing claims. Check versions, compatibility, maintenance, licensing, asset provenance, and cost.
3. **Prepare a real production plan.** Define the deliverable, architecture, tools, dependencies, risks, milestones, and objective acceptance criteria before implementation. Separate concept/blockout from finished production quality.
4. **Build from fundamentals outward.** For visual work, prioritize composition, silhouette, proportion, anatomy, topology, materials, lighting, motion, timing, camera, and polish. For 3D characters, use a real asset pipeline: reference/concept → blockout → sculpt/model → retopology/UVs → materials → rig/weights → animation → lighting/render/compositing → export/integration. Use primitives only as blockouts, never present them as finished character models.
5. **Use real assets and sound engineering.** Prefer suitable, legally usable existing assets or create the required assets properly. Verify licenses and attribution. Choose formats and tools deliberately (for example, Blender source assets and glTF/GLB delivery for web 3D when appropriate). Avoid fake depth, decorative effects masking weak fundamentals, unnecessary dependencies, and paid services without explicit approval.
6. **Inspect the actual result and iterate.** Run the project in its intended environment and viewport. Capture or inspect real renders/screenshots, test interactions and responsive layouts, check console/runtime errors, performance, accessibility, and asset loading. Compare against the acceptance criteria. Fix visible defects and repeat; source-code inspection alone is not visual QA.
7. **Verify and report honestly.** Distinguish implemented, rendered, browser-tested, device-tested, benchmarked, and independently reviewed. Never claim a model, animation, feature, deployment, or test exists or works without evidence.
8. **Document durable learning.** Update the canonical Notion guidance and execution ledger, plus the relevant GitHub agent/project instructions, with sources, decisions, exact versions/identifiers, verification evidence, failures, and next steps. Improve an existing canonical record instead of creating duplicate doctrine.

**Hard stop against rushed prototypes:** Do not begin substantial implementation until steps 1–3 are complete. If research or a required tool/runtime is unavailable, state the exact limitation and produce a bounded, evidence-backed plan instead of pretending preparation happened. No activity theatre, empty promises, or quality claims based on enthusiasm.

**Definition of done:** the intended deliverable exists, looks and behaves well in its real target environment, passes relevant checks, has been inspected and iterated, and is documented with evidence. A file being generated or code compiling is not enough.

---

See also: [README](../README.md) · [Detailed overview](OVERVIEW.md) · [Docs index](README.md)
