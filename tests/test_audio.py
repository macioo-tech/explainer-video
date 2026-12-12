#!/usr/bin/env python3
"""Unit tests for tts_align.py and audio_mix.py."""

import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"


class AudioPipelineTests(unittest.TestCase):
    def test_tts_align_espeak_and_audio_mix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            beats_path = tdir / "beats.json"
            beats_path.write_text(json.dumps({
                "title": "Test Video",
                "style": "midnight-tech",
                "aspect": "16:9",
                "beats": [
                    {"id": "hook", "mood": "punch", "text": "Encryption turns readable text into locked math."},
                    {"id": "payoff", "mood": "resolve", "text": "Only the matching key unlocks the message."},
                ],
            }), encoding="utf-8")

            audio_dir = tdir / "audio"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS / "tts_align.py"),
                 "--input", str(beats_path),
                 "--out-dir", str(audio_dir),
                 "--engine", "espeak"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)

            tl_path = audio_dir / "timeline.json"
            tl_js = audio_dir / "timeline.js"
            nar_wav = audio_dir / "narration.wav"
            self.assertTrue(tl_path.is_file())
            self.assertTrue(tl_js.is_file())
            self.assertTrue(nar_wav.is_file())

            tl = json.loads(tl_path.read_text(encoding="utf-8"))
            self.assertEqual(len(tl["beats"]), 2)
            self.assertGreaterEqual(len(tl["words"]), 10)
            self.assertGreater(tl["duration"], 2.0)
            # Monotonic word timestamps
            for i in range(1, len(tl["words"])):
                self.assertGreaterEqual(tl["words"][i]["start"], tl["words"][i - 1]["start"])

            master_wav = audio_dir / "master.wav"
            mix_res = subprocess.run(
                [sys.executable, str(SCRIPTS / "audio_mix.py"),
                 "--timeline", str(tl_path),
                 "--narration", str(nar_wav),
                 "--out", str(master_wav)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(mix_res.returncode, 0, msg=mix_res.stderr)
            self.assertTrue(master_wav.is_file())
            with wave.open(str(master_wav), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 2)
                self.assertEqual(wf.getframerate(), 48000)
                self.assertGreater(wf.getnframes(), 48000)


if __name__ == "__main__":
    unittest.main()
