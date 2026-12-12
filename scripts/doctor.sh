#!/usr/bin/env bash
set -euo pipefail

echo "=== video-explainer preflight check ==="

check_bin() {
  local label="$1"
  shift
  for cmd in "$@"; do
    if command -v "$cmd" >/dev/null 2>&1; then
      printf "  [OK] %-14s -> %s\n" "$label" "$(command -v "$cmd")"
      return 0
    fi
  done
  printf "  [MISSING] %-10s (tried: %s)\n" "$label" "$*"
  return 1
}

missing=0
check_bin "Node.js 22+" node || missing=1
check_bin "FFmpeg" ffmpeg || missing=1
check_bin "FFprobe" ffprobe || missing=1
check_bin "Python 3" python3 python || missing=1

if [[ -n "${CHROME_PATH:-}" && -x "${CHROME_PATH}" ]]; then
  printf "  [OK] %-14s -> %s (CHROME_PATH)\n" "Chromium" "${CHROME_PATH}"
else
  check_bin "Chromium" google-chrome google-chrome-stable chromium chromium-browser \
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    "/Applications/Chromium.app/Contents/MacOS/Chromium" || missing=1
fi

echo ""
echo "TTS engine availability:"
python3 - <<'PY'
import importlib.util, os, shutil

def check_mod(name):
    return importlib.util.find_spec(name) is not None

print(f"  kokoro-onnx : {'available' if check_mod('kokoro_onnx') else 'not installed (pip install kokoro-onnx soundfile)'}")
print(f"  edge-tts    : {'available' if check_mod('edge_tts') else 'not installed (pip install edge-tts)'}")
print(f"  espeak-ng   : {'available' if shutil.which('espeak-ng') or shutil.which('espeak') else 'not installed'}")
print(f"  OpenAI BYOK : {'OPENAI_API_KEY set' if os.environ.get('OPENAI_API_KEY') else 'not set (optional)'}")
print(f"  ElevenLabs  : {'ELEVENLABS_API_KEY set' if os.environ.get('ELEVENLABS_API_KEY') else 'not set (optional)'}")
PY

echo ""
if [[ "$missing" -ne 0 ]]; then
  echo "One or more required binaries are missing. Install them before rendering."
  exit 1
fi
echo "All required core dependencies are ready."
