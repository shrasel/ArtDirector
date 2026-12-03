#!/usr/bin/env python3
"""Generate a labeled 12-panel (4x3) QA contact sheet PNG from final_short.mp4."""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw


def probe_duration(video: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
        text=True,
    ).strip()
    return float(out)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build a timestamped QA contact sheet PNG")
    ap.add_argument("--video", required=True, help="Input MP4 video")
    ap.add_argument("--out", required=True, help="Output qa_contact_sheet.png")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--rows", type=int, default=3)
    ap.add_argument("--tile-w", type=int, default=360)
    args = ap.parse_args()

    video = Path(args.video)
    dur = probe_duration(video)
    total = args.cols * args.rows
    times = [dur * (i + 0.5) / total for i in range(total)]

    tiles: list[tuple[float, Image.Image]] = []
    with tempfile.TemporaryDirectory() as td:
        for idx, ts in enumerate(times):
            frame_p = Path(td) / f"f_{idx:02d}.png"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={args.tile_w}:-1", str(frame_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            tiles.append((ts, Image.open(frame_p).convert("RGB")))

    tw, th = tiles[0][1].size
    sheet = Image.new("RGB", (tw * args.cols, th * args.rows), (244, 245, 239))
    draw = ImageDraw.Draw(sheet)
    for idx, (ts, im) in enumerate(tiles):
        r, c = divmod(idx, args.cols)
        x0, y0 = c * tw, r * th
        sheet.paste(im, (x0, y0))
        mm, ss = divmod(int(ts), 60)
        draw.rectangle([x0 + 8, y0 + 8, x0 + 96, y0 + 34], fill=(38, 51, 44))
        draw.text((x0 + 16, y0 + 14), f"{mm}:{ss:02d}", fill=(250, 250, 246))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    print(f"Saved {args.cols}x{args.rows} QA contact sheet ({sheet.size[0]}x{sheet.size[1]}) -> {out_path}")


if __name__ == "__main__":
    main()
