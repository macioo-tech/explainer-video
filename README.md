# `video-explainer`

> Open-source AI agent skill (`SKILL.md`) that turns any topic, document, or URL into a **~60-second studio-grade narrated explainer video (MP4)** with bespoke motion graphics, natural voiceover, word-synced captions, subtle sound design, and automated visual QA.

![60-second showcase preview — How HTTPS Keeps Your Data Safe](./examples/demo-60s/preview.gif)

*Golden 60-second showcase built end-to-end by this skill: [watch `video.mp4`](./examples/demo-60s/video.mp4) · [open interactive `index.html`](./examples/demo-60s/index.html) · [inspect 16-frame QA contact sheet](./examples/demo-60s/qa/contact_sheet.jpg).*

---

## Why `video-explainer`?

Ask an AI coding agent to "make an explainer video" and you usually get a slow, flat slide deck with corner counters, linear opacity fades, and drifting subtitles. `video-explainer` solves that with:

- **Audio-first precision:** Synthesizes narration first and locks every scene beat, diagram draw-on, and active-word caption to exact word timestamps (`timeline.json`).
- **4 curated art directions:** *Editorial Paper*, *Midnight Tech*, *Bold Kinetic*, and *Clean Studio* — supporting both **`16:9` (1920×1080)** and **`9:16` (1080×1920)** out of the box.
- **Zero-bloat, offline-first rendering:** Pure standalone HTML/SVG/CSS driven by a deterministic `window.__seek(t)` engine, captured via Node 22 native CDP + FFmpeg (**zero `node_modules`**, instant browser `?debug=1` timeline scrubber).
- **Mandatory QA gates (`G0`–`G5`) + visual inspection:** Automatically blocks silent/corrupt renders, clipped captions, dead static frames (>3 frames), and slide-deck "AI slop" chrome, then outputs a 16-frame `contact_sheet.jpg` for visual sign-off before delivery.
- **1 lightweight checkpoint:** Proposes the 60s beat script, visual style, and aspect ratio for quick approval before rendering (with a *"just build it"* one-shot bypass).

---

## Install (Cross-Agent)

Works with **Antigravity**, **Claude Code**, **Codex**, **Cursor**, **Gemini CLI**, and any Agent Skills-compatible client.

### Universal CLI (`npx skills`)
```bash
npx skills add macioo-tech/explainer-video
```

### Antigravity / Workspace Drop-In
```bash
git clone https://github.com/macioo-tech/explainer-video.git .agents/skills/video-explainer
```

### Claude Code / Codex / Cursor
```bash
git clone https://github.com/macioo-tech/explainer-video.git
ln -s "$PWD/explainer-video" ~/.claude/skills/video-explainer   # Claude Code
ln -s "$PWD/explainer-video" ~/.codex/skills/video-explainer    # Codex
```

Then just ask your agent:
> *"Make a 60-second explainer video about how CRISPR edits DNA in Editorial Paper style (16:9)."*
> *"Turn this README into a 60s vertical (9:16) explainer video in Bold Kinetic style — just build it."*

---

## Requirements & Preflight

Core rendering requires **zero npm packages** and **zero external Python packages**:
- **Node.js 22+** (uses built-in `WebSocket` for headless Chrome DevTools Protocol)
- **Chrome or Chromium** (auto-detected, or set `CHROME_PATH`)
- **FFmpeg & FFprobe**
- **Python 3.10+**

Verify your setup in one command:
```bash
bash scripts/doctor.sh
```

### Pluggable Narration TTS Engines

`scripts/tts_align.py --engine auto` picks the best available engine in order:

| Engine | Cost & Privacy | Setup |
| :--- | :--- | :--- |
| **`kokoro`** *(Recommended)* | Free, 100% local & offline neural voices | `pip install kokoro-onnx soundfile` + download `kokoro-v1.0.int8.onnx` & `voices-v1.0.bin` into `~/.cache/video-explainer/kokoro/` |
| **`edge`** | Free cloud neural voices with word boundaries | `pip install edge-tts` |
| **`openai`** / **`elevenlabs`** | Optional BYOK studio cloud voices | Export `OPENAI_API_KEY` or `ELEVENLABS_API_KEY` (read from env only; never logged or saved) |
| **`espeak`** | Free, 100% offline zero-model fallback | `sudo apt install espeak-ng` / `brew install espeak-ng` |
| **`file`** | Bring your own voiceover (WAV/MP3) | Pass `--engine file --audio-file voice.wav` |

