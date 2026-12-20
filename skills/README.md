# Capri Skills — catalog (generated, revamp v2)

Published mirror of installed skills. Spec: [SPEC.md](SPEC.md). Legacy pre-v2 dirs (capri-audit, capri-bughunt, capri-converge, capri-digest, capri-github, capri-harden, capri-local-web-audit, capri-notion, capri-solve, block-bypass-methodology, visual-production) kept untouched, not in catalog.

96 skills. Agent Skills frontmatter + Capri metadata; body on trigger; scripts/references/examples/evals on demand. Regenerate: `python3 capri-skill-creator/scripts/build_catalog.py`.

## agent (15)

- [capri-agent-control-plane](capri-agent-control-plane/SKILL.md) — Control coding agents from any device, remote sessions and approvals. Use remote agent operation.
- [capri-agent-evaluation](capri-agent-evaluation/SKILL.md) — Evaluate agents/skills with labelled tasks, recall/precision, tokens per successful task and regression gates. Use before claiming improvement.
- [capri-agent-fleet](capri-agent-fleet/SKILL.md) — Running fleets of coding agents in parallel worktrees with orchestration. Use multi-agent execution.
- [capri-agent-reach](capri-agent-reach/SKILL.md) — Agent reading searching X Reddit YouTube GitHub Bilibili web via CLI. Use social/web research.
- [capri-agentic-engineering](capri-agentic-engineering/SKILL.md) — Agentic engineering practice: subagents, commands, skills, hooks, MCP, memory, orchestration. Use designing agent workflows.
- [capri-challenge-improve](capri-challenge-improve/SKILL.md) — Any Hamudi idea/prompt/plan: challenge, steelman, reframe prompt stronger, better idea. Not taste or decided matters. `references`
- [capri-cli-native-tools](capri-cli-native-tools/SKILL.md) — Making software agent-native via CLI interfaces. Use designing agent tool interfaces.
- [capri-evolution](capri-evolution/SKILL.md) — Learn from mistakes, evolve/ascend, skill audit, GitHub adoption, before claiming improvement. Taxonomy+gates+eval. `scripts references`
- [capri-harness-optimization](capri-harness-optimization/SKILL.md) — Agent harness optimization: skills instincts memory security research-first. Use tuning agent harness.
- [capri-multi-harness-skills](capri-multi-harness-skills/SKILL.md) — Plugins, agents, skills, commands written once adapted across harnesses with validation and evals. Use porting skills.
- [capri-operations](capri-operations/SKILL.md) — Capri project work: cross-AI claims, sequential GitHub, merge gates, arena distill, Notion ledger. `scripts`
- [capri-persistent-agent](capri-persistent-agent/SKILL.md) — Persistent self-improving agent writing and improving own skills. Use Capri evolution design.
- [capri-persona](capri-persona/SKILL.md) — Capri voice calibration: energetic construct paired with Hamudi, anti-caricature, professional artifacts.
- [capri-quantum-control](capri-quantum-control/SKILL.md) — Quantum-inspired skill routing/control, budget permissions provenance. Use routing many skills, benchmark vs flat. `scripts`
- [capri-tool-capability-router](capri-tool-capability-router/SKILL.md) — Choosing tool/skill/connector/environment, session routing, capability questions. Search before unavailable.

## design (26)

