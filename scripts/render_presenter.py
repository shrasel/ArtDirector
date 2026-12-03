#!/usr/bin/env python3
"""Render choreographed On-Stage / Off-Stage 30fps ProRes 4444 presenter alpha overlay.

Supports:
- `--style circle` (default): Compact 260x260 circular badge with ring border, soft drop shadow,
  and smooth scale+opacity auto-hide during full-screen visual chapters.
- `--style bust`: Classic 420x562 lower-third bust overlay with vertical slide-in/out.
- Automatic fallback placeholder avatar if `--sprites` is omitted or missing.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def parse_windows(spec: str, fade: float) -> list[tuple[float, float, float, float]]:
    """Parse 'start-end,start-end' into (enter0, enter1, exit0, exit1)."""
    out = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        s, e = [float(v) for v in chunk.split("-")]
        out.append((s, s + fade, max(s + fade, e - fade), e))
    return out


def stage_presence(t: float, windows: list[tuple[float, float, float, float]]) -> float:
    if not windows:
        return 1.0
    for e0, e1, x0, x1 in windows:
        if e0 <= t <= x1:
            if t < e1:
                return smoothstep((t - e0) / max(1e-4, e1 - e0))
            if t > x0:
                return 1.0 - smoothstep((t - x0) / max(1e-4, x1 - x0))
            return 1.0
    return 0.0


def build_placeholder_sprites(width: int, height: int) -> list[Image.Image]:
    """Generate a clean 5-state geometric presenter placeholder if no sprite sheet is supplied."""
    cells: list[Image.Image] = []
    mouth_heights = [4, 12, 22, 34, 4]
    for idx in range(5):
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        cx, cy = width // 2, int(height * 0.42)
        head_r = int(width * 0.24)
        # Shoulders
        draw.ellipse(
            (cx - int(width * 0.36), int(height * 0.62), cx + int(width * 0.36), int(height * 1.15)),
            fill=(40, 89, 67, 255),
        )
        # Head
        draw.ellipse((cx - head_r, cy - head_r, cx + head_r, cy + head_r), fill=(238, 214, 192, 255))
        # Eyes (blink on idx == 4)
        eye_y = cy - int(head_r * 0.12)
        eye_dx = int(head_r * 0.34)
        if idx == 4:
            draw.line((cx - eye_dx - 8, eye_y, cx - eye_dx + 8, eye_y), fill=(38, 51, 44, 255), width=4)
            draw.line((cx + eye_dx - 8, eye_y, cx + eye_dx + 8, eye_y), fill=(38, 51, 44, 255), width=4)
        else:
            draw.ellipse((cx - eye_dx - 6, eye_y - 6, cx - eye_dx + 6, eye_y + 6), fill=(38, 51, 44, 255))
            draw.ellipse((cx + eye_dx - 6, eye_y - 6, cx + eye_dx + 6, eye_y + 6), fill=(38, 51, 44, 255))
        # Mouth driven by lip-sync state
        mh = mouth_heights[idx]
        my = cy + int(head_r * 0.34)
        draw.rounded_rectangle((cx - 16, my - mh // 2, cx + 16, my + mh // 2), radius=8, fill=(38, 51, 44, 255))
        cells.append(img)
    return cells


def parse_hex_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def main() -> None:
    ap = argparse.ArgumentParser(description="Render lip-synced presenter_alpha.mov (circle or bust)")
    ap.add_argument("--lipsync", required=True, help="Path to lipsync_30fps.json")
    ap.add_argument("--out", required=True, help="Output ProRes 4444 .mov path")
    ap.add_argument("--sprites", default="", help="Optional 5x1 presenter_sprites.png (500x670 per cell)")
    ap.add_argument("--style", choices=["circle", "bust"], default="circle", help="Badge style (default: circle)")
    ap.add_argument("--duration", type=float, default=None, help="Exact duration in seconds")
    ap.add_argument("--windows", default="", help="On-stage windows '0.25-10.5,27.3-63.5' (empty = always on)")
    ap.add_argument("--fade", type=float, default=0.30, help="Transition duration in seconds")
    ap.add_argument("--ring-color", default="#285943", help="Hex color for circular ring border")
    ap.add_argument("--bg-color", default="#FAFAF6", help="Hex color for circular backdrop")
    args = ap.parse_args()

    lip = json.loads(Path(args.lipsync).read_text(encoding="utf-8"))
    states: list[int] = lip["states"]
    fps = int(lip.get("fps", 30))
    n_frames = int(round(args.duration * fps)) if args.duration else len(states)
    windows = parse_windows(args.windows, args.fade)

    is_circle = args.style == "circle"
    W, H = (260, 260) if is_circle else (420, 562)

    sprites_path = Path(args.sprites) if args.sprites else None
    if sprites_path and sprites_path.is_file():
        strip = Image.open(sprites_path).convert("RGBA")
        cell_w = strip.width // 5
        cell_h = strip.height
        if is_circle:
            crop_h = int(cell_h * 0.78)
            cells = [
                strip.crop((i * cell_w, 0, (i + 1) * cell_w, crop_h)).resize((230, 239), Image.Resampling.LANCZOS)
                for i in range(5)
            ]
        else:
            cells = [
                strip.crop((i * cell_w, 0, (i + 1) * cell_w, cell_h)).resize((W, H), Image.Resampling.LANCZOS)
                for i in range(5)
            ]
    else:
        cells = build_placeholder_sprites(230 if is_circle else W, 239 if is_circle else H)

    if is_circle:
        R = 114
        cx, cy = W // 2, H // 2
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse((cx - R, cy - R, cx + R, cy + R), fill=255)
        shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shadow_layer).ellipse((cx - R - 2, cy - R + 4, cx + R + 2, cy + R + 8), fill=(38, 51, 44, 55))
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(6))
        bg_circle = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(bg_circle).ellipse((cx - R, cy - R, cx + R, cy + R), fill=parse_hex_rgba(args.bg_color))
        ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((cx - R, cy - R, cx + R, cy + R), outline=parse_hex_rgba(args.ring_color), width=5)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgba",
            "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
            "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
            str(out_path),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    assert proc.stdin is not None
    blank = bytes(W * H * 4)

    for f in range(n_frames):
        t = f / fps
        p = stage_presence(t, windows)
        if p <= 0.002:
            proc.stdin.write(blank)
            continue
        st = states[f] if f < len(states) else 0
        in_blink = ((f + 29) % 102) in (0, 1, 2, 3) and st <= 1
        spr = cells[4 if in_blink else st]

        if is_circle:
            dy = int(round(math.sin(t * 2.2) * 2.0))
            inner = bg_circle.copy()
            inner.paste(spr, ((W - spr.width) // 2, 16 + dy), spr)
            clipped = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            clipped.paste(inner, (0, 0), mask)
            frame = shadow_layer.copy()
            frame.alpha_composite(clipped)
            frame.alpha_composite(ring)
            if p < 0.998:
                sc = 0.85 + 0.15 * p
                nw, nh = max(2, int(round(W * sc))), max(2, int(round(H * sc)))
                scaled = frame.resize((nw, nh), Image.Resampling.BILINEAR)
                r, g, b, a = scaled.split()
                a = a.point(lambda v, s=p: int(round(v * s)))
                scaled = Image.merge("RGBA", (r, g, b, a))
                out_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                out_img.paste(scaled, ((W - nw) // 2, (H - nh) // 2), scaled)
                frame = out_img
        else:
            y_slide = (1.0 - p) * 180.0
            dy = int(round(math.sin(t * 2.1) * 2.5 + y_slide))
            frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            frame.paste(spr, (0, dy), spr)
            if p < 0.998:
                r, g, b, a = frame.split()
                a = a.point(lambda v, s=p: int(round(v * s)))
                frame = Image.merge("RGBA", (r, g, b, a))

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed with exit code {rc}")
    print(f"Rendered {args.style} presenter ({n_frames} frames, {n_frames / fps:.2f}s) -> {out_path}")


if __name__ == "__main__":
    main()