---

## 4 Curated Visual Styles

| Style | Aesthetic | Best For |
| :--- | :--- | :--- |
| **`editorial-paper`** | Warm archival paper, grid lines, serif display, vermilion & marker highlights | Science, history, economics, essays |
| **`midnight-tech`** | Obsidian navy, ambient cyan/violet light pools, luminous SVG diagrams | Software, AI/ML, security, physics |
| **`bold-kinetic`** | Ink black + acid lime & vermilion punch, heavy cropped display typography | Launches, 9:16 Reels/Shorts, explainers |
| **`clean-studio`** | Daylight porcelain, cobalt & teal geometry, soft layered depth | Finance, biology, design, B2B tutorials |

---

## Manual CLI Pipeline

You can also run every stage directly from the command line:

```bash
# 1. Synthesize narration + word-level timeline.json / timeline.js
python3 scripts/tts_align.py --input examples/demo-60s/beats.json --out-dir out/audio --engine auto

# 2. Mix beat-aligned procedural SFX + voice-ducked ambient bed (-14 LUFS)
python3 scripts/audio_mix.py --timeline out/audio/timeline.json --narration out/audio/narration.wav --out out/audio/master.wav

# 3. Preview interactively in any browser
#    Open index.html?debug=1 for play/pause & timeline scrubbing

# 4. Deterministic multi-worker render to H.264 MP4
node scripts/render.mjs --html examples/demo-60s/index.html --audio out/audio/master.wav --timeline out/audio/timeline.json --out out/video.mp4 --fps 30

# 5. Run automated QA gates (G0-G5) + 16-frame contact sheet
node scripts/qa_check.mjs --html examples/demo-60s/index.html --video out/video.mp4 --timeline out/audio/timeline.json --out-dir out/qa
```

---

## Repository Layout

```text
explainer-video/
├── SKILL.md                     # Core agent skill & 6-stage workflow
├── references/
│   ├── storytelling-60s.md      # 60s 6-beat arc, word budgets, caption rules
│   ├── motion-craft.md          # 12 measured curves, choreography, anti-slop ban list
│   ├── visual-styles.md         # 4 cohesive art directions (16:9 & 9:16)
│   └── visual-primitives.md     # Deterministic SVG diagrams, charts, kinetic type recipes
├── templates/
│   └── stage.html               # Self-contained HTML/SVG stage + ?debug=1 scrubber
├── scripts/
│   ├── doctor.sh                # Preflight dependency checker
│   ├── tts_align.py             # Pluggable TTS -> narration.wav + timeline.json
│   ├── audio_mix.py             # Zero-dep procedural SFX + ducked bed + -14 LUFS master
│   ├── render.mjs               # Zero-dep parallel Chrome CDP + FFmpeg renderer
│   └── qa_check.mjs             # Automated G0-G5 QA gates + 16-frame contact sheet
├── tests/                       # Unit & end-to-end smoke tests (no external test deps)
└── examples/
    └── demo-60s/                # Complete 60s golden demo ("How HTTPS Keeps Your Data Safe")
```

---

## Security & Trust Posture

- **100% auditable, zero black boxes:** Plain Markdown instructions + short, readable Node/Python scripts. No minified blobs, compiled binaries, or `curl | sh` installers.
- **Zero telemetry & offline-capable:** Renders and masters 100% locally. No CDN `<script>` or remote font links required (`qa_check.mjs` Gate `G5` enforces this automatically).
- **Safe secret handling:** Optional BYOK TTS keys (`OPENAI_API_KEY`, `ELEVENLABS_API_KEY`) are read strictly from process environment variables and never logged or written to disk.

---

## Running Tests

```bash
python3 -m unittest -v tests/test_audio.py
node --test tests/test_pipeline.mjs
```

## License

[MIT](./LICENSE)