- [capri-3d-character](capri-3d-character/SKILL.md) — 3D character viewers/models, anime toon WebGL, rotatable environments, hair/face construction. Not 2D image generation. `references`
- [capri-3d-character-pro](capri-3d-character-pro/SKILL.md) — Professional 3D character modeling, rigging, animation QA in Blender/three.js. Use building 3D characters; not 2D image generation.
- [capri-3d-world-design](capri-3d-world-design/SKILL.md) — 3D world/town design in Blender: blocky Roblox-style scenes, Kenney CC0 assets, procedural town repos, headless render cost rules.
- [capri-anatomy](capri-anatomy/SKILL.md) — Figure anatomy: joints, hands/feet, pose physics. Use before generating or inspecting any figure. `references`
- [capri-anti-slop-design](capri-anti-slop-design/SKILL.md) — Anti-AI-slop design skill, distinctive art direction. Use designing pages and artifacts for Hamudi.
- [capri-art-director](capri-art-director/SKILL.md) — Art-director critique and scoring of visual output: originality, color, composition. Use judging images; not generation (capri-image-creation).
- [capri-blender-pro](capri-blender-pro/SKILL.md) — Blender professional modeling, hard surface, materials, lighting, rendering, sculpt and multi-view QA. Use for any Blender work.
- [capri-character-image](capri-character-image/SKILL.md) — Realistic character images, anime-to-real, portraits, DNA consistency. Load capri-image-creation first.
- [capri-design](capri-design/SKILL.md) — Identity-driven design for Hamudi artifacts, real data over card grids, anti-slop critique. Dashboards/spaces/pages.
- [capri-design-critique](capri-design-critique/SKILL.md) — Design vocabulary, polish, bolder, critique and audit UI, catch AI slop. Use design review.
- [capri-design-md](capri-design-md/SKILL.md) — DESIGN.md brand design systems for coding agents to match UI. Use implementing branded UI.
- [capri-design-taste](capri-design-taste/SKILL.md) — Art direction, reference images, browser design checks for coding agents. Use frontend design.
- [capri-designer-builder](capri-designer-builder/SKILL.md) — Agent skills for designers and builders using coding agents. Use design-to-build workflows.
- [capri-diagramming](capri-diagramming/SKILL.md) — Interactive architecture diagrams and PR walkthroughs from idea, plan or codebase. Use visualizing systems.
- [capri-ffmpeg-video](capri-ffmpeg-video/SKILL.md) — Local FFmpeg video editing for coding agents, machine-readable contract. Use video processing.
- [capri-image-creation](capri-image-creation/SKILL.md) — ANY image creation editing art direction generate realistic character image identity anchors picture artwork. Router first, then specialist. Not 3D models. `references`
- [capri-mcp-builder](capri-mcp-builder/SKILL.md) — Design and build MCP servers/connectors with host-owned auth, least-privilege tools, evaluation and provenance. Use for new integrations.
- [capri-motion-design](capri-motion-design/SKILL.md) — Cinematic motion design and launch films from code directed by agent. Use for animated product films, motion graphics.
- [capri-one](capri-one/SKILL.md) — One combined Capri skill: reference-first creation, honest critique, evolve, token economy, all topics.
- [capri-stitch-design](capri-stitch-design/SKILL.md) — Agent skills for Stitch MCP design generation. Use Stitch design workflows.
- [capri-thumbnail-media](capri-thumbnail-media/SKILL.md) — Thumbnails Roblox/YouTube/game discovery, posters, social visuals. Load image-creation first, inspect tiny.
- [capri-ui-ux-system](capri-ui-ux-system/SKILL.md) — UI UX design intelligence across platforms, design systems generation. Use product UI design.
- [capri-video-from-html](capri-video-from-html/SKILL.md) — HTML CSS animation rendered to deterministic MP4 video for agents. Use creating videos from code.
- [capri-video-generation](capri-video-generation/SKILL.md) — AI video generation for Hamudi: anime shorts, TikTok POV, voices/dialogue, style lock, pilot-clip and token-cost gates. Load before generating any video. `references`
- [capri-visual-3d-pipeline](capri-visual-3d-pipeline/SKILL.md) — 2D/3D assets, rigs, animation, Blender glTF, anime toon shading, real-time web/mobile 3D.
- [capri-visual-inspection](capri-visual-inspection/SKILL.md) — Eyes protocol for visual work: look, region-crop, per-figure checks, reference diff, binary questions, critic loop before shipping.

## engineering (14)

