---
name: video-explainer
description: Turn any topic, document, or URL into a ~60-second (45–75s) studio-grade narrated explainer video (MP4) with bespoke motion graphics, natural voiceover, word-synced captions, subtle sound design, and automated visual QA. Trigger whenever the user asks for an explainer video, 60-second video summary, narrated motion-graphics clip, how-it-works video, or animated concept video in 16:9 or 9:16.
license: MIT
compatibility: Works with Antigravity, Claude Code, Codex, Cursor, Gemini CLI, and any Agent Skills-compatible agent. Requires Node.js 22+, Chrome/Chromium, FFmpeg, and Python 3.10+.
---

# Video Explainer Skill (`video-explainer`)

Turn any topic into a **~60-second narrated motion-graphics explainer video** rendered locally to H.264 MP4 from a single, inspectable HTML/SVG stage.

Code is rarely the bottleneck — **story pacing and motion-design craft are**. Without hard guardrails, AI-generated videos look like flat slide decks with corner badges, linear fades, simultaneous reveals, and drifting captions. This skill enforces **audio-first timing**, **purposeful art direction**, **measured spring/cubic choreography**, and a **mandatory render → lint → inspect frames → fix loop**.

---

## Quick Reference: Bundled Resources

Read the relevant reference before authoring scenes:

- [references/storytelling-60s.md](references/storytelling-60s.md) — 60-second narrative structure, word-count budgets, hook craft, and caption readability rules.
- [references/motion-craft.md](references/motion-craft.md) — 12 measured easing/spring curves, choreography rules, camera continuity, and anti-slop bans.
- [references/visual-styles.md](references/visual-styles.md) — 4 cohesive art directions (*Editorial Paper*, *Midnight Tech*, *Bold Kinetic*, *Clean Studio*), color tokens, typography, and surface textures.
- [references/visual-primitives.md](references/visual-primitives.md) — Copy-ready SVG diagram, chart, callout, kinetic type, and word-synced caption patterns.
- [templates/stage.html](templates/stage.html) — Self-contained 16:9 / 9:16 HTML stage with built-in deterministic motion engine, `?debug=1` timeline scrubber, and active-word captions.
- [scripts/doctor.sh](scripts/doctor.sh) — Environment check (`node`, `chromium`/`chrome`, `ffmpeg`, `python3`, TTS engines).
- [scripts/tts_align.py](scripts/tts_align.py) — Pluggable TTS (`kokoro-onnx` / `edge-tts` / `espeak` fallback / optional BYOK `openai` or `elevenlabs` via env vars) → `narration.wav` + word-accurate `timeline.json`.
- [scripts/audio_mix.py](scripts/audio_mix.py) — Subtle procedural beat-aligned SFX + ducked ambient bed normalized to `-14 LUFS`.
- [scripts/render.mjs](scripts/render.mjs) — Zero-dependency deterministic Chromium frame-stepping (`window.__seek(t)`) + FFmpeg H.264 MP4 mux.
- [scripts/qa_check.mjs](scripts/qa_check.mjs) — Automated QA gates (`G0`–`G5`) + 16-frame `contact_sheet.jpg` generator.

---

## Non-Negotiable Motion & Visual Rules

Every video generated with this skill MUST obey these 10 rules:

1. **Audio-first timing:** Never guess scene timestamps before generating narration. Always build `timeline.json` from the real voiceover audio first, then lock every beat and caption to exact word timestamps.
2. **One visual hero per beat:** Never pack a slide with a left headline + bullet list + right card. Each beat has *one* clear focal metaphor, diagram, chart, or kinetic statement that fills the frame with confidence.
3. **Zero slide-deck chrome:** No corner logos/watermarks, no `"02 / 06"` counters, no top eyebrow kickers above headlines, no fake browser chrome or rounded "status dot" UI cards, no progress bars cluttering the viewport.
4. **No linear easing or lone opacity fades:** Every entrance animates 2+ properties (e.g., `translateY + opacity + scale` or SVG `stroke-dashoffset` draw-on) using spring or measured cubic curves from `references/motion-craft.md`.
5. **Stagger everything (3–6 frames):** Related elements never pop in simultaneously. Stagger reveals by `0.08s–0.18s` and exit faster (`0.25s–0.35s`) than entrances (`0.45s–0.65s`).
6. **Living canvas, never flat voids:** Every style uses subtle depth (radial lighting, fine SVG film grain or paper texture, parallax layers) and continuous micro-motion (camera drift, breathing scale, or travelling signal pulses) so there are **never >3 static frames** during active beats.
7. **Continuous transitions:** Connect adjacent beats with camera push/pan, scale-through, morphing geometry, or directional wipe on motion — never lazy cross-dissolves everywhere.
8. **Broadcast-clean captions:** Render active-word-highlighted captions in chunks of 3–5 words (max 2 lines, safe margin ≥ 8% from bottom edge, contrast ratio ≥ 7:1, never overlapping the hero diagram).
9. **Crisp ending:** Resolve cleanly into a 0.6s–1.4s final visual hold with the core takeaway — never a dead 4-second static end card.
10. **Verify before delivering:** Never ship an uninspected MP4. Always run `scripts/qa_check.mjs`, confirm all automated gates `G0`–`G5` pass, and visually inspect `contact_sheet.jpg` to catch and fix any layout, contrast, or clipping issues.

---

## 6-Stage Workflow

### Stage 0 — Preflight (5 seconds)
Run the environment check to see which Chromium binary, FFmpeg build, and TTS engine are available:

```bash
bash <skill_dir>/scripts/doctor.sh
```

Create a clean working directory for the video project (e.g. `./explainer-output/<slug>/`).

### Stage 1 — Topic Brief & 60s Script (Lightweight Checkpoint)
Read `references/storytelling-60s.md` and `references/visual-styles.md`.

Draft a concise **Production Brief** for the user:
- **Title & Core Takeaway:** One sentence.
- **Format:** `16:9` (1920×1080, YouTube/web default) or `9:16` (1080×1920, Shorts/Reels).
- **Visual Style:** Pick the best fit from `Editorial Paper`, `Midnight Tech`, `Bold Kinetic`, or `Clean Studio` (explain why in 1 line).
- **60s Script (5–7 beats, 135–155 spoken words):** Show each beat's narration line paired with its **single visual hero** (diagram, data moment, metaphor, or kinetic type).

> **Checkpoint Rule:** Pause here and ask the user to approve (or tweak) the script, style, and aspect ratio before running TTS and rendering.
> **One-Shot Bypass:** If the user explicitly asked to *"just build it"*, *"don't pause"*, or *"one-shot"*, state your choices briefly and proceed directly to Stage 2.

### Stage 2 — Audio-First Narration, Word Timestamps & Sound Mix
Write `beats.json` containing the approved beat IDs, spoken text, and visual mood cues, then run `tts_align.py`:

```bash
python3 <skill_dir>/scripts/tts_align.py \
  --input beats.json \
  --out-dir ./explainer-output/<slug>/audio \
  --engine auto
```

Supported `--engine` values:
- `auto` (default): prefers local `kokoro-onnx` (if model files present) → `edge-tts` (free, crisp neural voices with real word boundaries) → `openai` / `elevenlabs` (if API key env var is explicitly set) → `espeak` (offline fallback).
- `kokoro` / `edge` / `openai` / `elevenlabs` / `espeak` / `file` (bring-your-own WAV/MP3).

Then synthesize subtle beat-aligned SFX hits + a gentle, voice-ducked ambient bed normalized to `-14 LUFS`:

```bash
python3 <skill_dir>/scripts/audio_mix.py \
  --timeline ./explainer-output/<slug>/audio/timeline.json \
  --narration ./explainer-output/<slug>/audio/narration.wav \
  --style midnight-tech \
  --out ./explainer-output/<slug>/audio/master.wav
```

*(Pass `--no-music` or `--no-sfx` if the user wants pure narration.)*

### Stage 3 — Build the Self-Contained Stage (`index.html`)
Read `references/motion-craft.md` and `references/visual-primitives.md`.

