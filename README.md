# ArtDirector — Autonomous AI Video Editing Skill for Antigravity

Turn a 2-minute markdown brief (`brief.md`) into a broadcast-ready `1080×1920` (30 fps) YouTube Short with neural voiceover, word-locked tactile motion graphics, a compact circular auto-hiding presenter badge, synced sound effects, a high-CTR thumbnail, and automated 12-panel visual self-QA.

## Architecture

```mermaid
flowchart LR
    A["brief.md<br/>(Queue)"] --> B["Pre-Flight Gates<br/>(<= 540 words / <= 176s)"]
    B --> C["Voice Engine<br/>(Edge-TTS + SRT + 30fps Lip-Sync)"]
    C --> D["Subagent A<br/>High-CTR 9:16 Thumbnail"]
    C --> E["Subagent B<br/>HyperFrames Motion Graphics"]
    C --> F["Circular Presenter<br/>(Auto-Hide Alpha)"]
    C --> G["Foley + Audio Master<br/>(-16 LUFS)"]
    D --> H["Final Composite<br/>(final_short.mp4)"]
    E --> H
    F --> H
    G --> H
    H --> I["12-Panel Visual Self-QA<br/>+ YouTube Publishing Kit"]
```

## Key Features
- **Zero Hardcoded Paths or Secrets:** Fully parameterized via `brand.json` and `STUDIO_ROOT`.
- **Token-Optimized by Design:** Zero-Discovery Mode, parallel subagent isolation, hard pre-flight word/duration gates, and a 2-image visual QA cap.
- **Strict In-Frame Containment:** Every card, shadow, connector, and kinetic effect stays inside `1080×1920` safe margins (`>= 64px` horizontal / `>= 96px` vertical).
- **Circular Auto-Hiding Presenter Badge:** Lip-synced 30fps ProRes 4444 circular badge that smoothly fades out during full-screen diagrams and fades back in on open beats (includes a built-in placeholder avatar if you don't supply custom sprites).
- **High-CTR Thumbnails (No 3D App Required):** Generates scroll-stopping dark-contrast mobile thumbnails directly.

## 60-Second Quickstart

### 1. Install the Skill
Clone this repository into your Antigravity skills directory (global or workspace):

```bash
git clone https://github.com/shrasel/ArtDirector.git ~/.gemini/config/skills/art-director
```

### 2. Run Setup
Install Python dependencies (`edge-tts`, `Pillow`, `numpy`, `scipy`) and initialize your starter `studio/` workspace:

```bash
cd ~/.gemini/config/skills/art-director
./scripts/setup.sh
```

> **Prerequisites:** `python3` (3.10+), `ffmpeg`, `ffprobe`, and `node` (18+, for HyperFrames) on your `PATH`.

### Optional: Live Craft MCP & `--bridge` CLI Setup
ArtDirector works out of the box with **HyperFrames + FFmpeg + Edge-TTS** (zero desktop apps required). If you also want live desktop editing in **FilmCraft, SoundCraft, EffectCraft, PhotoCraft, or VectorCraft**:
1. Generate a local control token:
   ```bash
   export CRAFT_CONTROL_TOKEN="$(openssl rand -hex 32)"
   ```
2. Copy the server entries from `templates/mcp_config.example.json` into your Antigravity MCP config (`~/.gemini/antigravity/mcp_config.json`), replacing `<YOUR_CONTROL_TOKEN>` with your token. Each server uses `--mcp --bridge 127.0.0.1:<port>` to attach to the live app.
3. Launch the live desktop app(s) with `--control <port>`:
   ```bash
   ./scripts/open_craft_live.sh filmcraft   # or: all
   ```

### 3. Produce Your First Video
1. Copy `templates/brief.example.md` to `studio/queue/2026-12-03_am/brief.md` (or write your own).
2. Customize colors, voice, or presenter sprites in `studio/brand/brand.json`.
3. Ask Antigravity:
   > *"Run the `art-director` skill for slot `2026-12-03_am`."*

## Repository Structure

```text
ArtDirector/
├── SKILL.md                      # Antigravity skill definition
├── README.md                     # Documentation & quickstart
├── LICENSE                       # MIT License
├── requirements.txt              # Python dependencies
├── scripts/
│   ├── setup.sh                  # 1-command bootstrap script
│   ├── generate_voiceover.py     # Edge-TTS + SRT + word timings + 30fps lip-sync
│   ├── render_presenter.py       # Circular / bust lip-synced alpha renderer
│   ├── synth_foley_bed.py        # Editorial Rhodes music bed + 7 micro-SFX WAVs
│   └── build_qa_sheet.py         # 12-panel (4x3) visual QA contact sheet
├── templates/
│   ├── brand.example.json        # Starter Natural Sage brand kit
│   └── brief.example.md          # Sample script brief
└── references/
    └── visual_rules.md           # In-frame containment & high-CTR thumbnail rules
```

## License

MIT — see [LICENSE](LICENSE).
