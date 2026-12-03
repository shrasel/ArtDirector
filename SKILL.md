---
name: art-director
description: Autonomous, token-optimized YouTube Shorts production pipeline. Turns a markdown brief into a broadcast-ready 1080x1920 30fps video with neural voiceover, word-locked tactile motion graphics, circular auto-hiding presenter badge, synced foley/music mastering, high-CTR thumbnail, and 12-panel visual self-QA.
metadata:
  icon: film
---

# ArtDirector — Autonomous YouTube Shorts Pipeline

Produces complete, broadcast-ready `1080×1920` (30fps) YouTube Shorts + high-CTR thumbnails automatically from structured `brief.md` files dropped into `<STUDIO_ROOT>/queue/<slot>/brief.md`.

## Portable Paths & Configuration

Resolve paths dynamically from `<SKILL_DIR>` (the directory containing this `SKILL.md`) and `<STUDIO_ROOT>` (default: `./studio` in the active workspace, or overridden via `STUDIO_ROOT` env var):

- **Brand kit**: `<STUDIO_ROOT>/brand/brand.json` (initialized from `<SKILL_DIR>/templates/brand.example.json`)
- **Queue folder**: `<STUDIO_ROOT>/queue/<slot>/brief.md`
- **Output folder**: `<STUDIO_ROOT>/ready_for_review/<slot>/`
- **Python venv**: `<SKILL_DIR>/.venv/bin/python` (created by `<SKILL_DIR>/scripts/setup.sh`)
- **Scripts**: `<SKILL_DIR>/scripts/` (`generate_voiceover.py`, `render_presenter.py`, `synth_foley_bed.py`, `build_qa_sheet.py`, `hf.sh`, `open_craft_live.sh`)
- **Visual & Thumbnail Rules**: `<SKILL_DIR>/references/visual_rules.md`
- **Optional Live Craft MCP (`--bridge`)**: If the user wants live desktop editing in FilmCraft/SoundCraft/EffectCraft/PhotoCraft/VectorCraft, register the servers in `<SKILL_DIR>/templates/mcp_config.example.json` (which connect via `--mcp --bridge 127.0.0.1:<port>`) and launch the app with `<SKILL_DIR>/scripts/open_craft_live.sh <app>` using `CRAFT_CONTROL_TOKEN`. Otherwise, run headless with HyperFrames (`<SKILL_DIR>/scripts/hf.sh`) + `ffmpeg`.

### Token-Budget & Context Hygiene Rules (MANDATORY)

1. **Zero-Discovery Mode:** Never dump raw MCP `.json` schemas or call `command_list` unless a specific command fails.
2. **Subagent Stage Isolation:** Delegate heavy visual generation to short-lived parallel subagents so bulky intermediate payloads stay out of the main orchestrator context:
   - **Subagent A (High-CTR Thumbnail):** Uses `image-generator` (NO 3D design app) following `references/visual_rules.md`; returns ONLY the final saved `thumbnail_9x16.png` path.
   - **Subagent B (HyperFrames Motion Graphics):** Builds the seek-safe GSAP `1080×1920` motion graphics project, runs `lint` + `check`, and renders `assets/motion/motion_graphics.mp4`; returns ONLY the rendered path and chapter timestamps.
3. **Minimal Visual QA Reads:** Inspect ONLY `thumbnail_9x16.png` and the final 12-panel `qa_contact_sheet.png` in the main context.

---

## Step 0: Slot Discovery & Pre-Flight Guardrails

1. Determine `<slot>` (explicitly requested, or `YYYY-MM-DD_am` / `YYYY-MM-DD_pm` in `delivery.timezone`).
2. Verify `<STUDIO_ROOT>/queue/<slot>/brief.md` exists and `<STUDIO_ROOT>/ready_for_review/<slot>/.done` does not.
3. **Check A (Zero-Cost Word-Count Gate — BEFORE TTS):** Count spoken words across `Narration:` lines. Unless `allow_long_form: true`, if `word_count > 540`, STOP immediately and notify the user.
4. **Check B (Exact Audio Duration Gate — RIGHT AFTER TTS):** Measure `narration_48k.wav` via `ffprobe`. Unless `allow_long_form: true`, if `duration > 176.0s`, STOP immediately before rendering visuals.

---

## Step 1: Voiceover, Word Timings & Lip-Sync

Run `<SKILL_DIR>/scripts/generate_voiceover.py` using `<SKILL_DIR>/.venv/bin/python`:
1. Network synthesis (`--tts-only`, using `audio.voice` and `audio.voice_rate` from `brand.json`, default `en-US-AndrewNeural` at `+3%`).
2. Offline post-processing (`--postprocess-only`) to produce `narration_48k.wav` (48kHz stereo with lead-in/tail), `narration.srt`, `word_timings.json`, and `lipsync_30fps.json`.

---

## Step 2: Parallel Visual Production (Subagent Isolation)

Launch in parallel:
- **Subagent A (High-CTR 9:16 Thumbnail):** Generate a scroll-stopping `1080×1920` PNG (`thumbnail_9x16.png`) using `image-generator` (NO 3D app). Follow `references/visual_rules.md` (high-contrast dark backdrop, 2–4 word mobile-legible hook, 1-second visual metaphor, clean bottom 18%).
- **Subagent B (HyperFrames Motion Graphics):** Build a `1080×1920`, `30 fps` HTML + CSS + offline GSAP project sized to the exact narration duration, enforcing strict in-frame containment (`overflow: hidden`, `>= 64px` horizontal / `>= 96px` vertical safe padding), and render `assets/motion/motion_graphics.mp4`.

---

## Step 3: Circular Auto-Hiding Presenter Badge

Run `<SKILL_DIR>/scripts/render_presenter.py`:
- Uses `--style circle` (260×260 circular badge with brand ring border and soft shadow; falls back to a clean placeholder avatar if `assets.presenter_sprites` is empty).
- Pass `--windows` so the presenter smoothly fades out during full-screen diagrams/comparisons and fades back in on open beats.

---

## Step 4: Synced Foley & Studio Audio Mastering

1. Run `<SKILL_DIR>/scripts/synth_foley_bed.py` to generate `music_bed.wav` + 7 micro-SFX WAVs (`whoosh`, `pop`, `tick`, `lock`, `zoom`, `alert`, `chime`).
2. Mix `narration_48k.wav`, `music_bed.wav` (tucked `-14 dB` under voice), and chapter/card-synced SFX into `master_audio.wav` (48kHz, 24-bit, `-16 LUFS`, `-1.5 dBTP`).

---

## Step 5: Master Composite, Visual Self-QA & Publishing Kit

1. Composite `motion_graphics.mp4` + `presenter_alpha.mov` (at `presenter_overlay_xy`, default `756,1510`) + `master_audio.wav` into `ready_for_review/<slot>/final_short.mp4` (H.264 High, 12 Mbps, 30 fps, AAC 48kHz stereo, `+faststart`).
2. Verify streams with `ffprobe` and generate a 12-panel `qa_contact_sheet.png` via `<SKILL_DIR>/scripts/build_qa_sheet.py`.
3. Visually inspect `thumbnail_9x16.png` and `qa_contact_sheet.png` to confirm zero clipping, crisp hierarchy, and clean auto-hide behavior.
4. Generate `youtube_publishing_kit.md` (5 high-CTR titles ≤ 70 chars, SEO description, exact chapter timestamps, hashtags, tags) and write `.done`.
5. **Optional Delivery (Opt-In via `brand.json`):** Only upload to Google Drive, email, or send macOS notifications if explicitly enabled in `brand.json`.
