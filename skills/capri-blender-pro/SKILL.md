---
name: capri-blender-pro
description: "Blender professional modeling, hard surface, materials, lighting, rendering, sculpt and multi-view QA. Use for any Blender work."
license: own
metadata:
  cluster: design
  depth: workflow
  version: "2"
---
# Capri Blender Pro
Provenance MIT: arjun988/blender-skills, wheresryan22/anatomy, codepawl/creator-generalist (~/workspace/research/repos/). Before Blender task read relevant source skill: hard-surface, blender-modeler, materials/lighting/rendering, character-artist, anime-style.
Rules: reference multi-view first, silhouette blockout, boolean->bevel->weighted normals, Standard view transform for saturated color, HDRI/3-point light for metal (never single sun front), multi-view contact sheet QA, honest score vs reference, iterate weakest view.
Hamudi 2026-12-20: don't license-gate learning/use of helpful skills, use any that help; attribution when copying shipped code.
Sculta (wrong-nebula/sculta, ~/workspace/research/repos/sculta): WASM CLI node bin/sculta.mjs eval --strict --scene --render quad; ~90ms vs Blender 70s. Use for fast iteration/blockout/quad QA, Blender for final beauty. extrude2d holes= for cutouts (cut cyl silently missed), tube() bent legs, torus segments.
Installed 2026-12-20: blender-skills(96), anatomy, ComfyUI-BlenderAI-node, dream-textures, awesome-blender, mcp-for-blender, VoiceStudio, harness2, sculta. agentic-awesome-skills clone fails (huge).

## Wake-up refresh (Hamudi 2026-12-20)
On new session/task: read FETCH-CORE -> this skill -> GENERAL-UPGRADE mistake log -> reference images eye-check -> then work. Never start from memory alone; reload learned knowledge fresh, verify tools exist (sculta/blender paths), state one defect, iterate slow.
