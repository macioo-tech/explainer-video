# Visual Styles & Art Direction System

Never let two explainer videos look like the same default dark template. Choose **one** of these 4 curated visual directions to match the topic's personality, then stay 100% faithful to its palette, typography, lighting, and surface texture throughout the film.

All font stacks use crisp, universally available system/local fonts (so renders stay 100% offline-safe and deterministic with zero CDN dependency).

---

## 1. `editorial-paper` — Warm Visual Journalism (Vox / NYT Explainer Feel)

**Best for:** History, economics, science, psychology, policy, essays, human stories.

- **Palette:**
  - `--bg-base`: `#F5F0E6` (warm archival paper)
  - `--bg-elevated`: `#EBE3D3` (layered card stock)
  - `--ink-primary`: `#181715` (deep charcoal ink)
  - `--ink-muted`: `#5C564C` (editorial graphite)
  - `--accent-1`: `#D94826` (editorial vermilion)
  - `--accent-2`: `#1F5E7A` (prussian slate blue)
  - `--accent-highlight`: `#F2C94C` (marker highlighter yellow)
- **Typography:**
  - Display: `'Georgia', 'Iowan Old Style', 'Liberation Serif', serif` (weight 700, tight tracking `-0.02em`)
  - Body / Labels: `'Inter', 'Helvetica Neue', 'DejaVu Sans', system-ui, sans-serif` (weight 600)
- **Surface & Depth:** Subtle warm SVG paper grain (`opacity: 0.055`), fine architectural grid lines (`rgba(24,23,21,0.06)`), crisp offset drop shadows (`4px 6px 0 rgba(24,23,21,0.12)`), hand-drawn highlighter sweeps behind key phrases.
- **Motion Personality:** `springHeavy` & `snapOut` — tactile paper slips, ruled lines drawing on, highlighter wipes, deliberate editorial zoom.
- **Captions:** Deep charcoal pill (`rgba(24,23,21,0.90)`) with warm cream text (`#FAF7F0`) and vermilion/gold active-word highlight (`#F2C94C`).

---

## 2. `midnight-tech` — Cinematic Dark Systems (Stripe / Linear / Kurzgesagt Tech Feel)

**Best for:** Software architecture, AI/ML, cryptography, hardware, physics, space, developer tools.

- **Palette:**
  - `--bg-base`: `#090D16` (deep obsidian navy)
  - `--bg-elevated`: `#111827` (frosted slate surface)
  - `--ink-primary`: `#F8FAFC` (crisp alabaster)
  - `--ink-muted`: `#94A3B8` (cool silver)
  - `--accent-1`: `#38BDF8` (electric cyan)
  - `--accent-2`: `#A78BFA` (luminous violet)
  - `--accent-highlight`: `#34D399` (verified emerald)
  - `--accent-danger`: `#FB7185` (coral alert for "broken state" beats)
- **Typography:**
  - Display: `'Inter', 'SF Pro Display', 'DejaVu Sans', system-ui, sans-serif` (weight 800, tracking `-0.03em`)
  - Mono / Data: `'JetBrains Mono', 'SFMono-Regular', 'DejaVu Sans Mono', monospace`
- **Surface & Depth:** Dual radial ambient light pools (cyan top-left + violet bottom-right at `12–16%` opacity), delicate radial dot matrix, subtle SVG film grain (`opacity: 0.035`), luminous SVG strokes with soft `drop-shadow` glow on active hero elements only.
- **Motion Personality:** `springSnappy` & `silkInOut` — glowing signal packets, laser-crisp SVG path draw-ons, smooth camera push-throughs.
- **Captions:** Translucent obsidian backdrop (`rgba(9,13,22,0.82)` with `1px solid rgba(148,163,184,0.22)`), crisp white text, electric cyan (`#38BDF8`) active word.

---

## 3. `bold-kinetic` — High-Contrast Poster Motion (Apple Event / Short-Form Viral Feel)

