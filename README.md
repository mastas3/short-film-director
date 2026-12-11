<div align="center">

# 🎥🎙️ short-film-director

**Direct complete 15s–60s narrated, subtitled, character-consistent, Foley-synced Reels, Shorts, TikToks & episodes in ANY genre — from a single topic prompt.**

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-skills.sh-black?style=flat-square)](https://skills.sh)
[![Multi-Genre](https://img.shields.io/badge/Genres-Cinema_%7C_Docs_%7C_Anime_%7C_90s_%7C_Noir_%7C_Ads-6366f1?style=flat-square)](#supported-genres)
[![Voice Backends](https://img.shields.io/badge/Narrator-ElevenLabs_%7C_Gemini_TTS_%7C_Offline_macOS-10b981?style=flat-square)](#pluggable-narration--voice-acting)
[![License: MIT](https://img.shields.io/badge/License-MIT-f59e0b?style=flat-square)](LICENSE)

</div>

---

## What It Orchestrates

`short-film-director` is the showrunner layer that snaps your entire creative skill stack together into a single reproducible **`episode.json` → final broadcast MP4** pipeline:

```mermaid
flowchart LR
    T["Topic + Genre + Target Duration<br/>(15s · 30s · 60s)"] --> P["director.py plan<br/>4-Act Beat Sheet + Shot Grammar"]
    CB["nano-banana-character-bible<br/>Turnarounds · Expressions · Hex Lock"] --> P
    P --> N["director.py narrate<br/>ElevenLabs · Gemini TTS · macOS say"]
    N -->|"Real speech timing + captions.json"| V["nano-banana-video<br/>Camera Rigs · VFX · 5 Caption Styles"]
    P -->|"Storyboard cues"| S["short-film-sfx<br/>Stereo Foley + Genre Music Bed"]
    V & N & S --> M["director.py assemble<br/>3-Bus Sidechain-Ducked Master MP4"]
```

- **Audio-driven editing:** Synthesizes narration/dialogue *first*, measures every line's exact spoken duration, automatically retimes shots to spoken beats + breathing pauses, and emits synced `captions.json`.
- **Works for ANY genre & format (`9:16` · `16:9` · `1:1`):** Live-action cinematic trailers, documentary explainers, anime episodes, 1990s cel cartoons, noir mysteries, product launches, and comedy skits.
- **3-Bus Broadcast Mix:** Places narration/dialogue cleanly on top while FFmpeg `sidechaincompress` automatically ducks Foley and backing music underneath every spoken word.

---

## Quick Install

Install the full 4-skill studio suite:

```bash
npx skills add mastas3/nano-banana-character-bible
npx skills add mastas3/nano-banana-video
npx skills add mastas3/short-film-sfx
npx skills add mastas3/short-film-director
```

Verify everything is connected:

```bash
python3 ~/.agents/skills/short-film-director/scripts/director.py doctor
```

---

## Real End-to-End Demo (Narrated + Captioned + Foley-Synced)

Built straight from [`examples/episode-neon-blade.json`](examples/episode-neon-blade.json) using `director.py narrate` + `director.py assemble`:
- **Playable narrated, subtitled, Foley-synced 9:16 MP4:** [`examples/neon-blade-narrated-reel.mp4`](examples/neon-blade-narrated-reel.mp4)
- **Audio mix & synced cue timeline:**

<img src="examples/timeline-neon-blade-narrated.png" alt="Narrated Reel Audio Timeline" width="780" />

---

## Pluggable Narration & Voice Acting

Choose whichever voice backend fits your workflow with `--backend`:

| Backend | Requirement | Best For |
|---|---|---|
| `--backend elevenlabs` | `ELEVENLABS_API_KEY` | Studio-grade multi-character voice acting, distinct `voice_id` per character, English/Japanese/Hebrew/multilingual dubs |
| `--backend gemini-tts` | `GEMINI_API_KEY` | Expressive Google `gemini-2.5-flash-preview-tts` narration with custom style prompts (*"gravelly noir detective"*, *"excited 90s announcer"*) |
| `--backend macos-say` | None (built into macOS) | Zero-key instant offline scratch tracks & rapid pacing iteration |
| `--backend auto` | Auto-picks best available | Checks ElevenLabs → Gemini TTS → macOS `say` automatically |

---

## Supported Genres & Caption Styles

| Genre (`--genre`) | Default Visual Direction | Default Music Bed | Default Captions |
|---|---|---|---|
| `cinematic` | 35mm live-action volumetric cinema | `imax-drone` | `minimal` |
| `documentary` | Editorial 4K documentary framing | `imax-drone` | `hormozi` |
| `anime` | High-budget Japanese anime + neon rain | `cyberpunk-pulse` | `anime` |
| `cartoon90s` | 1994 hand-inked cel animation | `cartoon-90s-funk` | `cartoon90s` |
| `noir` | High-contrast ink chiaroscuro + crimson | `cyberpunk-pulse` | `anime` |
| `product` | Studio commercial specular product shots | `cyberpunk-pulse` | `hormozi` |
| `comedy` | Expressive punchy staging & reaction beats | `cartoon-90s-funk` | `hormozi` |

All 5 burned-in caption styles (`hormozi`, `anime`, `cartoon90s`, `minimal`, `karaoke`) respect TikTok / YouTube Shorts safe zones and can be overridden on any project via `--caption-style`.

---

## CLI Quickstart (30-Second Vertical Reel)

```bash
# 1. Plan a 30-second 9:16 documentary/sci-fi reel with an optional character bible
python3 scripts/director.py plan \
  --topic "The forgotten underwater library of Alexandria" \
  --genre documentary --duration 30 --aspect 9:16 \
  --bible bibles/elena/bible.json \
  -o my-reel/episode.json

# 2. Generate voiceover lines, retime shots to speech & emit captions.json
python3 scripts/director.py narrate my-reel/episode.json my-reel/audio --backend auto

# 3. Generate shot images (natively in agy via image-generator, or NB3 API)
#    -> saves into my-reel/frames/shot_01.jpg .. shot_10.jpg

# 4. Assemble final narrated, captioned, Foley-synced broadcast MP4
python3 scripts/director.py assemble my-reel/episode.json \
  -o my-reel/out/final_30s_reel.mp4 \
  --preview-png my-reel/qa/timeline.png
```

---

## Complete 4-Skill Creative Studio Suite

| # | Skill | Role | Install |
|---:|---|---|---|
| 1 | [`mastas3/nano-banana-character-bible`](https://github.com/mastas3/nano-banana-character-bible) | Lock turnarounds, expressions & hex palettes across 5+ styles | `npx skills add mastas3/nano-banana-character-bible` |
| 2 | [`mastas3/nano-banana-video`](https://github.com/mastas3/nano-banana-video) | Render 9:16 cinema shorts, sprite loops, 2.5D parallax & 5 caption styles | `npx skills add mastas3/nano-banana-video` |
| 3 | [`mastas3/short-film-sfx`](https://github.com/mastas3/short-film-sfx) | Auto-cued procedural Foley, stereo SFX & genre music beds | `npx skills add mastas3/short-film-sfx` |
| 4 | **`mastas3/short-film-director`** *(this repo)* | Showrunner orchestrating 15s–60s narrated, subtitled episodes | `npx skills add mastas3/short-film-director` |

---

## License

MIT © 2026 [Stas Maksin](https://github.com/mastas3)
