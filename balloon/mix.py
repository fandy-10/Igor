"""Сведение звука серии «воздушный шар»: голос (ElevenLabs) + светлая музыка с дакингом + эмбиент (птицы, ветер) + эффекты.

    python3 balloon/mix.py output/balloon_meta.json output/balloon_mix.wav

meta.json пишет balloon/render.cjs из window.META: {TOTAL, SFX: [[t, name, gain], ...], SCENES: [[t0, t1, name], ...]}.
"""
from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sfx as X  # noqa: E402

VOICE = HERE.parent / "voice" / "balloon" / "voice.mp3"
SR = X.SR


def load_voice(n):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(VOICE), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    v = np.frombuffer(p.stdout, np.float32).copy()[:n]
    v = np.pad(v, (0, n - len(v)))
    return v / ((np.max(np.abs(v)) or 1) / 0.9)


def ramp(n, a, b, fade_s=1.0):
    """1 на [a, b) с плавными краями, 0 вне."""
    t = np.arange(n) / SR
    return np.clip(np.minimum((t - a) / fade_s + 1, (b - t) / fade_s), 0, 1).astype(np.float32)


def main(meta_path, out_wav):
    meta = json.loads(Path(meta_path).read_text())
    total = float(meta["TOTAL"])
    n = int(total * SR)
    voice = load_voice(n)

    # дакинг музыки под голос
    hop = 1200
    env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, "same"))
    duck = 1 - 0.55 * np.clip(env / (np.percentile(env[env > 0], 75) + 1e-9), 0, 1)
    duck = np.convolve(duck, np.ones(6000) / 6000, "same").astype(np.float32)

    mus = X.music(total)[:n]
    mus = np.pad(mus, (0, n - len(mus)))
    mus /= (np.max(np.abs(mus)) or 1) / 0.8
    fade = np.ones(n, np.float32)
    fe = int(1.4 * SR)
    fade[-fe:] = np.linspace(1, 0, fe)

    sc = {name: (t0, t1) for t0, t1, name in meta["SCENES"]}
    # эмбиент у земли: птицы + лёгкий ветерок; наверху — ровный ветер
    birds = np.zeros(n, np.float32)
    at = 0.0
    while at < total:
        s = X.birds(4.0)
        birds[int(at * SR):int(at * SR) + len(s)] += s[: max(0, n - int(at * SR))]
        at += 3.6
    birds /= (np.max(np.abs(birds)) or 1)
    breeze = X.lowpass(X.noise(total)[:n], 400)
    breeze /= (np.max(np.abs(breeze)) or 1)
    high = X.bandpass(X.noise(total)[:n], 200, 900) + X.bandpass(X.noise(total)[:n], 900, 2200) * 0.3
    high = high * (0.75 + 0.25 * np.sin(2 * np.pi * 0.21 * np.arange(n) / SR)).astype(np.float32)
    high /= (np.max(np.abs(high)) or 1)
    up = ramp(n, sc["scCold"][0] + 0.5, sc["scLake"][0], 1.5)
    ground = 1 - up
    for name in ("scHist", "scPass"):   # в сепии — без птиц
        t0, t1 = sc[name]
        ground *= 1 - ramp(n, t0, t1, 0.4)
    amb = birds * 0.05 * ground + breeze * 0.05 * ground + high * 0.1 * up
    # в истории (сепия) — музыка тише, как старая плёнка
    mus_gain = np.ones(n, np.float32)
    for name in ("scHist", "scPass"):
        t0, t1 = sc[name]
        mus_gain *= 1 - 0.5 * ramp(n, t0, t1, 0.4)

    fx = np.zeros(n, np.float32)
    cache = {}
    for tm, name, gain in meta["SFX"]:
        if name not in cache:
            s = X.LIB[name]()
            cache[name] = s / (np.max(np.abs(s)) or 1) * 0.8
        s = cache[name]
        i = max(0, int(tm * SR))
        if i >= n:
            continue
        s = s[: n - i]
        fx[i:i + len(s)] += s * gain

    mix = voice + mus * 0.32 * duck * fade * mus_gain + amb + fx * 0.5
    mix /= max(1.0, np.max(np.abs(mix)) / 0.97)
    st = np.stack([mix, mix], 1)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
    print(f"[mix] {out_wav}: {total:.2f} c, {len(meta['SFX'])} звуков")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