**Best for:** Product launches, bold hot-takes, 9:16 Reels/Shorts, cultural trends, energetic breakdowns.

- **Palette:**
  - `--bg-base`: `#0D0D0F` (ink black) — alternating cleanly on impact beats with solid color floods (`#FF4D2D` vermilion or `#E8FF3B` acid lime)
  - `--bg-elevated`: `#1B1B20`
  - `--ink-primary`: `#FFFFFF`
  - `--ink-muted`: `#A1A1AA`
  - `--accent-1`: `#E8FF3B` (kinetic acid lime)
  - `--accent-2`: `#FF4D2D` (signal vermilion)
  - `--accent-highlight`: `#60A5FA` (cobalt punch)
- **Typography:**
  - Display: `'Impact', 'Arial Black', 'DejaVu Sans', system-ui, sans-serif` (weight 900, tight leading `0.95`, uppercase or punchy mixed case)
  - Labels: `'Inter', 'Helvetica Neue', 'DejaVu Sans', sans-serif` (weight 700)
- **Surface & Depth:** Dramatic full-bleed color-block wipes, oversized cropped background numerals/words at low opacity (`0.06`), sharp high-contrast geometric wedges, subtle vignette + film grain.
- **Motion Personality:** `expoOut` & `springBouncy` — masked giant type slamming into place on spoken emphasis, bold scale jumps, rhythmic beat snaps.
- **Captions:** High-contrast bold pill (`#0D0D0F` on light floods, `#FFFFFF` text on dark beats) with acid lime (`#E8FF3B`) active word pop (`scale 1.06`).

---

## 4. `clean-studio` — Precision Daylight (Apple Keynote / Scientific Clarity Feel)

**Best for:** Medical/biology, finance, productivity, design systems, B2B explainers, tutorials.

- **Palette:**
  - `--bg-base`: `#F8FAFC` (studio porcelain)
  - `--bg-elevated`: `#FFFFFF` (pure crisp card)
  - `--ink-primary`: `#0F172A` (slate obsidian)
  - `--ink-muted`: `#64748B` (precision cool grey)
  - `--accent-1`: `#2563EB` (cobalt blue)
  - `--accent-2`: `#0D9488` (studio teal)
  - `--accent-highlight`: `#F59E0B` (amber focus)
- **Typography:**
  - Display: `'SF Pro Display', 'Inter', 'Helvetica Neue', 'DejaVu Sans', sans-serif` (weight 700, tracking `-0.025em`)
  - Body: `'Inter', 'Helvetica Neue', 'DejaVu Sans', sans-serif` (weight 500)
- **Surface & Depth:** Soft top-down studio radial gradient (`#FFFFFF → #EEF2F7`), delicate frosted glass rings, realistic soft multi-layer shadows (`0 20px 50px rgba(15,23,42,0.08)`), subtle grain (`opacity: 0.025`).
- **Motion Personality:** `springSettle` & `quartOut` — effortless weightless glide, crisp geometric alignment, silky chart growth.
- **Captions:** Soft dark-slate floating pill (`rgba(15,23,42,0.88)`) with crisp white text and bright sky-blue (`#60A5FA`) active word.

---

## 5. Responsive Composition (`16:9` vs `9:16`)

Always inspect how the hero scales across both formats:

| Format | Dimensions | Hero Safe Zone | Caption Band | Typography Scale |
| :--- | :--- | :--- | :--- | :--- |
| **`16:9` Landscape** | `1920 × 1080` | `x: 120..1800`, `y: 80..850` | `y: 890..1015` | Hero `76–112px`, Diagram label `24–32px`, Caption `44px` |
| **`9:16` Vertical** | `1080 × 1920` | `x: 80..1000`, `y: 160..1400` | `y: 1460..1640` | Hero `72–98px`, Diagram label `26–34px`, Caption `48px` |

In `9:16`, stack horizontal flows vertically (top → bottom) rather than shrinking a wide diagram to tiny unreadable text.
