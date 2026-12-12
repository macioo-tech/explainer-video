#!/usr/bin/env python3
"""Procedural SFX + voice-ducked ambient bed + -14 LUFS broadcast mastering.

Zero external Python dependencies — uses Python stdlib + FFmpeg only.
"""

from __future__ import annotations

import argparse
import array
import json
import math
import random
import subprocess
import sys
import wave
from pathlib import Path

SAMPLE_RATE = 48000

# Style-tuned warm chord palettes (Hz): [root, fifth, octave, ninth]
STYLE_CHORDS = {
    "midnight-tech":   [110.00, 164.81, 220.00, 246.94],  # A2 minor/add9 airy synth
    "editorial-paper": [130.81, 196.00, 261.63, 293.66],  # C3 warm acoustic add9
    "bold-kinetic":    [98.00,  146.83, 196.00, 220.00],  # G2 grounded punchy fifth
    "clean-studio":    [146.83, 220.00, 293.66, 329.63],  # D3 bright studio pad
}


def read_mono_wav(path: Path) -> tuple[list[float], int]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw != 2:
        raise ValueError(f"Expected 16-bit PCM WAV, got {sw * 8}-bit")
    ints = array.array("h")
    ints.frombytes(raw)
    if nch == 1:
        return [s / 32768.0 for s in ints], sr
    mono = []
    for i in range(0, len(ints), nch):
        mono.append(sum(ints[i : i + nch]) / (nch * 32768.0))
    return mono, sr


def write_mono_wav(path: Path, samples: list[float], sr: int = SAMPLE_RATE) -> None:
    clamped = array.array("h", (max(-32767, min(32767, int(round(s * 32767.0)))) for s in samples))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(clamped.tobytes())


def add_sfx(buf: list[float], start_sec: float, mood: str, sr: int = SAMPLE_RATE) -> None:
    """Mix a subtle, studio-clean procedural transition hit at start_sec."""
    idx0 = max(0, int(round(start_sec * sr)))
    rng = random.Random(int(start_sec * 1000) + len(mood))

    if mood == "punch":
        dur = 0.24
        n = int(dur * sr)
        for i in range(n):
            pos = idx0 + i
            if pos >= len(buf):
                break
            t = i / sr
            freq = 92.0 * math.exp(-t * 9.0) + 38.0
            env = math.sin(min(1.0, t / 0.008) * math.pi * 0.5) * math.exp(-t * 14.0)
            snap = (rng.uniform(-1, 1) * math.exp(-t * 48.0)) * 0.12
            buf[pos] += (math.sin(2 * math.pi * freq * t) * 0.20 + snap) * env

    elif mood == "tension":
        dur = 0.36
        n = int(dur * sr)
        for i in range(n):
            pos = idx0 + i
            if pos >= len(buf):
                break
            t = i / sr
            env = math.sin(min(1.0, t / 0.03) * math.pi * 0.5) * math.exp(-t * 7.5)
            tone = 0.14 * math.sin(2 * math.pi * 68.0 * t) + 0.06 * math.sin(2 * math.pi * 136.0 * t)
            buf[pos] += tone * env

    elif mood == "reveal":
        dur = 0.55
        n = int(dur * sr)
        freqs = (523.25, 659.25, 783.99, 1174.66)
        for i in range(n):
            pos = idx0 + i
            if pos >= len(buf):
                break
            t = i / sr
            env = (1.0 - math.exp(-t * 90.0)) * math.exp(-t * 6.5)
            sig = sum(math.sin(2 * math.pi * f * t) / (k + 1.4) for k, f in enumerate(freqs))
            buf[pos] += sig * 0.055 * env

    elif mood == "resolve":
        dur = 0.90
        n = int(dur * sr)
        freqs = (220.0, 329.63, 440.0, 493.88)
        for i in range(n):
            pos = idx0 + i
            if pos >= len(buf):
                break
            t = i / sr
            env = math.sin(min(1.0, t / 0.14) * math.pi * 0.5) * math.exp(-t * 3.2)
            sig = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
            buf[pos] += sig * 0.09 * env

    else:  # flow: gentle filtered air whoosh
        dur = 0.28
        n = int(dur * sr)
        lp = 0.0
        for i in range(n):
            pos = idx0 + i
            if pos >= len(buf):
                break
            t = i / sr
            u = t / dur
            env = math.sin(u * math.pi) ** 1.6
            alpha = 0.02 + 0.10 * math.sin(u * math.pi)
            lp += alpha * (rng.uniform(-1, 1) - lp)
            buf[pos] += lp * 0.14 * env


