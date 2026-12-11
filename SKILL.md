---
name: short-film-director
description: General-purpose AI Short-Film Director for 15s–60s vertical Reels, Shorts, TikToks, and episodes in ANY genre (cinematic live-action, documentary explainers, anime, 90s cartoons, noir, product promos, comedy). Orchestrates `nano-banana-character-bible`, `nano-banana-video`, `short-film-sfx`, pluggable voice/narration (ElevenLabs API, Gemini Native TTS API, or zero-key offline macOS `say`), audio-driven auto-retiming, 5 animated caption styles, and 3-bus sidechain-ducked audio mastering. Use whenever the user wants to direct a complete multi-shot narrated short film, episode, explainer reel, or ad from a topic or script.
license: MIT
metadata:
  author: mastas3
  version: 1.0.0
---

# Short Film Director

Direct complete **15s–60s narrated, subtitled, character-locked, Foley-synced short films** on any subject or genre — connecting `nano-banana-character-bible`, `nano-banana-video`, `short-film-sfx`, and pluggable TTS narration into one reproducible JSON workflow.

## Supported Genres & Voice Backends
- **Genres:** `cinematic` · `documentary` · `anime` · `cartoon90s` · `noir` · `product` · `comedy`
- **Voice / Narrator Backends:**
  - `elevenlabs` (`ELEVENLABS_API_KEY` — multi-character voice casting & acting)
  - `gemini-tts` (`GEMINI_API_KEY` — `gemini-2.5-flash-preview-tts` expressive style-prompted narration)
  - `macos-say` (100% free, zero-API-key offline scratch-track narrator on macOS)
- **Caption Styles:** `hormozi` · `anime` · `cartoon90s` · `minimal` · `karaoke`

## Workflow

Resolve `<SKILL_DIR>` to the directory holding this `SKILL.md` (typically `$HOME/.agents/skills/short-film-director`).

### Step 1 — Preflight & Plan Episode Blueprint
```bash
python3 <SKILL_DIR>/scripts/director.py doctor
python3 <SKILL_DIR>/scripts/director.py plan \
  --topic "How ancient libraries hid star maps" \
  --genre documentary --duration 30 --aspect 9:16 \
  --bible bibles/elena/bible.json \
  -o project/episode.json
```
Edit the generated `narration` lines and `prompt` descriptions in `episode.json` so every shot tells a crisp, escalating story beat.

### Step 2 — Synthesize Narration First (Audio-Driven Timing)
Generate voiceover/dialogue **before** finalizing video timing so cuts and subtitles lock to real speech rhythm:
```bash
python3 <SKILL_DIR>/scripts/director.py narrate project/episode.json project/audio --backend auto
```
This produces per-line WAVs, a stitched stereo `dialogue_master.wav`, word-timed `captions.json`, and updates every shot's `duration` in `episode.json`.

### Step 3 — Generate Visual Shots Natively
Generate each shot image (`frames/shot_01.jpg .. shot_NN.jpg`) using Antigravity's native `image-generator` subagent (referencing any character bible crops listed in `episode.json -> cast_references`), or via `nano-banana-video`'s optional API mode. Inspect a contact sheet before final assembly.

### Step 4 — Assemble Final Master Reel
Compiles camera rigs, procedural VFX, burned-in animated captions, synced stereo Foley + music bed, and a **3-bus sidechain-ducked broadcast mix** (Narration > Foley > Auto-Ducked Music):
```bash
python3 <SKILL_DIR>/scripts/director.py assemble project/episode.json \
  -o project/out/final_reel.mp4 \
  --preview-png project/qa/audio_timeline.png
```
*(Pass `--total-duration 30` or `--target-frames 720` to enforce an exact runtime or frame count, or `--no-captions` to omit burned-in subtitles.)*
