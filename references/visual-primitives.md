# Reusable Visual Primitives & SVG Motion Recipes

Use these deterministic, zero-dependency patterns inside `templates/stage.html` to craft bespoke diagrams, data visualizations, and kinetic typography driven purely by `t` (seconds).

All helpers below are already exposed by `window.Motion` inside `templates/stage.html`.

---

## 1. Core `window.Motion` API

```js
// Normalized progress 0..1 across [startSec, endSec]
const p = Motion.progress(t, startSec, endSec);

// Eased value from a -> b across [startSec, endSec]
const y = Motion.tween(t, startSec, endSec, 36, 0, 'snapOut');

// Physics spring 0..1 starting at startSec (deterministic closed-form damped harmonic oscillator)
const s = Motion.spring(t - startSec, 'springSnappy');

// Staggered start time for item index i
const itemStart = beatStart + 0.15 + i * 0.11;

// Exact spoken word timestamp inside a beat (falls back to beatStart + fallbackOffset)
const keyTime = Motion.wordTime(TIMELINE, 'mechanism', 'public', 1.2);

// Continuous gentle breathing (prevents dead frames!)
const floatY = Motion.breathe(t, 6, 1.6, phaseOffset); // ±6px at 1.6 rad/s
```

---

## 2. SVG Path Draw-On + Travelling Signal Packet

Great for architecture flows, encryption handshakes, neural pathways, and timelines:

```js
// Draw path stroke smoothly from 0% to 100%
Motion.drawStroke(pathEl, t, startSec, startSec + 0.7, 'quartOut');

// Move a glowing packet dot continuously along an SVG <path>
Motion.travelAlongPath(dotEl, pathEl, t, loopStartSec, 1.8); // loops every 1.8s
```

**Craft tip:** Pair a subtle low-opacity base track (`opacity: 0.22`) with an animated bright foreground stroke (`stroke-width: 4`, `stroke-linecap: round`) and a glowing `r="7"` travelling pulse dot.

---

## 3. Masked Kinetic Headline Rise

Instead of fading text in place, wrap each line in `<span class="mask-line"><span class="mask-inner">...</span></span>` (`overflow: hidden; display: block`) and animate `translateY(105% → 0%)`:

```js
lines.forEach((el, i) => {
  const p = Motion.ease.expoOut(Motion.progress(t, beatStart + i * 0.12, beatStart + i * 0.12 + 0.55));
  el.style.transform = `translateY(${(1 - p) * 108}%)`;
  el.style.opacity = Math.min(1, p * 2.2);
});
```

---

## 4. Animated Data Bars & Count-Up Numbers

```js
// Count-up stat (e.g., 0 -> 95% or 0 -> 10,000x)
const val = Math.round(Motion.tween(t, start, start + 0.9, 0, 95, 'quartOut'));
numEl.textContent = `${val}%`;

// Growing SVG bar anchored at bottomY
const barH = Motion.tween(t, start + i * 0.1, start + i * 0.1 + 0.6, 0, targetH, 'springSnappy');
rectEl.setAttribute('y', String(bottomY - barH));
rectEl.setAttribute('height', String(Math.max(0, barH)));
```

---

## 5. Beat Envelope (Smooth Spatial Push-Through)

Every beat should enter purposefully and exit faster than it entered so adjacent scenes flow like one continuous film:

```js
function beatEnvelope(t, beat, isFirst, isLast) {
  const enterDur = isFirst ? 0.55 : 0.48;
  const exitDur = isLast ? 0.01 : 0.30;
  const enterP = Motion.ease.snapOut(Motion.progress(t, beat.start - 0.08, beat.start - 0.08 + enterDur));
  const exitP = isLast ? 0 : Motion.ease.exitCrisp(Motion.progress(t, beat.end - exitDur, beat.end));

  const visible = t >= beat.start - 0.12 && (isLast ? t <= beat.end + 2.0 : t <= beat.end + 0.06);
  const opacity = visible ? enterP * (1 - exitP) : 0;
  const scale = (0.94 + 0.06 * enterP) + 0.08 * exitP;
  const translateY = (1 - enterP) * 26 - exitP * 18;
  return { visible, opacity, scale, translateY, enterP, exitP };
}
```

---

## 6. Continuous Camera Rig

Wrap all scenes inside `<div id="camera-rig">` and apply gentle, deterministic motion across the full 60 seconds so the canvas always feels filmed rather than static:

```js
const camScale = 1.0 + 0.025 * Math.sin(t * 0.35) + (t / totalDur) * 0.02;
const camX = Math.sin(t * 0.42) * 10;
const camY = Math.cos(t * 0.31) * 6;
cameraRig.style.transform = `translate3d(${camX.toFixed(2)}px, ${camY.toFixed(2)}px, 0) scale(${camScale.toFixed(4)})`;
```

---

## 7. Built-In Word-Synced Caption Engine

`templates/stage.html` automatically reads `TIMELINE.words` and groups them into balanced 3–5 word chunks (splitting cleanly on punctuation and beat boundaries). At any timestamp `t`, `Motion.renderCaptions(t, TIMELINE)` renders the active chunk with the spoken word highlighted — zero manual caption timing required.
