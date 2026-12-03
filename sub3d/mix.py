"""Сведение звука серии: голос (ElevenLabs) + морская музыка с дакингом + подводный эмбиент + звуковые эффекты.

    python3 sub3d/mix.py output/sub3d_meta.json output/sub3d_mix.wav

meta.json пишет sub3d/render.cjs из window.META: {TOTAL, SFX: [[t, name, gain], ...], SCENES: [[t0, t1, name], ...]}.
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

VOICE = HERE.parent / "voice" / "sub3d" / "voice.mp3"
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

    # подводный эмбиент: от погружения до финала (кроме вида через перископ над водой)
    sc = {name: (t0, t1) for t0, t1, name in meta["SCENES"]}
    a, b = sc["scFill"][0] + 1.5, sc["scRocket"][0]
    amb = X.lowpass(X.noise(total)[:n], 220) * 0.5 + X.lowpass(X.noise(total)[:n], 60) * 1.2
    amb = amb / (np.max(np.abs(amb)) or 1) * 0.12 * ramp(n, a, b, 1.2)
    g0, g1 = sc["scGull"]
    amb *= 1 - ramp(n, g0 + (g1 - g0) * 0.45, g1, 0.3) * 0.8
    # в истории (сепия) — музыка тише, как старая плёнка
    mus_gain = np.ones(n, np.float32)
    for name in ("scHistory", "scHist1945"):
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
