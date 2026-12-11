#!/usr/bin/env python3
"""
director.py — Universal Multi-Genre Short-Film Director CLI (15s–60s Reels, Shorts, Episodes).

Orchestrates the full creative studio stack:
  1. `nano-banana-character-bible` -> consistent character turnarounds, expressions & hex locks
  2. `nano-banana-video`           -> shot rendering, camera rigs, VFX, exact frame counts & 5 caption styles
  3. `short-film-sfx`              -> auto-cued stereo Foley & genre music beds
  4. Pluggable Narration/Dialogue  -> ElevenLabs API, Gemini Native TTS API, or zero-key offline macOS `say`

Works for ANY subject or genre: cinematic live-action, documentary explainers,
anime episodes, 90s cartoons, noir mysteries, product promos, and comedy skits.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple


GENRE_PRESETS: Dict[str, dict] = {
    "cinematic": {
        "style": "Photorealistic 35mm cinema, dramatic volumetric lighting, shallow depth of field",
        "bed": "imax-drone",
        "caption_style": "minimal",
        "default_fx": [["vignette"], ["embers", "vignette"], ["flash", "chromatic", "vignette"], ["embers", "vignette"]],
        "transitions": ["crossfade", "whip-up", "flash", "cut"],
        "cameras": ["dolly-in", "pan-up", "crash-zoom", "dolly-out"],
    },
    "anime": {
        "style": "High-budget modern Japanese anime movie, crisp cel linework, dramatic neon lighting",
        "bed": "cyberpunk-pulse",
        "caption_style": "anime",
        "default_fx": [["rain", "vignette"], ["speedlines", "chromatic"], ["flash", "speedlines", "shake"], ["embers", "rain"]],
        "transitions": ["whip-left", "flash", "flash", "cut"],
        "cameras": ["pan-up", "crash-zoom", "crash-zoom", "dolly-out"],
    },
    "cartoon90s": {
        "style": "1994 hand-inked Saturday-morning TV cel animation, bold black outlines, painted gouache backgrounds",
        "bed": "cartoon-90s-funk",
        "caption_style": "cartoon90s",
        "default_fx": [["grain90s", "stars"], ["grain90s", "shake"], ["flash", "speedlines", "grain90s"], ["stars", "grain90s"]],
        "transitions": ["cut", "whip-up", "flash", "cut"],
        "cameras": ["dolly-in", "crash-zoom", "pan-up", "dolly-out"],
    },
    "documentary": {
        "style": "Editorial 4K documentary cinematography, rich natural light, crisp architectural framing",
        "bed": "imax-drone",
        "caption_style": "hormozi",
        "default_fx": [["vignette"], ["vignette"], ["embers", "vignette"], ["vignette"]],
        "transitions": ["crossfade", "crossfade", "whip-left", "cut"],
        "cameras": ["dolly-in", "pan-right", "pan-up", "dolly-out"],
    },
    "noir": {
        "style": "Sin City meets Hellboy high-contrast graphic-novel ink chiaroscuro with stark crimson accents",
        "bed": "cyberpunk-pulse",
        "caption_style": "anime",
        "default_fx": [["rain", "vignette"], ["grain90s", "vignette"], ["flash", "shake", "chromatic"], ["rain", "vignette"]],
        "transitions": ["cut", "whip-left", "flash", "cut"],
        "cameras": ["pan-down", "dutch-tilt", "crash-zoom", "dolly-out"],
    },
    "product": {
        "style": "Ultra-clean commercial studio product photography, crisp specular reflections, bold color backdrop",
        "bed": "cyberpunk-pulse",
        "caption_style": "hormozi",
        "default_fx": [["vignette"], ["flash", "chromatic"], ["stars", "vignette"], ["vignette"]],
        "transitions": ["whip-left", "flash", "whip-right", "cut"],
        "cameras": ["dolly-in", "crash-zoom", "orbit-sway", "dolly-out"],
    },
    "comedy": {
        "style": "Vibrant expressive stylized illustration, punchy comedic staging, crisp lighting",
        "bed": "cartoon-90s-funk",
        "caption_style": "hormozi",
        "default_fx": [["stars"], ["shake"], ["flash", "speedlines"], ["stars"]],
        "transitions": ["cut", "whip-right", "flash", "cut"],
        "cameras": ["dolly-in", "crash-zoom", "pan-up", "dolly-out"],
    },
}

ASPECT_DIMS = {
    "9:16": (540, 960),
    "16:9": (960, 540),
    "1:1": (720, 720),
}

SHOT_GRAMMAR = [
    ("Hook · Extreme Low-Angle Wide", "wide establishing shot introducing the world and tension"),
    ("Setup · Medium Over-the-Shoulder", "medium shot framing subject and immediate stakes"),
    ("Turn · Dutch-Tilt Close-Up", "tight dramatic close-up focusing on expression or key detail"),
    ("Escalation · Sweeping Tracking Angle", "dynamic diagonal perspective revealing scale or obstacle"),
    ("Climax · Foreshortened Action Peak", "explosive high-energy peak frame directed toward the lens"),
    ("Resolution · Hero Pull-Back Silhouette", "iconic backlit aftermath / cliffhanger hero composition"),
]


def _find_skill_script(skill_name: str, script_name: str) -> Optional[Path]:
    candidates = [
        Path.home() / ".agents" / "skills" / skill_name / "scripts" / script_name,
        Path.home() / "Documents" / "Projects" / skill_name / "scripts" / script_name,
        Path.home() / ".gemini" / "config" / "skills" / skill_name / "scripts" / script_name,
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def _tts_macos_say(text: str, out_wav: Path, voice: str = "Samantha", rate: int = 185) -> None:
    if not shutil.which("say"):
        raise RuntimeError("macOS `say` binary not found. Use --backend elevenlabs or gemini-tts.")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dir_say_") as tmp:
        aiff = Path(tmp) / "line.aiff"
        cmd = ["say", "-v", voice, "-r", str(rate), "-o", str(aiff), text]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            # Fallback to default system voice if named voice isn't installed
            subprocess.run(["say", "-r", str(rate), "-o", str(aiff), text], check=True, capture_output=True)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(aiff), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
            check=True,
            capture_output=True,
        )


def _tts_elevenlabs(text: str, out_wav: Path, voice_id: str, model_id: str = "eleven_multilingual_v2") -> None:
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set.")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps(
        {
            "text": text,
            "model_id": model_id,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.80, "style": 0.35},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        mp3_bytes = resp.read()

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dir_11l_") as tmp:
        mp3 = Path(tmp) / "line.mp3"
        mp3.write_bytes(mp3_bytes)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
            check=True,
            capture_output=True,
        )


def _tts_gemini(text: str, out_wav: Path, voice_name: str = "Kore", style_prompt: str = "") -> None:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")
    model = "gemini-2.5-flash-preview-tts"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    spoken = f"{style_prompt}: {text}" if style_prompt else text
    body = {
        "contents": [{"parts": [{"text": spoken}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}
            },
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    inline = data["candidates"][0]["content"]["parts"][0]["inlineData"]
    raw_pcm = base64.b64decode(inline["data"])
    mime = inline.get("mimeType", "audio/L16;rate=24000")

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dir_gtts_") as tmp:
        raw_f = Path(tmp) / "raw.pcm"
        raw_f.write_bytes(raw_pcm)
        if "L16" in mime or "pcm" in mime.lower():
            subprocess.run(
                ["ffmpeg", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(raw_f), "-ar", "48000", "-ac", "2", str(out_wav)],
                check=True,
                capture_output=True,
            )
        else:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(raw_f), "-ar", "48000", "-ac", "2", str(out_wav)],
                check=True,
                capture_output=True,
            )


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

def cmd_doctor(_args: argparse.Namespace) -> None:
    nb_vid = _find_skill_script("nano-banana-video", "nb3_video.py")
    sfx = _find_skill_script("short-film-sfx", "sfx_studio.py")
    cb = _find_skill_script("nano-banana-character-bible", "char_bible.py")
    ff = shutil.which("ffmpeg")
    say = shutil.which("say")
    el_key = bool(os.environ.get("ELEVENLABS_API_KEY"))
    gm_key = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))

    print("short-film-director doctor:")
    rows = [
        ("python", True, sys.version.split()[0]),
        ("ffmpeg", ff is not None, ff or "brew install ffmpeg"),
        ("nano-banana-video", nb_vid is not None, str(nb_vid) if nb_vid else "install: npx skills add mastas3/nano-banana-video"),
        ("short-film-sfx", sfx is not None, str(sfx) if sfx else "install: npx skills add mastas3/short-film-sfx"),
        ("character-bible", cb is not None, str(cb) if cb else "optional: npx skills add mastas3/nano-banana-character-bible"),
        ("voice:elevenlabs", el_key, "ELEVENLABS_API_KEY set" if el_key else "unset (optional)"),
        ("voice:gemini-tts", gm_key, "GEMINI_API_KEY set" if gm_key else "unset (optional)"),
        ("voice:macos-say", say is not None, say or "macOS only (zero-key offline narrator)"),
    ]
    for name, ok, detail in rows:
        req = name in {"python", "ffmpeg", "nano-banana-video", "short-film-sfx"}
        tag = "OK  " if ok else ("FAIL" if req else "INFO")
        print(f"  [{tag}] {name:<20} {detail}")


def cmd_plan(args: argparse.Namespace) -> None:
    """Create a multi-shot 4-act episode blueprint (episode.json) for any genre & duration."""
    preset = GENRE_PRESETS[args.genre]
    w, h = ASPECT_DIMS[args.aspect]
    dur = max(4.0, float(args.duration))

    # Target ~2.5s–3.5s per shot unless explicitly set via --shots
    n_shots = args.shots if args.shots > 0 else max(3, min(20, int(round(dur / 2.8))))
    shot_dur = round(dur / n_shots, 2)

    cast_locks: List[str] = []
    cast_refs: Dict[str, str] = {}
    for bp in args.bible:
        bpath = Path(bp).expanduser().resolve()
        if bpath.is_dir():
            bpath = bpath / "bible.json"
        if bpath.exists():
            bdata = json.loads(bpath.read_text(encoding="utf-8"))
            tokens = ", ".join(bdata.get("identity_tokens", []))
            palette = ", ".join(bdata.get("palette", [])[:5])
            cast_locks.append(f"{bdata.get('name', 'Lead')}: {tokens} (palette: {palette})")
            front = bdata.get("refs", {}).get("turnaround", {}).get("front")
            if front:
                cast_refs[bdata.get("name", "Lead")] = str((bpath.parent / front).resolve())

    shots = []
    for i in range(n_shots):
        g_idx = min(len(SHOT_GRAMMAR) - 1, int(round(i * (len(SHOT_GRAMMAR) - 1) / max(1, n_shots - 1))))
        beat_label, framing = SHOT_GRAMMAR[g_idx]
        cam = preset["cameras"][i % len(preset["cameras"])]
        fx = list(preset["default_fx"][i % len(preset["default_fx"])])
        trans = preset["transitions"][i % len(preset["transitions"])] if i < n_shots - 1 else "cut"

        lock_clause = f" Cast lock: {' | '.join(cast_locks)}." if cast_locks else ""
        shots.append(
            {
                "id": f"shot_{i + 1:02d}",
                "beat": beat_label,
                "image": f"frames/shot_{i + 1:02d}.jpg",
                "duration": shot_dur,
                "camera": cam,
                "fx": fx,
                "transition": trans,
                "speaker": "Narrator",
                "narration": f"[Beat {i + 1}: write punchy 6–12 word spoken line for '{args.topic}']",
                "prompt": (
                    f"{args.aspect} vertical film still ({preset['style']}, NO text, NO borders). "
                    f"{beat_label}: {framing} about '{args.topic}'.{lock_clause}"
                ),
            }
        )

    episode = {
        "title": args.title or args.topic.title(),
        "topic": args.topic,
        "genre": args.genre,
        "aspect": args.aspect,
        "width": w,
        "height": h,
        "fps": args.fps,
        "target_duration": dur,
        "target_frames": int(round(dur * args.fps)),
        "caption_style": args.caption_style or preset["caption_style"],
        "music_bed": preset["bed"],
        "cast_references": cast_refs,
        "voices": {
            "Narrator": {
                "macos_say": "Daniel",
                "gemini_tts": "Kore",
                "elevenlabs_voice_id": "21m00Tcm4TlvDq8ikWAM",
            }
        },
        "shots": shots,
    }

    out = Path(args.output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(episode, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Planned '{episode['title']}' ({args.genre}, {args.aspect}, {n_shots} shots, "
        f"target {dur:.1f}s / {episode['target_frames']} frames) -> {out}"
    )


def cmd_narrate(args: argparse.Namespace) -> None:
    """Synthesize narration/dialogue lines, stitch master voice track, retime shots & generate captions.json."""
    ep_path = Path(args.episode).expanduser().resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    out_dir = Path(args.audio_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    backend = args.backend
    if backend == "auto":
        if os.environ.get("ELEVENLABS_API_KEY"):
            backend = "elevenlabs"
        elif os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
            backend = "gemini-tts"
        elif shutil.which("say"):
            backend = "macos-say"
        else:
            print("ERROR: No voice backend available. Set ELEVENLABS_API_KEY / GEMINI_API_KEY or use macOS.", file=sys.stderr)
            sys.exit(1)

    voices_cfg = ep.get("voices", {})
    pad_s = float(args.pause)
    cur_t = 0.0
    captions = []
    line_segments: List[Tuple[Path, float, float]] = []

    for idx, shot in enumerate(ep.get("shots", []), 1):
        line = str(shot.get("narration", "")).strip()
        speaker = str(shot.get("speaker", "Narrator")).strip()
        vcfg = voices_cfg.get(speaker, voices_cfg.get("Narrator", {}))
        line_wav = out_dir / f"line_{idx:02d}.wav"

        if line:
            if backend == "elevenlabs":
                _tts_elevenlabs(line, line_wav, voice_id=vcfg.get("elevenlabs_voice_id", "21m00Tcm4TlvDq8ikWAM"))
            elif backend == "gemini-tts":
                _tts_gemini(line, line_wav, voice_name=vcfg.get("gemini_tts", "Kore"), style_prompt=vcfg.get("style_prompt", ""))
            elif backend == "macos-say":
                _tts_macos_say(line, line_wav, voice=vcfg.get("macos_say", "Daniel"), rate=int(vcfg.get("rate", 185)))
            else:
                raise ValueError(f"Unsupported backend: {backend}")

            spoken_dur = _wav_duration(line_wav)
            shot_dur = round(max(float(shot.get("min_duration", 1.2)), spoken_dur + pad_s), 3)
            captions.append({
                "start": round(cur_t + 0.05, 3),
                "end": round(cur_t + spoken_dur + 0.05, 3),
                "speaker": speaker,
                "text": line,
            })
            line_segments.append((line_wav, cur_t + 0.05, spoken_dur))
        else:
            shot_dur = float(shot.get("duration", 1.5))

        shot["duration"] = shot_dur
        cur_t += shot_dur

    # Build full timeline stereo dialogue_master.wav aligned to exact shot timestamps
    sr = 48000
    total_samples = max(sr, int(round((cur_t + 0.3) * sr)))
    import numpy as np
    master = np.zeros((total_samples, 2), dtype=np.float32)
    for wav_p, start_s, _dur in line_segments:
        with wave.open(str(wav_p), "rb") as wf:
            frames = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            if wf.getnchannels() == 1:
                frames = np.stack([frames, frames], axis=-1)
            else:
                frames = frames.reshape(-1, 2)
        i0 = int(round(start_s * sr))
        i1 = min(total_samples, i0 + len(frames))
        if i1 > i0:
            master[i0:i1] += frames[: i1 - i0]

    peak = float(np.max(np.abs(master))) + 1e-7
    if peak > 0.9:
        master = master / peak * 0.9

    master_wav = out_dir / "dialogue_master.wav"
    pcm = np.clip(master * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(master_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    ep["dialogue_wav"] = str(master_wav)
    ep["captions_json"] = str(out_dir / "captions.json")
    ep["retimed_duration"] = round(cur_t, 3)

    (out_dir / "captions.json").write_text(json.dumps({"segments": captions}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ep_path.write_text(json.dumps(ep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Synthesized {len(line_segments)} lines via '{backend}' ({cur_t:.2f}s total) -> {master_wav}")


def cmd_assemble(args: argparse.Namespace) -> None:
    """Run the complete pipeline: cinema video + captions + synced SFX/music + narration 3-bus master."""
    nb_vid = _find_skill_script("nano-banana-video", "nb3_video.py")
    sfx_cli = _find_skill_script("short-film-sfx", "sfx_studio.py")
    if not nb_vid or not sfx_cli:
        print("ERROR: Requires both `nano-banana-video` and `short-film-sfx` skills installed.", file=sys.stderr)
        sys.exit(1)

    ep_path = Path(args.episode).expanduser().resolve()
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    out_mp4 = Path(args.output).expanduser().resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    cap_style = args.caption_style or ep.get("caption_style", "hormozi")
    captions_path = args.captions or ep.get("captions_json", "")
    dialogue_wav = args.dialogue or ep.get("dialogue_wav", "")

    with tempfile.TemporaryDirectory(prefix="dir_assemble_") as tmp:
        tdir = Path(tmp)
        silent_mp4 = tdir / "visuals.mp4"
        sfx_wav = tdir / "sfx_bed.wav"

        # 1. Render multi-shot cinema visuals + optional captions
        cin_cmd = [sys.executable, str(nb_vid), "cinema", str(ep_path), "-o", str(silent_mp4)]
        if args.total_duration > 0:
            cin_cmd += ["--total-duration", str(args.total_duration)]
        if args.target_frames > 0:
            cin_cmd += ["--target-frames", str(args.target_frames)]
        if captions_path and not args.no_captions and Path(captions_path).exists():
            cin_cmd += ["--captions", str(captions_path), "--caption-style", cap_style]
        if args.gif:
            cin_cmd += ["--gif", str(Path(args.gif).expanduser().resolve()), "--gif-width", str(args.gif_width), "--gif-fps", str(args.gif_fps)]
        subprocess.run(cin_cmd, check=True)

        # 2. Synthesize synced Foley + genre backing bed via short-film-sfx
        sfx_cmd = [sys.executable, str(sfx_cli), "render", str(ep_path), "--wav", str(sfx_wav)]
        if ep.get("music_bed"):
            sfx_cmd += ["--bed", ep["music_bed"]]
        if args.preview_png:
            sfx_cmd += ["--preview-png", str(Path(args.preview_png).expanduser().resolve())]
        subprocess.run(sfx_cmd, check=True)

        # 3. 3-Bus Audio Master: duck SFX+Music cleanly underneath Narration/Dialogue when present
        if dialogue_wav and Path(dialogue_wav).exists():
            mux_cmd = [
                "ffmpeg", "-y",
                "-i", str(silent_mp4),
                "-i", str(dialogue_wav),
                "-i", str(sfx_wav),
                "-filter_complex",
                "[1:a]volume=1.15,asplit=2[vox_mix][vox_sc];[2:a]volume=0.45[bg];[bg][vox_sc]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=280[bg_duck];[vox_mix][bg_duck]amix=inputs=2:duration=longest:dropout_transition=2,alimiter=limit=0.92[aout]",
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-shortest", "-movflags", "+faststart",
                str(out_mp4),
            ]
        else:
            mux_cmd = [
                "ffmpeg", "-y",
                "-i", str(silent_mp4),
                "-i", str(sfx_wav),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-shortest", "-movflags", "+faststart",
                str(out_mp4),
            ]
        res = subprocess.run(mux_cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print("FFmpeg master mux error:\n" + res.stderr, file=sys.stderr)
            sys.exit(res.returncode)

    print(f"Assembled final short film ({'with narration + ' if dialogue_wav else ''}SFX + captions={not args.no_captions}) -> {out_mp4}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="General-purpose Short-Film Director CLI (15s–60s Reels/Shorts).")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor", help="Check companion skills, ffmpeg, and voice backends").set_defaults(func=cmd_doctor)

    p_pl = sub.add_parser("plan", help="Generate a paced 4-act episode.json blueprint for any genre & duration")
    p_pl.add_argument("--topic", required=True, help="Story premise, product brief, or explainer topic")
    p_pl.add_argument("--title", default="")
    p_pl.add_argument("--genre", choices=list(GENRE_PRESETS.keys()), default="cinematic")
    p_pl.add_argument("--duration", type=float, default=30.0, help="Target runtime in seconds (e.g. 15, 30, 60)")
    p_pl.add_argument("--shots", type=int, default=0, help="Override shot count (auto-calculated if 0)")
    p_pl.add_argument("--aspect", choices=list(ASPECT_DIMS.keys()), default="9:16")
    p_pl.add_argument("--fps", type=int, default=24)
    p_pl.add_argument("--caption-style", default="")
    p_pl.add_argument("--bible", action="append", default=[], help="Optional character bible dir or bible.json (repeatable)")
    p_pl.add_argument("-o", "--output", required=True)
    p_pl.set_defaults(func=cmd_plan)

    p_nr = sub.add_parser("narrate", help="Synthesize narrator/dialogue lines, retime shots & generate captions.json")
    p_nr.add_argument("episode", help="Path to episode.json")
    p_nr.add_argument("audio_dir", help="Output folder for per-line WAVs, dialogue_master.wav & captions.json")
    p_nr.add_argument("--backend", choices=["auto", "elevenlabs", "gemini-tts", "macos-say"], default="auto")
    p_nr.add_argument("--pause", type=float, default=0.35, help="Breathing pause (seconds) added after each spoken line")
    p_nr.set_defaults(func=cmd_narrate)

    p_as = sub.add_parser("assemble", help="Render visuals, burn captions, synthesize Foley/music & master 3-bus audio")
    p_as.add_argument("episode", help="Path to episode.json")
    p_as.add_argument("-o", "--output", required=True)
    p_as.add_argument("--total-duration", type=float, default=0.0)
    p_as.add_argument("--target-frames", type=int, default=0)
    p_as.add_argument("--captions", default="")
    p_as.add_argument("--caption-style", default="")
    p_as.add_argument("--no-captions", action="store_true")
    p_as.add_argument("--dialogue", default="")
    p_as.add_argument("--preview-png", default="")
    p_as.add_argument("--gif", default="")
    p_as.add_argument("--gif-width", type=int, default=260)
    p_as.add_argument("--gif-fps", type=int, default=12)
    p_as.set_defaults(func=cmd_assemble)

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
