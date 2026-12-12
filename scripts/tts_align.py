#!/usr/bin/env python3
"""Pluggable narration TTS + word-level alignment -> narration.wav, timeline.json, timeline.js.

Supports:
  - kokoro     : Local offline neural TTS via kokoro-onnx (set KOKORO_MODEL & KOKORO_VOICES)
  - edge       : Free neural TTS via edge-tts with native word-boundary timestamps
  - openai     : Optional BYOK via OPENAI_API_KEY (never logged or saved)
  - elevenlabs : Optional BYOK via ELEVENLABS_API_KEY (never logged or saved)
  - espeak     : Offline zero-model fallback via espeak-ng / espeak
  - file       : Bring-your-own narration WAV/MP3 (--audio-file path)
  - auto       : Picks best available engine (kokoro -> edge -> openai -> elevenlabs -> espeak)
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path
from typing import Any

SAMPLE_RATE = 48000


def run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {res.stderr.strip()}")


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def to_standard_wav(src: Path, dst: Path) -> float:
    run_ffmpeg(["-i", str(src), "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(dst)])
    return wav_duration(dst)


def tokenize_words(text: str) -> list[str]:
    return [tok for tok in re.findall(r"\S+", text.strip()) if tok]


def estimate_word_timings(text: str, start_sec: float, duration_sec: float, beat_id: str) -> list[dict[str, Any]]:
    """Distribute word timestamps proportionally by syllable-like weight + punctuation pauses."""
    tokens = tokenize_words(text)
    if not tokens or duration_sec <= 0:
        return []
    weights = []
    for tok in tokens:
        clean = re.sub(r"[^A-Za-z0-9]", "", tok)
        w = max(2.0, float(len(clean)))
        if re.search(r"[.?!]$", tok):
            w += 3.2
        elif re.search(r"[,;:\u2014]$", tok):
            w += 1.6
        weights.append(w)
    total_w = sum(weights)
    cursor = start_sec
    out: list[dict[str, Any]] = []
    for tok, w in zip(tokens, weights):
        seg = duration_sec * (w / total_w)
        out.append({
            "word": tok,
            "start": round(cursor, 3),
            "end": round(cursor + seg * 0.94, 3),
            "beat_id": beat_id,
        })
        cursor += seg
    return out


def find_kokoro_files() -> tuple[str, str]:
    model = os.environ.get("KOKORO_MODEL", "")
    voices = os.environ.get("KOKORO_VOICES", "")
    if model and voices and Path(model).is_file() and Path(voices).is_file():
        return model, voices
    cache_dir = Path.home() / ".cache" / "video-explainer" / "kokoro"
    for candidate in ("kokoro-v1.0.onnx", "kokoro-v1.0.int8.onnx", "kokoro-v1.0.fp16.onnx"):
        m = cache_dir / candidate
        v = cache_dir / "voices-v1.0.bin"
        if m.is_file() and v.is_file():
            return str(m), str(v)
    return "", ""


def detect_engine() -> str:
    m, v = find_kokoro_files()
    if importlib.util.find_spec("kokoro_onnx") and m and v:
        return "kokoro"
    if importlib.util.find_spec("edge_tts"):
        return "edge"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("ELEVENLABS_API_KEY"):
        return "elevenlabs"
    if shutil.which("espeak-ng") or shutil.which("espeak"):
        return "espeak"
    raise RuntimeError(
        "No TTS engine available. Install kokoro-onnx, edge-tts, or espeak-ng, or pass --engine file --audio-file <wav>."
    )


_KOKORO_CACHE: dict[tuple[str, str], Any] = {}


def synth_kokoro(text: str, out_wav: Path, voice: str, speed: float) -> tuple[float, list[dict[str, Any]] | None]:
    from kokoro_onnx import Kokoro
    import soundfile as sf

    model, voices = find_kokoro_files()
    if not (model and voices):
        raise RuntimeError("Set KOKORO_MODEL and KOKORO_VOICES (or place files in ~/.cache/video-explainer/kokoro).")
    key = (model, voices)
    kokoro = _KOKORO_CACHE.get(key)
    if kokoro is None:
        kokoro = Kokoro(model, voices)
        _KOKORO_CACHE[key] = kokoro
    samples, sr = kokoro.create(text, voice=voice or "af_heart", speed=speed, lang="en-us")
    raw_wav = out_wav.with_suffix(".raw.wav")
    sf.write(str(raw_wav), samples, sr)
    dur = to_standard_wav(raw_wav, out_wav)
    raw_wav.unlink(missing_ok=True)
    return dur, None


async def _edge_synth_async(text: str, out_mp3: Path, voice: str, rate: str) -> list[dict[str, Any]]:
    import edge_tts

    kwargs: dict[str, Any] = {"voice": voice or "en-US-AndrewNeural", "rate": rate}
    try:
        comm = edge_tts.Communicate(text, boundary="WordBoundary", **kwargs)
    except TypeError:
        comm = edge_tts.Communicate(text, **kwargs)
    words: list[dict[str, Any]] = []
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                st = chunk["offset"] / 10_000_000.0
                du = chunk["duration"] / 10_000_000.0
                words.append({"word": chunk["text"], "start": st, "end": st + du})
    return words


def synth_edge(text: str, out_wav: Path, voice: str, speed: float) -> tuple[float, list[dict[str, Any]] | None]:
    pct = int(round((speed - 1.0) * 100))
    rate = f"{pct:+d}%"
    tmp_mp3 = out_wav.with_suffix(".mp3")
    raw_words = asyncio.run(_edge_synth_async(text, tmp_mp3, voice, rate))
    dur = to_standard_wav(tmp_mp3, out_wav)
    tmp_mp3.unlink(missing_ok=True)
    return dur, raw_words if raw_words else None


def synth_openai(text: str, out_wav: Path, voice: str, speed: float) -> tuple[float, list[dict[str, Any]] | None]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is required for --engine openai.")
    payload = json.dumps({
        "model": os.environ.get("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
        "voice": voice or "coral",
        "input": text,
        "speed": speed,
        "response_format": "wav",
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/audio/speech",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    raw_wav = out_wav.with_suffix(".raw.wav")
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw_wav.write_bytes(resp.read())
    dur = to_standard_wav(raw_wav, out_wav)
    raw_wav.unlink(missing_ok=True)
    return dur, None


def synth_elevenlabs(text: str, out_wav: Path, voice: str, speed: float) -> tuple[float, list[dict[str, Any]] | None]:
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY environment variable is required for --engine elevenlabs.")
    voice_id = voice or os.environ.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    payload = json.dumps({
        "text": text,
        "model_id": os.environ.get("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2"),
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        data=payload,
        headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
        method="POST",
    )
    tmp_mp3 = out_wav.with_suffix(".mp3")
    with urllib.request.urlopen(req, timeout=60) as resp:
        tmp_mp3.write_bytes(resp.read())
    dur = to_standard_wav(tmp_mp3, out_wav)
    tmp_mp3.unlink(missing_ok=True)
    return dur, None


def synth_espeak(text: str, out_wav: Path, voice: str, speed: float) -> tuple[float, list[dict[str, Any]] | None]:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise RuntimeError("espeak-ng not found on PATH.")
    wpm = max(110, min(220, int(round(162 * speed))))
    raw_wav = out_wav.with_suffix(".raw.wav")
    cmd = [exe, "-v", voice or "en-us", "-s", str(wpm), "-p", "46", "-w", str(raw_wav), text]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"espeak failed: {res.stderr.strip()}")
    dur = to_standard_wav(raw_wav, out_wav)
    raw_wav.unlink(missing_ok=True)
    return dur, None


def write_silence(path: Path, sec: float) -> None:
    nframes = max(1, int(round(sec * SAMPLE_RATE)))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(b"\x00\x00" * nframes)


def concat_wavs(parts: list[Path], out_wav: Path) -> float:
    with wave.open(str(out_wav), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SAMPLE_RATE)
        for p in parts:
            with wave.open(str(p), "rb") as src:
                out.writeframes(src.readframes(src.getnframes()))
    return wav_duration(out_wav)


def build_from_audio_file(spec: dict[str, Any], audio_file: Path, out_dir: Path, end_hold: float) -> dict[str, Any]:
    narration_wav = out_dir / "narration.wav"
    total_speech = to_standard_wav(audio_file, narration_wav)
    if end_hold > 0:
        tail = out_dir / "_tail.wav"
        write_silence(tail, end_hold)
        raw_copy = out_dir / "_speech.wav"
        shutil.copy2(narration_wav, raw_copy)
        total_dur = concat_wavs([raw_copy, tail], narration_wav)
        tail.unlink(missing_ok=True)
        raw_copy.unlink(missing_ok=True)
    else:
        total_dur = total_speech

    beats = spec.get("beats", [])
    word_counts = [max(1, len(tokenize_words(b.get("display_text") or b["text"]))) for b in beats]
    sum_wc = sum(word_counts) or 1
    cursor = 0.0
    timeline_beats = []
    all_words = []
    for b, wc in zip(beats, word_counts):
        bdur = total_speech * (wc / sum_wc)
        bid = b["id"]
        disp = b.get("display_text") or b["text"]
        timeline_beats.append({
            "id": bid,
            "mood": b.get("mood", "flow"),
            "text": disp,
            "start": round(cursor, 3),
            "end": round(cursor + bdur, 3),
        })
        all_words.extend(estimate_word_timings(disp, cursor, bdur, bid))
        cursor += bdur

    return {
        "title": spec.get("title", "Explainer Video"),
        "style": spec.get("style", "midnight-tech"),
        "aspect": spec.get("aspect", "16:9"),
        "engine": "file",
        "duration": round(total_dur, 3),
        "end_hold": round(end_hold, 3),
        "beats": timeline_beats,
        "words": all_words,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Synthesize per-beat narration and word-level timeline.json.")
    ap.add_argument("--input", required=True, help="Path to beats.json")
    ap.add_argument("--out-dir", required=True, help="Output directory for narration.wav & timeline.json")
    ap.add_argument("--engine", default="auto", choices=["auto", "kokoro", "edge", "openai", "elevenlabs", "espeak", "file"])
    ap.add_argument("--voice", default="", help="Optional engine-specific voice identifier")
    ap.add_argument("--speed", type=float, default=1.0, help="Speech rate multiplier (default: 1.0)")
    ap.add_argument("--gap", type=float, default=0.34, help="Pause between beats in seconds (default: 0.34)")
    ap.add_argument("--lead-in", type=float, default=0.22, help="Initial lead-in silence in seconds (default: 0.22)")
    ap.add_argument("--end-hold", type=float, default=0.95, help="Resolved visual hold after final word (default: 0.95)")
    ap.add_argument("--audio-file", default="", help="Existing narration audio path when --engine file")
    args = ap.parse_args()

    spec = json.loads(Path(args.input).read_text(encoding="utf-8"))
    beats = spec.get("beats", [])
    if not beats:
        raise ValueError("beats.json must contain a non-empty 'beats' array.")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_dir / "_clips"
    tmp_dir.mkdir(exist_ok=True)

    engine = detect_engine() if args.engine == "auto" else args.engine

    if engine == "file":
        if not args.audio_file:
            raise ValueError("--audio-file is required when --engine file")
        timeline = build_from_audio_file(spec, Path(args.audio_file), out_dir, args.end_hold)
    else:
        synth_map = {
            "kokoro": synth_kokoro,
            "edge": synth_edge,
            "openai": synth_openai,
            "elevenlabs": synth_elevenlabs,
            "espeak": synth_espeak,
        }
        synth_fn = synth_map[engine]
        parts: list[Path] = []
        cursor = 0.0

        if args.lead_in > 0:
            lead = tmp_dir / "00_lead.wav"
            write_silence(lead, args.lead_in)
            parts.append(lead)
            cursor += wav_duration(lead)

        timeline_beats: list[dict[str, Any]] = []
        all_words: list[dict[str, Any]] = []

        for idx, b in enumerate(beats):
            bid = b["id"]
            tts_text = (b.get("tts_text") or b["text"]).strip()
            disp_text = (b.get("display_text") or b["text"]).strip()
            clip = tmp_dir / f"{idx + 1:02d}_{bid}.wav"
            dur, raw_words = synth_fn(tts_text, clip, args.voice, args.speed)
            beat_start = cursor
            beat_end = cursor + dur
            parts.append(clip)
            cursor = beat_end

            if raw_words:
                for w in raw_words:
                    all_words.append({
                        "word": w["word"],
                        "start": round(beat_start + w["start"], 3),
                        "end": round(beat_start + w["end"], 3),
                        "beat_id": bid,
                    })
            else:
                all_words.extend(estimate_word_timings(disp_text, beat_start, dur, bid))

            is_last = idx == len(beats) - 1
            gap_sec = args.end_hold if is_last else args.gap
            if gap_sec > 0:
                gap_wav = tmp_dir / f"{idx + 1:02d}_{bid}_gap.wav"
                write_silence(gap_wav, gap_sec)
                parts.append(gap_wav)
                cursor += wav_duration(gap_wav)

            timeline_beats.append({
                "id": bid,
                "mood": b.get("mood", "flow"),
                "text": disp_text,
                "start": round(beat_start, 3),
                "end": round(beat_end + (0.0 if is_last else args.gap * 0.6), 3),
                "speech_end": round(beat_end, 3),
            })

        narration_wav = out_dir / "narration.wav"
        total_dur = concat_wavs(parts, narration_wav)
        shutil.rmtree(tmp_dir, ignore_errors=True)

        timeline = {
            "title": spec.get("title", "Explainer Video"),
            "style": spec.get("style", "midnight-tech"),
            "aspect": spec.get("aspect", "16:9"),
            "engine": engine,
            "duration": round(total_dur, 3),
            "end_hold": round(args.end_hold, 3),
            "beats": timeline_beats,
            "words": all_words,
        }

    timeline_json = out_dir / "timeline.json"
    timeline_js = out_dir / "timeline.js"
    payload = json.dumps(timeline, indent=2, ensure_ascii=False)
    timeline_json.write_text(payload + "\n", encoding="utf-8")
    timeline_js.write_text(f"window.EXPLAINER_TIMELINE = {payload};\n", encoding="utf-8")

    print(f"[tts_align] engine={timeline['engine']} beats={len(timeline['beats'])} words={len(timeline['words'])} duration={timeline['duration']}s")
    print(f"[tts_align] wrote {out_dir / 'narration.wav'}, {timeline_json}, {timeline_js}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
