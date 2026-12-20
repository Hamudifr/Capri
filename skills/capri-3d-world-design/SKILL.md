---
name: capri-3d-world-design
description: "3D world/town design in Blender: blocky Roblox-style scenes, Kenney CC0 assets, procedural town repos, headless render cost rules."
license: own
metadata:
  cluster: design
  depth: workflow
  version: "2"
---
# capri-3d-world-design — 3D world design, blocky town, Blender scenes, CC0 assets, procedural buildings
Use when: building 3D worlds/towns/environments for Hamudi videos or games — blocky/Roblox-style town, low-poly scene, Blender headless render, procedural buildings, CC0 asset packs. Load with capri-video-generation + capri-voice-generation for narrated story videos.
Not for: named-character likeness sculpting (capri-3d-character), 2D design (capri-design).

## Local stack (verified 2026-12-19)
- Blender 4.5.0 at ~/workspace/tools/blender-4.5.0-linux-x64/blender (not on PATH). Headless: blender -b --factory-startup -noaudio --python scene.py.
- Eevee BROKEN here (libEGL.so.1 missing, also via blender-softwaregl). Use Cycles CPU. Measured: 576x1024 still, 12 samples+denoise ≈ 42s; 24 samples ≈ 60s. Full frame-by-frame video is infeasible; story format = rendered stills/short loops + ffmpeg pan/zoom/cuts + captions + narration. ~10 stills ≈ 7min render for a 75s video.
- Pilot scene: ~/workspace/jojo-town/pilot_scene.py → pilot-still.png (bus stop, Stand figure, sunset). Lessons: Kenney suburban buildings need scale ≈3.1 next to blocky characters; camera street-level vertical; Stand = translucent emissive boxes works; flat world-bg sky reads dull — add gradient/HDRI next; foreground empty grass wastes bottom third — frame tighter.

## Assets downloaded (CC0, in ~/workspace/tools/assets/)
- Kenney City Kit Suburban: 40 GLB buildings/props. Kenney Blocky Characters: 18 GLB (costumed characters — old man, ninja, robot; NOT plain townsfolk). Kenney Nature Kit: 329 GLB trees/props.
- Kenney download route: kenney.nl/assets/<pack> page → data-download-id → /download-link/<id> returns JSON signed URL → zip. All Kenney assets CC0.
- Protagonist route: build own blocky avatar from boxes + PIL-drawn face texture (Roblox-style, full control, consistent across scenes) instead of costumed pack characters. Pack characters = background extras.

## GitHub / asset radar (license-first, 2026-12-19)
- ADOPT Kenney (CC0 everything): city/suburban/nature/blocky kits, GLB, tiny files. Default environment source.
- ADOPT iamnbutler/world-kit (MIT code, CC0 models, LICENSE verified): modular building kit + seeded town generator, GLB pieces with metadata. Pixel-art top-down style; generator patterns reusable.
- ADOPT alexderbin/sketch3d-blender (MIT, LICENSE verified): AI-agent-driven Blender automation, YAML recipes, terrain/towns/forests/sky/camera moves, headless. Study for scene-recipe structure.
- BACKUP KayKit (CC0 free tier, rigged animated characters), Poly Haven + ambientCG (CC0 HDRIs/textures — sunset sky fix), Quaternius (was CC0, now own QAL license 2026 — check per pack, no redistribution).
- HELD (GPL, concepts only): outerreaches/blender-building-generator (whole cities, small-town preset — great reference), dottyboy/GameArchitect (villages/cities/characters), most Blender addons (Blender ecosystem is GPL by default).
- three.js (MIT) alternative renderer if Blender render cost blocks iteration; raw WebGL lesson from Gojo still applies — model quality, not engine, is the bottleneck.

## World-design rules for story videos
1. One reusable town set (street, bus stop, bakery, houses, park) re-dressed per scene; camera cuts + pans, not new worlds per beat.
2. Scale check first render: character vs door vs house vs tree in one frame before building out.
3. Sunset palette: warm sun (1.0,0.62,0.42), peach sky, long shadows — matches reference format; add gradient sky/HDRI, fog for depth.
4. Captions + narration carry story; visuals need readable silhouettes at phone size, not detail.
5. Render stills, inspect, fix one defect class, re-render. Hamudi taste gate on pilot still before full scene list.

Provenance: Hamudi directive 2026-12-19 ("what about the 3d and design and world design any repo or something that helps you"). Sources: kenney.nl (CC0, packs downloaded+inspected), github.com/iamnbutler/world-kit, github.com/alexderbin/sketch3d-blender (licenses read directly), public CC0 asset comparisons (concepts only). Quality unproven until Hamudi judges pilot still/video.