1. Copy `<skill_dir>/templates/stage.html` to `./explainer-output/<slug>/index.html`.
2. Embed `timeline.json` (or load it locally via `<script src="audio/timeline.js">` generated automatically by `tts_align.py` so `file://` preview works with zero server needed!).
3. Configure the selected style tokens (`Editorial Paper`, `Midnight Tech`, `Bold Kinetic`, or `Clean Studio`) and target resolution (`1920x1080` or `1080x1920`).
4. Author **bespoke SVG + HTML motion graphics** for each beat in `timeline.beats`, driven purely by `renderAt(t)` (where `t` is exact video time in seconds). Every animation must be **100% deterministic as a pure function of `t`** so `window.__seek(t)` produces identical pixels in any order.
5. Keep the built-in `?debug=1` scrubber working so the user can open `index.html` in any browser to inspect or scrub frames interactively.

### Stage 4 — Deterministic Render to MP4
Render at 30fps (1920×1080 or 1080×1920) and mux `master.wav` into a broadcast-compatible H.264 MP4 (`yuv420p`, `faststart`):

```bash
node <skill_dir>/scripts/render.mjs \
  --html ./explainer-output/<slug>/index.html \
  --audio ./explainer-output/<slug>/audio/master.wav \
  --timeline ./explainer-output/<slug>/audio/timeline.json \
  --out ./explainer-output/<slug>/video.mp4 \
  --fps 30
```

### Stage 5 — Mandatory Automated QA & Visual Inspection Loop
Run `qa_check.mjs` on the rendered HTML + MP4:

```bash
node <skill_dir>/scripts/qa_check.mjs \
  --html ./explainer-output/<slug>/index.html \
  --video ./explainer-output/<slug>/video.mp4 \
  --timeline ./explainer-output/<slug>/audio/timeline.json \
  --out-dir ./explainer-output/<slug>/qa
```

Check every gate in `qa/report.json`:

| Gate | Automated Check | Fix If Failed |
| :--- | :--- | :--- |
| **G0** | MP4 decodes cleanly, matches planned duration (±0.5s), has non-silent audio track | Inspect FFmpeg/render logs; verify `master.wav` and `timeline.json` |
| **G1** | Captions stay inside safe area, font size ≥ 3.6% of height, no clipped overflow | Increase margin, tighten chunk size to 3–5 words, shorten hero label |
| **G2** | No static run > 3 consecutive sampled frames during active beats (dead frames) | Add continuous camera drift, travelling pulses, or beat-internal sub-animations |
| **G3** | Final hold is 0.4s–1.6s (clean resolution, not abrupt cut or 4s dead screen) | Adjust outro tail duration in `timeline.json` / closing animation |
| **G4** | Every beat renders visible, non-blank artwork with proper contrast | Fix SVG opacity/clipPath/viewBox or theme contrast tokens |
| **G5** | Zero slide-deck chrome (no corner badges, counters `"01/06"`, kickers, progress bars, or lone opacity-only animations) | Remove banned DOM patterns and upgrade entrances to multi-property curves |

**Visual inspection (never skip):** Open and inspect `./explainer-output/<slug>/qa/contact_sheet.jpg` (16 evenly spaced frames across the film). Verify:
- Typography is sharp, legible, and properly hierarchy-weighted.
- Diagrams clearly explain the spoken sentence at that exact timestamp.
- Captions never collide with hero artwork.
- Palette, grain, and lighting feel cohesive and intentional.

If *any* gate or visual check fails, fix `index.html`, re-render, and re-run `qa_check.mjs` until clean (max 3 iterations).

### Stage 6 — Deliver
Present the user with:
- Path to final `video.mp4` (with duration, resolution, style, and TTS engine used)
- Path to interactive `index.html` (`?debug=1` for frame scrubbing)
- QA summary (`G0`–`G5` pass + `contact_sheet.jpg`)
- Offer quick follow-up tweaks (e.g., switch to `9:16`, change style to *Editorial Paper*, adjust voice speed, or revise a specific beat).

---

## Security & Privacy Rules

- Never download or pipe remote shell scripts (`curl | sh`).
- Never embed external CDN `<script>` tags or remote font fetches required for rendering — keep stages self-contained and offline-capable.
- Never print, log, or write API keys (`OPENAI_API_KEY`, `ELEVENLABS_API_KEY`) to disk or video metadata.
- Only read files explicitly scoped to the user's topic or output directory.
