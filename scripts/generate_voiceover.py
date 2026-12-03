#!/usr/bin/env python3
"""
Studio Voiceover Generator (Edge-TTS Default Voice Engine — en-US-AndrewNeural @ +3%)
Generates:
  1. narration_raw.mp3   (Raw 24kHz Edge-TTS stream)
  2. narration_subs.srt  (Raw Edge-TTS sentence/phrase SubMaker SRT)
  3. narration_48k.wav   (48 kHz, 24-bit stereo WAV with 400ms lead-in & 1.4s tail padding)
  4. narration.srt       (Exact SRT timestamps shifted by +lead_in_ms to align with narration_48k.wav)
  5. lipsync_30fps.json  (30 fps RMS mouth-state envelope: 0=smile/closed, 1=small, 2=medium, 3=wide)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import subprocess
from pathlib import Path

import edge_tts
import numpy as np
import soundfile as sf

STUDIO_DIR = Path(__file__).resolve().parent.parent


def parse_brief_frontmatter_and_body(brief_path: Path) -> tuple[dict[str, str], str]:
    raw = brief_path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            fm_text, body = parts[1], parts[2]
            for line in fm_text.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, body


def extract_spoken_paragraphs(body: str) -> list[str]:
    """
    Supports both:
      A) Standard [Hook] / [Main] / [Close] prose briefs
      B) Storyboard briefs with [0:00–0:12], Visual:, Narration:, On-screen text/labels:
    """
    has_narration_markers = bool(re.search(r"(?m)^\s*Narration\s*:", body))
    if has_narration_markers:
        paragraphs: list[str] = []
        in_narration = False
        current: list[str] = []
        stop_label_re = re.compile(
            r"^\s*(\[.*\]|Visual\s*:|On-screen[^:]*:|Audio\s*:|SFX\s*:|Text\s*:)",
            re.IGNORECASE,
        )
        for line in body.splitlines():
            s = line.strip()
            if re.match(r"^Narration\s*:", s, flags=re.IGNORECASE):
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                in_narration = True
                rest = re.sub(r"^Narration\s*:\s*", "", s, flags=re.IGNORECASE).strip()
                if rest:
                    current.append(rest)
                continue
            if stop_label_re.match(s):
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                in_narration = False
                continue
            if in_narration:
                if not s:
                    if current:
                        paragraphs.append(" ".join(current))
                        current = []
                else:
                    current.append(s)
        if current:
            paragraphs.append(" ".join(current))
        cleaned = []
        for p in paragraphs:
            # Strip outer smart/straight quotes wrapping spoken narration lines
            p_clean = p.strip().strip('“”"')
            p_clean = re.sub(r"\s+", " ", p_clean).strip()
            if p_clean:
                cleaned.append(p_clean)
        return cleaned

    # Standard [Hook] / [Main] / [Close] format
    paragraphs = []
    current = []
    for line in body.splitlines():
        s = line.strip()
        if not s:
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        if re.match(r"^\[.*\]", s) or s.startswith("#"):
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        current.append(s)
    if current:
        paragraphs.append(" ".join(current))
    return [re.sub(r"\s+", " ", p).strip() for p in paragraphs if p.strip()]


def parse_srt_ts(ts: str) -> float:
    hh, mm, rest = ts.strip().split(":")
    ss, ms = rest.replace(".", ",").split(",")
    return int(hh) * 3600 + int(mm) * 60 + int(ss) + int(ms) / 1000.0


def format_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000.0)))
    hh = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    mm = rem // 60_000
    rem %= 60_000
    ss = rem // 1000
    ms = rem % 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def shift_srt(srt_text: str, offset_sec: float) -> str:
    out_lines: list[str] = []
    ts_re = re.compile(r"^(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})$")
    for line in srt_text.splitlines():
        m = ts_re.match(line.strip())
        if m:
            t0 = parse_srt_ts(m.group(1)) + offset_sec
            t1 = parse_srt_ts(m.group(2)) + offset_sec
            out_lines.append(f"{format_srt_ts(t0)} --> {format_srt_ts(t1)}")
        else:
            out_lines.append(line)
    return "\n".join(out_lines).strip() + "\n"


def compute_lipsync_30fps(wav_path: Path, fps: int = 30) -> list[int]:
    audio, sr = sf.read(str(wav_path), always_2d=True)
    mono = audio.mean(axis=1)
    hop = sr / fps
    n_frames = int(math.ceil(len(mono) / hop))
    rms_vals = []
    for i in range(n_frames):
        s0 = int(round(i * hop))
        s1 = min(len(mono), int(round((i + 1) * hop)))
        chunk = mono[s0:s1]
        rms_vals.append(float(np.sqrt(np.mean(chunk ** 2))) if chunk.size else 0.0)
    peak = max(max(rms_vals, default=0.0), 1e-6)
    states = []
    for r in rms_vals:
        norm = r / peak
        if norm < 0.08:
            states.append(0)
        elif norm < 0.28:
            states.append(1)
        elif norm < 0.58:
            states.append(2)
        else:
            states.append(3)
    return states


async def synthesize_edge_tts(
    text: str, voice: str, rate: str, out_mp3: Path, out_raw_srt: Path, out_raw_words: Path | None = None
) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_raw_srt.parent.mkdir(parents=True, exist_ok=True)
    comm = edge_tts.Communicate(text, voice, rate=rate)
    submaker = edge_tts.SubMaker()
    word_events: list[dict] = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)
                word_events.append(
                    {
                        "type": chunk["type"],
                        "text": chunk.get("text", ""),
                        "offset_sec": round(chunk.get("offset", 0) / 10_000_000.0, 4),
                        "duration_sec": round(chunk.get("duration", 0) / 10_000_000.0, 4),
                    }
                )
    out_raw_srt.write_text(submaker.get_srt(), encoding="utf-8")
    if out_raw_words is not None:
        out_raw_words.write_text(json.dumps(word_events, indent=2), encoding="utf-8")


def main() -> None:
    brand_path = STUDIO_DIR / "brand" / "brand.json"
    brand = json.loads(brand_path.read_text(encoding="utf-8")) if brand_path.exists() else {}
    audio_cfg = brand.get("audio", {})

    parser = argparse.ArgumentParser(description="Generate Edge-TTS voiceover + SRT + 30fps lip-sync")
    parser.add_argument("--text", type=str, default=None, help="Direct narration text")
    parser.add_argument("--brief", type=str, default=None, help="Path to brief.md")
    parser.add_argument("--out-wav", type=str, required=True, help="Output 48kHz 24-bit stereo WAV path")
    parser.add_argument("--out-srt", type=str, default=None, help="Output .srt subtitle path (lead-in shifted)")
    parser.add_argument("--out-lipsync", type=str, default=None, help="Output 30fps lip-sync JSON path")
    parser.add_argument("--voice", type=str, default=audio_cfg.get("voice", "en-US-AndrewNeural"))
    parser.add_argument("--rate", type=str, default=None, help="Edge-TTS rate, e.g. '+3%'")
    parser.add_argument("--lead-in-ms", type=int, default=int(audio_cfg.get("lead_in_ms", 400)))
    parser.add_argument("--tail-pad-sec", type=float, default=float(audio_cfg.get("tail_pad_sec", 1.4)))
    parser.add_argument("--tts-only", action="store_true", help="Only run Edge-TTS network synthesis to narration_raw.mp3 + narration_subs.srt")
    parser.add_argument("--postprocess-only", action="store_true", help="Only run offline ffmpeg WAV conversion, SRT shift, and 30fps lip-sync")
    args = parser.parse_args()

    out_wav = Path(args.out_wav)
    audio_dir = out_wav.parent
    audio_dir.mkdir(parents=True, exist_ok=True)
    raw_mp3 = audio_dir / "narration_raw.mp3"
    raw_srt = audio_dir / "narration_subs.srt"
    raw_words = audio_dir / "word_boundaries_raw.json"
    shifted_words = audio_dir / "word_timings.json"
    clean_txt = audio_dir / "script_clean.txt"

    brief_rate = None
    if args.brief:
        meta, body = parse_brief_frontmatter_and_body(Path(args.brief))
        paragraphs = extract_spoken_paragraphs(body)
        brief_rate = meta.get("voice_rate")
    elif args.text:
        paragraphs = [args.text.strip()]
    else:
        paragraphs = []

    rate = args.rate or brief_rate or audio_cfg.get("voice_rate", "+3%")

    if not args.postprocess_only:
        if not paragraphs:
            raise SystemExit("No spoken narration found in input.")
        narration_text = "\n\n".join(paragraphs)
        clean_txt.write_text(narration_text + "\n", encoding="utf-8")
        word_count = len(narration_text.split())
        print(f"Synthesizing {word_count} words ({len(paragraphs)} blocks) with {args.voice} ({rate})...")
        asyncio.run(synthesize_edge_tts(narration_text, args.voice, rate, raw_mp3, raw_srt, raw_words))
        print(f"Wrote raw MP3 -> {raw_mp3}")
        if args.tts_only:
            return

    if not raw_mp3.exists():
        raise SystemExit(f"Missing raw MP3 for postprocessing: {raw_mp3}")

    # Convert to 48 kHz 24-bit stereo WAV with exact 400ms lead-in and 1.4s tail padding
    af_chain = f"adelay={args.lead_in_ms}|{args.lead_in_ms},apad=pad_dur={args.tail_pad_sec}"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_mp3),
            "-af",
            af_chain,
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s24le",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    if args.out_srt and raw_srt.exists():
        srt_path = Path(args.out_srt)
        srt_path.parent.mkdir(parents=True, exist_ok=True)
        shifted = shift_srt(raw_srt.read_text(encoding="utf-8"), args.lead_in_ms / 1000.0)
        srt_path.write_text(shifted, encoding="utf-8")

    if raw_words.exists():
        lead_sec = args.lead_in_ms / 1000.0
        ev_list = json.loads(raw_words.read_text(encoding="utf-8"))
        for ev in ev_list:
            ev["start_sec"] = round(ev["offset_sec"] + lead_sec, 4)
            ev["end_sec"] = round(ev["offset_sec"] + ev["duration_sec"] + lead_sec, 4)
        shifted_words.write_text(json.dumps(ev_list, indent=2), encoding="utf-8")

    if args.out_lipsync:
        lip_path = Path(args.out_lipsync)
        lip_path.parent.mkdir(parents=True, exist_ok=True)
        states = compute_lipsync_30fps(out_wav, fps=30)
        lip_path.write_text(
            json.dumps({"fps": 30, "frame_count": len(states), "states": states}),
            encoding="utf-8",
        )

    info = sf.info(str(out_wav))
    print(f"Done! Wrote {info.duration:.2f}s ({info.samplerate}Hz, {info.channels}ch) -> {out_wav}")


if __name__ == "__main__":
    main()
