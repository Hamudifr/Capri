---
name: capri-voice-generation
description: "Local free TTS voice generation in terminal: Kokoro-82M narrator voices for videos, zero generation-token cost, license-gated GitHub radar."
license: own
metadata:
  cluster: general
  depth: workflow
  version: "2"
---
# capri-voice-generation — local TTS voice generation, narrator voices, Kokoro terminal
Use when: Hamudi needs voices/narration/dialogue for videos, voice notes, or any text-to-speech — especially free/local/terminal routes with zero generation-token cost. Load with capri-video-generation for narrated videos (script+voice decided before visuals).
Not for: voice cloning a real person without their permission (license ≠ voice rights), paid TTS APIs without Hamudi approval.

## Chosen stack (verified locally 2026-12-19)
- Model: hexgrad/Kokoro-82M — Apache-2.0 (LICENSE read from repo), 82M params, 54 fixed voices, 8 languages, 24kHz. No cloning.
- Runner: thewh1teagle/kokoro-onnx — MIT (LICENSE read from repo), pip package, CPU ONNX, no PyTorch.
- Installed: ~/workspace/tools/kokoro/ (.venv, kokoro-onnx 0.6.1, onnxruntime 1.32, int8 model 89MB + voices 27MB from GitHub release model-files-v1.0).
- Measured here (4 shared vCPU): model load 1.6s; synth ~13-15s per ~7s audio with int8 (≈0.5x realtime — int8 can be slower than fp32 on x86 without VNNI; try fp16/fp32 model if speed matters). 75s narration ≈ 2.5min synth. Fine offline, not realtime.
- Pilot voices tested: am_michael (US male narrator), bm_george (GB male). Files: ~/workspace/tools/kokoro/pilot-*.mp3. Hamudi verdict pending — do not claim quality until he listens.
- Usage: Kokoro("kokoro-v1.0.int8.onnx","voices-v1.0.bin").create(text, voice="am_michael", speed=0.95, lang="en-us") → (samples, 24000); write wav via soundfile, mp3 via ffmpeg.

## GitHub radar (license-first, researched 2026-12-19)
- ADOPT Kokoro-82M + kokoro-onnx (Apache/MIT): best quality-per-size fixed-voice narration, CPU.
- BACKUP Piper (OHF-Voice/piper1-gpl): fastest/lightest, 100+ voices, but engine now GPL-3.0 (original rhasspy/piper MIT archived 2025) and per-voice licenses vary (some research-only) — use only with voice MODEL_CARD checked.
- BACKUP MeloTTS (MIT, CPU realtime, multilingual) + OpenVoice V2 (MIT tone-color cloning) if cloning needed.
- WATCH Chatterbox (MIT, cloning, retired/unmaintained 2026), Pocket TTS (MIT code/CC-BY weights, CPU cloning), KittenTTS (Apache, ultra-small), Qwen3-TTS (Apache, cloning, heavier).
- HELD: XTTS-v2 (non-commercial CPML), F5-TTS weights (CC-BY-NC), Fish Speech (CC-BY-NC-SA), edge-tts (online Microsoft service, not local), any paid API without approval.

## Narrated-video workflow (what-if story format)
1. Script first, short lines; synthesize per sentence (prosody + easy re-takes), not whole script at once.
2. Word-by-word captions: derive timings from per-sentence audio durations + word lengths, or synth per phrase; burn with ffmpeg subtitles/drawtext. Verify caption sync on pilot before full render.
3. Voice lock: same voice id + speed for whole series; log in project plan. Speed 0.9-0.95 for story narration.
4. Loudness: normalize narration (ffmpeg loudnorm) before mixing music/SFX under it.
5. Cost: local synth = 0 generation tokens. Log time + verdict in capri-video-generation feedback log.

Provenance: Hamudi directive 2026-12-19 ("look up the skill on GitHub, try to find a repo for voice generation in ur terminal and such learn"). Sources: github.com/hexgrad/kokoro, github.com/thewh1teagle/kokoro-onnx (licenses read directly), public TTS comparisons (voicemodeler, beam.cloud, d-central, awesome-local-voice-ai; concepts only). Improvement unproven until Hamudi judges pilot voices.
