#!/usr/bin/env python3
"""Synthesize 48kHz 24-bit stereo editorial Rhodes music bed + word-synced micro-SFX."""
from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000


def write_wav(path: Path, data: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    peak = float(np.max(np.abs(data))) if data.size else 1.0
    if peak > 0.95:
        data = data * (0.95 / peak)
    sf.write(str(path), data.astype(np.float32), SR, subtype="PCM_24")


def synth_music_bed(duration: float) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n, dtype=np.float64) / SR
    # Warm editorial Natural Sage Rhodes chord progression (Fmaj7 -> Em7 -> Dm7 -> Cmaj9)
    chords = [
        [174.61, 220.00, 261.63, 329.63],
        [164.81, 196.00, 246.94, 293.66],
        [146.83, 174.61, 220.00, 261.63],
        [130.81, 196.00, 246.94, 293.66],
    ]
    bar_sec = 4.0
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    idx = 0
    pos = 0.0
    while pos < duration:
        i0 = int(pos * SR)
        i1 = min(n, int((pos + bar_sec + 0.4) * SR))
        lt = np.arange(i1 - i0, dtype=np.float64) / SR
        env = np.minimum(1.0, lt / 0.18) * np.exp(-lt * 0.42)
        for j, freq in enumerate(chords[idx % len(chords)]):
            sig = (np.sin(2 * np.pi * freq * lt) + 0.25 * np.sin(2 * np.pi * freq * 2 * lt)) * env * 0.08
            pan = 0.35 + 0.3 * (j / 3.0)
            left[i0:i1] += sig * (1.0 - pan)
            right[i0:i1] += sig * pan
        idx += 1
        pos += bar_sec
    # Gentle fade-in / fade-out
    fade_in = np.minimum(1.0, t / 1.2)
    fade_out = np.minimum(1.0, np.maximum(0.0, (duration - t) / 1.8))
    env_all = fade_in * fade_out
    return np.stack([left * env_all, right * env_all], axis=1)


def synth_sfx(out_dir: Path) -> None:
    rng = np.random.default_rng(42)

    # 1. Whoosh (chapter pan)
    t = np.arange(int(0.48 * SR)) / SR
    noise = rng.standard_normal(len(t))
    env = np.sin(np.pi * t / t[-1]) ** 1.6
    # Simple low-pass moving average for warm airy sweep
    k = np.ones(28) / 28.0
    whoosh = np.convolve(noise, k, mode="same") * env * 0.45
    write_wav(out_dir / "sfx_whoosh.wav", whoosh)

    # 2. Pop (card reveal)
    t = np.arange(int(0.14 * SR)) / SR
    freq = 280.0 + 420.0 * np.exp(-t * 32.0)
    pop = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 34.0) * 0.55
    write_wav(out_dir / "sfx_pop.wav", pop)

    # 3. Chime (payoff / state unlock)
    t = np.arange(int(0.55 * SR)) / SR
    chime = (np.sin(2 * np.pi * 880 * t) * 0.4 + np.sin(2 * np.pi * 1318.5 * t) * 0.28) * np.exp(-t * 6.5)
    write_wav(out_dir / "sfx_chime.wav", chime)

    # 4. Tick (MCP tool call / code line)
    t = np.arange(int(0.045 * SR)) / SR
    tick = np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 110.0) * 0.45
    write_wav(out_dir / "sfx_tick.wav", tick)

    # 5. Alert (stalled_72h / exception)
    t = np.arange(int(0.32 * SR)) / SR
    alert = (np.sin(2 * np.pi * 440 * t) + 0.5 * np.sin(2 * np.pi * 622.25 * t)) * np.exp(-t * 9.0) * 0.35
    write_wav(out_dir / "sfx_alert.wav", alert)

    # 6. Lock (deterministic policy gate)
    t = np.arange(int(0.16 * SR)) / SR
    lock = (np.sin(2 * np.pi * 220 * t) * np.exp(-t * 28.0) + np.sin(2 * np.pi * 920 * t) * np.exp(-t * 55.0)) * 0.5
    write_wav(out_dir / "sfx_lock.wav", lock)

    # 7. Zoom swell (macro push-in)
    t = np.arange(int(0.60 * SR)) / SR
    zoom = np.sin(2 * np.pi * (85.0 + 45.0 * (t / t[-1])) * t) * (np.sin(np.pi * t / t[-1]) ** 1.4) * 0.32
    write_wav(out_dir / "sfx_zoom.wav", zoom)


def main() -> None:
    ap = argparse.ArgumentParser(description="Synthesize 48kHz music bed and word-synced micro-SFX")
    ap.add_argument("--duration", type=float, required=True, help="Total duration in seconds")
    ap.add_argument("--out-dir", required=True, help="Output audio directory")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    write_wav(out_dir / "music_bed.wav", synth_music_bed(args.duration))
    synth_sfx(out_dir)
    print(f"Synthesized music_bed.wav ({args.duration:.2f}s) + 7 micro-SFX WAVs -> {out_dir}")


if __name__ == "__main__":
    main()
