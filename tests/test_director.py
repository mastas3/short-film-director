"""Deterministic unit & integration tests for scripts/director.py."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "director.py"


def run_cli(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True,
        text=True,
        check=check,
    )


class TestDirector(unittest.TestCase):
    def test_doctor_and_plan(self) -> None:
        doc = run_cli("doctor")
        self.assertIn("short-film-director doctor:", doc.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            ep = Path(tmp) / "episode.json"
            run_cli(
                "plan",
                "--topic", "How ancient libraries hid star maps",
                "--genre", "documentary",
                "--duration", "30",
                "--aspect", "9:16",
                "-o", str(ep),
            )
            data = json.loads(ep.read_text())
            self.assertEqual(data["genre"], "documentary")
            self.assertEqual(data["target_frames"], 720)
            self.assertGreaterEqual(len(data["shots"]), 8)

    def test_narrate_and_assemble_end_to_end(self) -> None:
        if not shutil.which("say"):
            self.skipTest("macOS `say` not present for offline TTS test")
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            frames_dir = tdir / "frames"
            frames_dir.mkdir()
            for i in range(1, 3):
                Image.new("RGB", (240, 426), (25 * i, 35, 70)).save(frames_dir / f"shot_{i:02d}.jpg", "JPEG")

            ep = tdir / "episode.json"
            ep.write_text(
                json.dumps(
                    {
                        "title": "Test Reel",
                        "genre": "cinematic",
                        "width": 240,
                        "height": 426,
                        "fps": 12,
                        "caption_style": "hormozi",
                        "music_bed": "imax-drone",
                        "voices": {"Narrator": {"macos_say": "Samantha", "rate": 210}},
                        "shots": [
                            {"image": "frames/shot_01.jpg", "duration": 1.5, "camera": "dolly-in", "fx": ["vignette"], "transition": "flash", "speaker": "Narrator", "narration": "A hidden portal opens."},
                            {"image": "frames/shot_02.jpg", "duration": 1.5, "camera": "dolly-out", "fx": ["embers"], "transition": "cut", "speaker": "Narrator", "narration": "Step inside."},
                        ],
                    }
                )
            )
            run_cli("narrate", str(ep), str(tdir / "audio"), "--backend", "macos-say", "--pause", "0.2")
            out_mp4 = tdir / "final.mp4"
            run_cli("assemble", str(ep), "-o", str(out_mp4))
            self.assertTrue(out_mp4.exists() and out_mp4.stat().st_size > 3000)

            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1", str(out_mp4)],
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(probe.stdout.strip(), "aac")


if __name__ == "__main__":
    unittest.main()