def synthesize_ambient_bed(
    n_samples: int,
    speech_windows: list[tuple[float, float]],
    style: str,
    sr: int = SAMPLE_RATE,
) -> list[float]:
    """Generate a subtle, warm voice-ducked ambient chord pad."""
    chord = STYLE_CHORDS.get(style, STYLE_CHORDS["midnight-tech"])
    bed = [0.0] * n_samples
    total_sec = n_samples / float(sr)

    # Precompute coarse speech activity mask at 50 Hz (20ms bins) for smooth ducking
    hop = sr // 50
    n_bins = (n_samples + hop - 1) // hop
    active = [0.0] * n_bins
    for s, e in speech_windows:
        b0 = max(0, int((s - 0.08) * 50))
        b1 = min(n_bins, int((e + 0.12) * 50))
        for b in range(b0, b1):
            active[b] = 1.0

    # Smooth ducking envelope (1.0 during gaps, 0.34 under speech)
    gain_bins = [1.0] * n_bins
    cur = 0.5
    for b in range(n_bins):
        target = 0.34 if active[b] > 0.5 else 1.0
        cur += 0.14 * (target - cur)
        gain_bins[b] = cur

    two_pi = 2.0 * math.pi
    f0, f1, f2, f3 = chord
    for i in range(n_samples):
        t = i / sr
        fade_in = min(1.0, t / 1.2)
        fade_out = min(1.0, max(0.0, (total_sec - t) / 1.4))
        sway = 0.85 + 0.15 * math.sin(two_pi * 0.18 * t)
        pad = (
            0.38 * math.sin(two_pi * f0 * t)
            + 0.26 * math.sin(two_pi * (f1 * 1.001) * t + 0.6)
            + 0.22 * math.sin(two_pi * (f2 * 0.999) * t + 1.3)
            + 0.14 * math.sin(two_pi * f3 * t + 2.1)
        )
        duck = gain_bins[min(n_bins - 1, i // hop)]
        bed[i] = pad * 0.055 * sway * duck * fade_in * fade_out
    return bed


def master_lufs(src_wav: Path, dst_wav: Path) -> None:
    """Normalize combined mix to -14 LUFS / -1.5 dBTP via FFmpeg loudnorm."""
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_wav),
        "-af", "highpass=f=65,loudnorm=I=-14:TP=-1.5:LRA=11",
        "-ar", str(SAMPLE_RATE),
        "-ac", "2",
        "-c:a", "pcm_s16le",
        str(dst_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg loudnorm failed: {res.stderr.strip()}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Mix narration with subtle procedural SFX, ducked ambient bed, and -14 LUFS master.")
    ap.add_argument("--timeline", required=True, help="Path to timeline.json")
    ap.add_argument("--narration", required=True, help="Path to narration.wav")
    ap.add_argument("--out", required=True, help="Output mastered WAV path (e.g. master.wav)")
    ap.add_argument("--style", default="", help="Override style chord palette")
    ap.add_argument("--no-music", action="store_true", help="Disable ambient music bed")
    ap.add_argument("--no-sfx", action="store_true", help="Disable beat transition SFX")
    args = ap.parse_args()

    tl = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
    narration, sr = read_mono_wav(Path(args.narration))
    style = args.style or tl.get("style", "midnight-tech")
    mix = list(narration)

    if not args.no_music:
        speech_windows = [
            (float(b["start"]), float(b.get("speech_end", b["end"])))
            for b in tl.get("beats", [])
        ]
        bed = synthesize_ambient_bed(len(mix), speech_windows, style, sr)
        for i in range(len(mix)):
            mix[i] += bed[i]

    if not args.no_sfx:
        for b in tl.get("beats", []):
            add_sfx(mix, max(0.0, float(b["start"]) - 0.04), str(b.get("mood", "flow")), sr)

    # Soft limiter before loudnorm to avoid clipping peaks
    for i, s in enumerate(mix):
        if abs(s) > 0.92:
            mix[i] = math.tanh(s)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_mix = out_path.with_suffix(".pre_master.wav")
    write_mono_wav(raw_mix, mix, sr)
    master_lufs(raw_mix, out_path)
    raw_mix.unlink(missing_ok=True)

    print(f"[audio_mix] mastered {out_path} (style={style}, music={not args.no_music}, sfx={not args.no_sfx}, target=-14 LUFS)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
