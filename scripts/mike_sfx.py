#!/usr/bin/env python3
"""Synthesize whoosh/slam/soft_pop from director.json sfx events and mux under VO."""
from __future__ import annotations

import json
import math
import struct
import subprocess
import sys
import wave
from pathlib import Path

RATE = 24000


def _tone(freq: float, dur: float, gain: float = 0.3, decay: bool = True) -> list[float]:
    n = int(RATE * dur)
    out = []
    for i in range(n):
        t = i / RATE
        env = math.exp(-t * (6 if decay else 1.5)) if decay else 1.0
        out.append(math.sin(2 * math.pi * freq * t) * gain * env)
    return out


def _noise_whoosh(dur: float = 0.18, gain: float = 0.4) -> list[float]:
    n = int(RATE * dur)
    out = []
    for i in range(n):
        t = i / RATE
        # rising then fall — cheap whoosh
        env = math.sin(math.pi * (t / dur)) ** 1.2
        # deterministic pseudo-noise
        nval = math.sin(i * 12.9898) * 43758.5453
        nval = nval - math.floor(nval)
        out.append((nval * 2 - 1) * gain * env)
    return out


def _slam(gain: float = 0.8) -> list[float]:
    # short low thud + click
    a = _tone(90, 0.09, gain=gain * 0.7, decay=True)
    b = _tone(180, 0.05, gain=gain * 0.35, decay=True)
    n = max(len(a), len(b))
    out = [0.0] * n
    for i in range(n):
        if i < len(a):
            out[i] += a[i]
        if i < len(b):
            out[i] += b[i]
    return out


def _soft_pop(gain: float = 0.35) -> list[float]:
    return _tone(520, 0.06, gain=gain, decay=True)


def render_kind(kind: str, gain: float) -> list[float]:
    if kind == "whoosh":
        return _noise_whoosh(0.16, gain=gain)
    if kind == "slam":
        return _slam(gain=gain)
    if kind == "soft_pop":
        return _soft_pop(gain=gain)
    return []


def mix_events(events: list[dict], total_sec: float) -> list[float]:
    total_n = int(RATE * total_sec) + RATE
    buf = [0.0] * total_n
    for ev in events:
        t = float(ev.get("t") or 0)
        kind = (ev.get("kind") or "").lower()
        gain = float(ev.get("gain") or 0.4)
        samp = render_kind(kind, gain)
        start = int(t * RATE)
        for i, v in enumerate(samp):
            j = start + i
            if 0 <= j < len(buf):
                buf[j] += v
    # soft clip
    out = []
    for v in buf:
        if v > 0.95:
            v = 0.95
        if v < -0.95:
            v = -0.95
        out.append(v)
    return out


def write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        frames = b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 30000)) for s in samples)
        w.writeframes(frames)


def main() -> None:
    director = Path("data/director.json")
    voice = Path("assets/blender/mike_voice.wav")
    sfx_path = Path("assets/blender/mike_sfx.wav")
    mixed = Path("assets/blender/mike_voice_sfx.wav")

    events = []
    if director.exists():
        plan = json.loads(director.read_text())
        events = plan.get("sfx") or []

    # duration from voice
    total = 30.0
    if voice.exists():
        with wave.open(str(voice), "rb") as w:
            total = w.getnframes() / float(w.getframerate())

    samples = mix_events(events, total)
    write_wav(sfx_path, samples)
    print("SFX_EVENTS", len(events), "DUR", round(total, 2))

    if not voice.exists():
        print("no voice; sfx only")
        return

    # mix: voice primary, sfx under
    subprocess.check_call([
        "ffmpeg", "-y",
        "-i", str(voice),
        "-i", str(sfx_path),
        "-filter_complex",
        "[1:a]volume=0.55[s];[0:a][s]amix=inputs=2:duration=first:dropout_transition=0",
        str(mixed),
    ])
    # replace voice used downstream
    subprocess.check_call(["cp", str(mixed), str(voice)])
    print("MIXED", mixed, mixed.stat().st_size)


if __name__ == "__main__":
    main()
