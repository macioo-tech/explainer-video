# Motion Craft & Anti-Slop Rules

The difference between a generic "AI slide video" and studio motion graphics comes down to **easing, choreography, continuity, and restraint**.

---

## 1. The 12 Measured Curves (Built Into `templates/stage.html`)

Never use `linear` for entrances, exits, or camera moves. Use `Motion.ease.<name>(p)` or `Motion.spring(elapsed, opts)`:

| Curve Name | Feel | Use For |
| :--- | :--- | :--- |
| `snapOut` | `cubic-bezier(0.16, 1, 0.3, 1)` | Primary UI/diagram entrances — fast departure, long velvet settle |
| `expoOut` | `cubic-bezier(0.19, 1, 0.22, 1)` | Hero typography slams and big visual reveals |
| `silkInOut` | `cubic-bezier(0.65, 0, 0.35, 1)` | Camera pans, morphs, and continuous beat-to-beat travel |
| `anticipate` | `cubic-bezier(0.36, 0, 0.66, -0.35)` | Brief wind-up before a launch or exit |
| `overshoot` | `cubic-bezier(0.34, 1.42, 0.64, 1)` | Tactile badges, nodes, icons, and playful stamps |
| `exitCrisp` | `cubic-bezier(0.7, 0, 0.84, 0)` | Fast, decisive element exits (`0.22s–0.32s`) |
| `quartOut` | `cubic-bezier(0.25, 1, 0.5, 1)` | SVG stroke draw-on paths and bar-chart fills |
| `sineInOut` | `0.5 - 0.5 * cos(πp)` | Breathing micro-motion and ambient floating |
| `springSnappy` | `stiffness: 280, damping: 24` | Crisp modern diagrams & tech callouts |
| `springBouncy` | `stiffness: 220, damping: 16` | Bold Kinetic and playful metaphors |
| `springHeavy` | `stiffness: 140, damping: 22` | Editorial Paper cards, large panels, camera zooms |
| `springSettle` | `stiffness: 180, damping: 28` | Zero-bounce authoritative precision settles |

---

## 2. Choreography & Rhythm Rules

1. **Multi-property entrances only:** Combine at least 2 properties — e.g.:
   - `translateY(28px → 0) + opacity(0 → 1) + scale(0.94 → 1)`
   - `clip-path inset(100% 0 0 0 → 0)` (masked line rise) + subtle `translateY(14px → 0)`
   - SVG `stroke-dashoffset(length → 0)` draw-on paired with an animated travelling tip glow
2. **Stagger siblings (`0.08s–0.16s`):** Nodes, bars, list callouts, and kinetic words arrive in a rhythmic cascade — never in unison.
3. **Asymmetric timing:** Entrances take `0.45s–0.65s`; exits take `0.22s–0.34s` (fast exit clears visual debt before the next beat arrives).
4. **Word-anchored motion:** Use `Motion.wordTime(timeline, beatId, "keyword")` to trigger key visual moments right on the spoken word (lead by `0.06s` so the eye registers the motion synchronously with the ear).
5. **Continuous life (Zero Dead Frames):** Even when a beat's main elements have settled, keep subtle life active:
   - Camera drift (`scale 1.00 → 1.035` or gentle `translateX/Y` parallax)
   - Breathing glow / floating `Math.sin(t * 1.8) * 5px` on secondary layers
   - Travelling data packets / dashed connector flow along SVG paths
   - Animated metric ticks or subtle light sweep across the hero object
6. **Cut on motion, not dead air:** Transition between beats with a shared spatial move:
   - *Push-through:* Outgoing hero scales `1 → 1.18` & fades out over `0.28s` while incoming hero enters `0.88 → 1.0`.
   - *Directional pan:* Camera slides left/up across one continuous canvas while outgoing elements exit faster (parallax) than incoming ones.
   - *Anchor morph:* Keep one central shape (a circle, lock, or beam) persistent across two beats and transform its role.

---

## 3. Anti-Slop Ban List (Enforced by `scripts/qa_check.mjs`)

These patterns immediately scream "untrained AI slide deck" and are **strictly forbidden** (Gate `G5` automatically flags them):

| Banned Pattern | Why It Fails | What To Do Instead |
| :--- | :--- | :--- |
| Corner labels / watermarks (`position: fixed` top-left/top-right tags) | Clutters the frame like a corporate PowerPoint | Let the full frame belong to the visual world |
| Step counters (`"01 / 06"`, `"STEP 2"`, `"BEAT 3"`) | Turns a story into a checklist | Communicate progression through spatial motion and narrative |
| Top eyebrow kickers above every headline | Repetitive SaaS landing-page cliché | Use bold typographic scale & contrast directly |
| Left-headline + right-card split on every beat | Monotonous slide-deck layout | Vary composition: full-bleed kinetic type, centered hero diagram, horizontal flow, radial diagram |
| Generic rounded "vibe-coded" cards with tiny status dots | Looks like a dashboard screenshot, not motion design | Draw bespoke crisp SVG geometry and layered editorial graphics |
| Character-by-character typewriter headlines with blinking carets | Slow, dated, hard to read in 60s | Use masked word/line rises with `snapOut` / `expoOut` |
| Persistent top/bottom timeline progress bars | Competes with captions and feels clinical | Rely on tight 60s pacing; keep the bottom band pure for captions |
| Dead static holds (> 3 frames without pixel change) mid-video | Feels frozen or broken | Add continuous camera drift, ambient signal flow, or subtle breathing |

---

## 4. Determinism Contract (`window.__seek(t)`)

Because `scripts/render.mjs` steps Chromium frame by frame (`t = frame / fps`):
- **NEVER** rely on CSS `@keyframes`, `setInterval`, `requestAnimationFrame`, or `Date.now()` for scene visuals.
- **ALWAYS** compute every transform, opacity, `stroke-dashoffset`, number value, and caption highlight purely from `t` inside `window.__renderAt(t)`.
- If using GSAP locally, pause the master timeline (`tl.pause()`) and call `tl.time(t)` inside `window.__renderAt(t)`.
- Keep any SVG procedural texture deterministic (static `<feTurbulence seed="7">` — never re-seeded randomly per frame).