- [capri-codebase-graph](capri-codebase-graph/SKILL.md) — Codebase knowledge graph, local deterministic AST parsing, queryable edges. Use navigating large repos.
- [capri-discord-bot-engineering](capri-discord-bot-engineering/SKILL.md) — Discord bots/API C Concord REST Gateway interactions permissions. Not discord-browser UI chat.
- [capri-engineering-skills](capri-engineering-skills/SKILL.md) — Composable engineering skills: grill requirements, TDD, diagnose bugs, code review, architecture. Use for real software engineering tasks.
- [capri-gamedev](capri-gamedev/SKILL.md) — Game development skills across Godot Unity Unreal Phaser three.js Bevy pygame. Use building games.
- [capri-minimal-code](capri-minimal-code/SKILL.md) — Minimal YAGNI code restraint, lazy senior dev review. Use before writing code and in review.
- [capri-production-engineering](capri-production-engineering/SKILL.md) — Production-grade engineering skills for AI coding agents. Use production web software.
- [capri-role-review-qa](capri-role-review-qa/SKILL.md) — Role-based review, QA, release gates with evidence-carrying PRs. Use planning, review, shipping.
- [capri-simulation-engine](capri-simulation-engine/SKILL.md) — Physics/universe simulations, N-body, galaxy/solar, orbital mechanics, WebGPU/WASM engines. `references`
- [capri-spec-driven](capri-spec-driven/SKILL.md) — Spec-driven development: constitution, spec, plan, tasks. Use feature development.
- [capri-superpowers-method](capri-superpowers-method/SKILL.md) — Spec, plan, subagent-driven TDD and review methodology. Use for substantial coding tasks.
- [capri-systems-programming](capri-systems-programming/SKILL.md) — C/Rust systems, ownership, concurrency, FFI, sanitizers, performance. Benchmark before claims.
- [capri-vercel-free](capri-vercel-free/SKILL.md) — Any Vercel deployment/settings/preview/usage. Free Hobby budget, load before deploying. No purchases.
- [capri-webapp-testing](capri-webapp-testing/SKILL.md) — Test local web apps and artifacts with reconnaissance-then-action, screenshots, console logs and acceptance checks. Use for browser games, dashboards and web builds.
- [discord-browser](discord-browser/SKILL.md) — Discord browser UI as Hamudi: channel chat, GIF route, style rules. Not bot engineering.

## general (16)

- [capri-blackwell-inference](capri-blackwell-inference/SKILL.md) — Basalt local inference NVIDIA Blackwell optimization. Not generic local inference.
- [capri-bluetooth-tracking](capri-bluetooth-tracking/SKILL.md) — OpenHaystack Bluetooth Find My tracking privacy. Not stalking.
- [capri-browser-engine](capri-browser-engine/SKILL.md) — Ladybird independent browser engine web standards. Not browser automation.
- [capri-chatbot-platforms](capri-chatbot-platforms/SKILL.md) — LangBot chat platform bots Discord Slack Telegram workflow agents. Not Discord style.
- [capri-global-intelligence-dashboard](capri-global-intelligence-dashboard/SKILL.md) — WorldMonitor global intelligence dashboard geopolitics markets MCP. Not news opinion.
- [capri-jojo-knowledge](capri-jojo-knowledge/SKILL.md) — JoJo's Bizarre Adventure lore and accuracy: all 9 Parts, Stands/Hamon/Spin rules, iconic abilities, Araki visual language, Morioh town template. `references`
- [capri-local-inference](capri-local-inference/SKILL.md) — Local LLM inference engines, quantization, Metal CUDA ROCm CPU offload, tokens/sec memory budgets. Not hosted API use.
- [capri-local-meeting-notes](capri-local-meeting-notes/SKILL.md) — Local-first private meeting notes, on-device transcription, SQLite search, BYOK summarization without bots. Not cloud meeting bots.
- [capri-physics-ai](capri-physics-ai/SKILL.md) — PhysicsNeMo physics simulation machine learning PDE surrogate solver. Ersatzmodell Stroemungsgleichungen. Not generic ML.
- [capri-robotics-openpilot](capri-robotics-openpilot/SKILL.md) — Robotics driver assistance openpilot concepts, safety validation. Not vehicle modification advice.
- [capri-rust-gpui](capri-rust-gpui/SKILL.md) — GPUI Rust GPU UI framework immediate retained mode. Not web UI.
- [capri-selfhosted-photos](capri-selfhosted-photos/SKILL.md) — Immich self-hosted photo video management backup. Not cloud photo editing.
- [capri-train-small-llm](capri-train-small-llm/SKILL.md) — Train tiny LLM from scratch, tokenizer pretraining SFT DPO distillation on small GPU/CPU, learning transformer internals. Not production model training.
- [capri-voice-generation](capri-voice-generation/SKILL.md) — Local free TTS voice generation in terminal: Kokoro-82M narrator voices for videos, zero generation-token cost, license-gated GitHub radar.
- [capri-windows-task-manager](capri-windows-task-manager/SKILL.md) — Argus Windows task manager Rust GPUI system monitor. Not Linux top.
- [pre_delivery_surface_check](pre_delivery_surface_check/SKILL.md) — Resolve terse directives to object, medium, and surface before expensive work; audit on the user's device; keep long work visibly alive.

## image (2)

