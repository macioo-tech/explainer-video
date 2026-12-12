# 60-Second Explainer Storytelling & Pacing Guide

A great 60-second explainer does **not** summarize a Wikipedia article. It delivers **one unforgettable mental model** with crisp rhythm, zero filler, and visual proof on every beat.

---

## 1. Word & Beat Budgets

Natural narration runs at **140–155 words per minute** (~2.4 words/second) with micro-pauses between beats.

| Target Length | Spoken Words | Beats | Beat Duration | Visual Hero Changes |
| :--- | :--- | :--- | :--- | :--- |
| 45 seconds | 100–115 words | 5 beats | 7–10s each | 1 hero per beat |
| **60 seconds (default)** | **135–155 words** | **6 beats** | **8–11s each** | **1 hero per beat** |
| 75 seconds | 170–190 words | 7 beats | 9–12s each | 1 hero per beat |

Add **0.25s–0.45s of breath** between beats so the visual transition lands cleanly before the next idea starts, plus a **0.8s–1.2s resolved hold** at the very end.

---

## 2. The 6-Beat Narrative Arc

Structure every 60-second explainer around this proven six-beat spine:

1. **Beat 1 — The Hook (0–7s, ~16 words):** Start *in media res* with a sharp tension, surprising number, or concrete question. **Never** open with *"In today's video..."* or *"Welcome to..."*.
   - *Visual hero:* Immediate kinetic statement or striking iconographic contrast within the first 0.5 seconds.
2. **Beat 2 — The Problem / Stakes (7–17s, ~24 words):** Show why the naive approach fails or why the viewer should care.
   - *Visual hero:* A visual "broken state" diagram (e.g., eavesdropper reading plaintext, bottlenecked pipe, noisy scatter).
3. **Beat 3 — The Core Mechanism, Part 1 (17–28s, ~28 words):** Introduce the central insight using **one concrete visual metaphor**.
   - *Visual hero:* Step-by-step animated SVG diagram where elements draw on in exact sync with the spoken nouns.
4. **Beat 4 — The Core Mechanism, Part 2 (28–40s, ~30 words):** Deepen the mechanism — show the twist, exchange, or transformation in action.
   - *Visual hero:* Animated flow / state transformation reusing visual elements from Beat 3 (visual continuity beats resetting the screen).
5. **Beat 5 — Real-World Proof / Scale (40–51s, ~26 words):** Anchor the idea with a crisp comparison, number count-up, or before/after contrast.
   - *Visual hero:* Animated chart, metric counter, or clean side-by-side transformation.
6. **Beat 6 — The Payoff (51–60s, ~18 words):** Synthesize the whole idea into one memorable closing sentence that echoes the Hook.
   - *Visual hero:* Unified emblem/summary visual resolving cleanly into a `0.8s–1.2s` hold.

---

## 3. Writing Spoken Copy That Sounds Human

- **Short sentences (8–14 words):** One clause per breath. Read it aloud mentally; if you stumble, split it.
- **Concrete verbs over abstract nouns:** Write *"Your browser locks the message"* instead of *"Encryption protocols are utilized for securing transmission."*
- **Align spoken nouns to visual arrivals:** Whenever the narrator says a key noun (*"public key"*, *"attention head"*, *"3x faster"*), that exact SVG element or number must animate in within ±0.12s of that word's timestamp in `timeline.json`.
- **Ban filler phrases:** Cut *"basically"*, *"actually"*, *"let's dive in"*, *"it's important to note"*, *"in conclusion"*.
- **Pronunciation clarity:** Spell out ambiguous acronyms or numbers in `tts_text` if needed (e.g., `"H T T P S"` or `"two hundred fifty-six bit"`) while keeping crisp display text in `display_text` for captions.

---

## 4. Caption Readability Rules

Captions are part of the art direction, not an afterthought:

- **Chunk length:** **3–5 words per caption phrase** (max ~34 characters in `16:9`, max ~22 characters in `9:16`). Never display a full paragraph or 3-line subtitle block.
- **Active-word highlighting:** Highlight the currently spoken word using the theme's accent color or soft pill, keeping surrounding words readable in the same phrase so the viewer's eyes don't dart around.
- **Safe zones:**
  - `16:9` (1920×1080): Bottom-centered caption band at `bottom: 7%` (≥75px clear margin), max width `72%`, font size `42–48px`.
  - `9:16` (1080×1920): Lower-third safe band at `bottom: 16%` (above TikTok/Reels/Shorts UI chrome), max width `84%`, font size `46–54px`.
- **Hero clearance:** Reserve the bottom `18%` (`16:9`) or `24%` (`9:16`) exclusively for captions. Hero diagrams live comfortably above that line so artwork and captions never collide.

---

## 5. `beats.json` Schema

Pass this structure to `scripts/tts_align.py`:

```json
{
  "title": "How HTTPS Keeps Your Data Safe",
  "style": "midnight-tech",
  "aspect": "16:9",
  "beats": [
    {
      "id": "hook",
      "mood": "punch",
      "text": "Every time you buy coffee online, your password crosses dozens of strangers' computers."
    },
    {
      "id": "problem",
      "mood": "tension",
      "text": "Without encryption, anyone on that Wi-Fi network can read every single character in plain text."
    }
  ]
}
```

Valid `mood` values (used by `scripts/audio_mix.py` to choose subtle transition SFX):
- `punch` — crisp sub-thump + air snap (hooks, major reveals)
- `tension` — low muted pulse (problem beats)
- `reveal` — soft upward harmonic chime (mechanism breakthroughs)
- `flow` — gentle filtered whoosh (process steps)
- `resolve` — warm resonant chord swell (payoff / outro)
