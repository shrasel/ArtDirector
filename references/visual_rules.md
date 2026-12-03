# Visual & Thumbnail Design Rules (ArtDirector)

## 1. Strict In-Frame Containment (MANDATORY)
- Wrap the entire `1080×1920` stage in `overflow: hidden`.
- Enforce minimum **`64px` horizontal** and **`96px` vertical** safe margins on every card, text block, connector line, shadow, and animated element.
- Nothing may bleed, overflow, or clip outside the frame edges.

## 2. Selective Tactile Editorial Style
- Blend your brand palette (`brand.json`) with clean SaaS/product-film motion cues:
  - Crisp elevated light cards (`#FAFAF6`) with subtle borders and soft shadows.
  - Stacked folder-style tab cards and stat/status pills (`WORDS <= 540 ✓`, `100% AUTO`).
  - Solid vs. dashed-border comparison cards for "Before vs. After" beats.
  - Subtle bottom audio waveform anchor.
  - Seek-safe `gsap.fromTo` animations locked to `word_timings.json` (never CSS transitions for timed beats).

## 3. Compact Circular Presenter Badge with Auto-Hide
- Render at `260×260` (`--style circle`) with a crisp brand-colored ring border and soft drop shadow.
- Position inside the lower-right safe zone (`x=756, y=1510`) above the footer progress pills.
- **Auto-hide** (smooth `0.30s` scale + opacity fade-out) whenever a full-screen comparison, hub-and-spoke diagram, or dense card stack fills the canvas; fade smoothly back in on open beats.

## 4. High-CTR 9:16 Shorts Thumbnail Rules (NO 3D Design App)
- **No 3D app / clunky 3D props.** Use `image-generator` (or PhotoCraft) for modern, high-CTR editorial thumbnails.
- **High-contrast backdrop:** Deep dark brand backdrop (e.g., `#141D18`) so the thumbnail pops on mobile feeds.
- **2–4 word mobile-legible hook** in the top third (`AI EDITS ITSELF.`, `ZERO TIMELINE`).
- **1-second visual metaphor:** One clear focal story representing the video (e.g., `brief.md` beaming into a glowing video timeline).
- **Bottom 18% clean:** Keep the lower area clear of text for YouTube Shorts UI overlays.