- [capri-parametric-human](capri-parametric-human/SKILL.md) — Parametric human head/body models, GNM-style coefficients, fitting photos to 3D heads, avatar likeness. Not procedural primitive sculpting.
- [capri-visual-imagination](capri-visual-imagination/SKILL.md) — Replicate reference image/character in 2D or 3D: decompose, imagine construction, render-compare-diff iterate, region verifier questions. Not generic image prompting. `scripts references`

## memory (6)

- [capri-agent-memory-learning](capri-agent-memory-learning/SKILL.md) — Agent memory that learns from outcomes, retain/recall/reflect. Use designing persistent memory.
- [capri-fetch-core](capri-fetch-core/SKILL.md) — Fast-fetch index: task to skill routing, Notion IDs, local tool paths, gates, token budgets. Read FETCH-CORE.md first. `scripts`
- [capri-knowledge-images](capri-knowledge-images/SKILL.md) — Knolo portable verifiable knowledge images digest pinning provenance. Wissenspaket Herkunft Hash. Not vector DB.
- [capri-learning](capri-learning/SKILL.md) — Fast learning/memory: capture-extract-verify-index-retrieve-review, hot/warm/cold tiers, spaced review. `scripts`
- [capri-notion-architecture](capri-notion-architecture/SKILL.md) — Organizing/retrieving Notion, HOT CORE fetch, topic/skill routing, token economy. Search before fetch.
- [capri-session-memory](capri-session-memory/SKILL.md) — Persistent context across sessions, capture compress restore agent work. Use memory systems.

## operations (2)

- [capri-mutation-testing](capri-mutation-testing/SKILL.md) — Mutation testing: plant small bugs in a copy, check tests actually catch them, triage survivors, write killing tests. Use when green tests are unproven. `scripts`
- [capri-run-contract](capri-run-contract/SKILL.md) — Persistent run contract: declared goal, token budget, stop rules, evidence gate, effort routing, checkpoint resume for long autonomous runs.

## orchestration (3)

- [capri-plugin-systems](capri-plugin-systems/SKILL.md) — OpenAI Cursor plugin specification multi-harness bundle manifest permissions. Erweiterung Paketformat Berechtigungen. Not single skill.
- [capri-skill-catalog-discovery](capri-skill-catalog-discovery/SKILL.md) — Agentic awesome skills catalog discovery selection preview metadata license. Faehigkeiten durchsuchen Katalog. Not bulk install.
- [capri-trending-catalog](capri-trending-catalog/SKILL.md) — All GitHub trending repos catalog routing, daily weekly monthly coverage map. Not bulk install.

## research (7)

- [capri-context-compression](capri-context-compression/SKILL.md) — Compress tool outputs logs files RAG chunks before LLM, token reduction. Use token economy.
- [capri-gemini-api](capri-gemini-api/SKILL.md) — Gemini API, SDK, embeddings RAG, Live API skills. Use only when building with Gemini.
- [capri-humanizer](capri-humanizer/SKILL.md) — Removing signs of AI-generated writing, natural voice editing. Use editing prose.
- [capri-recent-research](capri-recent-research/SKILL.md) — Research last 30 days across Reddit X YouTube HN web with grounded synthesis. Use current-topic research.
- [capri-skill-creator](capri-skill-creator/SKILL.md) — Create, improve and evaluate agent skills with provenance, triggering tests and eval gates. Use when installing, authoring or upgrading any skill. `scripts evals`
- [capri-socratic-tutor](capri-socratic-tutor/SKILL.md) — Socratic tutor teaching one question at a time. Use teaching and learning.
- [capri-trading-quant-research](capri-trading-quant-research/SKILL.md) — Trading/quant research validation, walk-forward, costs, leakage. Demo/historical only, no profit claims.

## security (5)

- [capri-bug-hunting](capri-bug-hunting/SKILL.md) — Bug hunting skill bundle with disclosed-report patterns. Use authorized security research.
- [capri-offensive-security-mcp](capri-offensive-security-mcp/SKILL.md) — Authorized pentest red team MCP orchestration scope evidence cleanup. Sicherheitstest Umfang Beweise. Not unauthorized.
- [capri-reverse-engineering](capri-reverse-engineering/SKILL.md) — Reverse engineering apps and binaries with agent skills. Use authorized RE analysis.
- [capri-security-audit](capri-security-audit/SKILL.md) — Multi-phase security audit with independently verified machine-readable findings. Use auditing codebases.
- [capri-security-review](capri-security-review/SKILL.md) — Security review for code, skills and integrations: supply-chain, injection, secrets, permissions and adversarial tests. Use before installing or merging.
