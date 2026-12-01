#!/usr/bin/env python3
"""Звук: озвучка ElevenLabs + синтезированная подложка + SFX на событиях монтажа.

Музыка и эффекты генерируются кодом (numpy), без внешних сэмплов.
Мастер: -14 LUFS (ffmpeg loudnorm). Результат: build/mix.wav
"""
from __future__ import annotations

import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scenes as S  # noqa: E402

SR = 48000
BUILD = HERE / "build"
RNG = np.random.default_rng(7)


def read_wav(p):
    with wave.open(str(p)) as f:
        a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
        if f.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(1)
    return a


def env(n, a=0.005, d=0.3, curve=4.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d * curve / 4)
    return e.astype(np.float32)


def lowpass(x, fc):
    """однополюсный НЧ-фильтр"""
    k = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    # векторно через lfilter-эквивалент
    from scipy.signal import lfilter
    return lfilter([1 - k], [1, -k], x).astype(np.float32)


def bandpass(x, lo, hi):
    from scipy.signal import butter, sosfilt
    sos = butter(2, [lo, hi], btype="band", fs=SR, output="sos")
    return sosfilt(sos, x).astype(np.float32)


def highpass(x, fc):
    from scipy.signal import butter, sosfilt
    sos = butter(2, fc, btype="high", fs=SR, output="sos")
    return sosfilt(sos, x).astype(np.float32)


# ----------------------------------------------------------------------------- SFX
def sfx_hit(strength=1.0):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 95 * np.exp(-t * 9) + 42
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.22)
    noise = bandpass(RNG.normal(0, 1, n).astype(np.float32), 1800, 7000) * env(n, 0.001, 0.09) * 0.5
    return (thump * 0.9 + noise) * strength


def sfx_boom():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    f = 70 * np.exp(-t * 2.5) + 28
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.004, 1.2)
    nz = lowpass(RNG.normal(0, 1, n).astype(np.float32), 900) * env(n, 0.002, 0.6) * 1.2
    return sub * 1.1 + nz


def sfx_riser(dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = highpass(RNG.normal(0, 1, n).astype(np.float32), 2500) * (t / dur) ** 2.5 * 0.6
    return x


def sfx_whoosh():
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    x = RNG.normal(0, 1, n).astype(np.float32)
    out = np.zeros(n, np.float32)
    # скользящая полоса: три блока
    for k, (lo, hi) in enumerate(((300, 1200), (900, 3500), (2500, 8000))):
        seg = bandpass(x, lo, hi)
        w_ = np.exp(-((t - (0.08 + k * 0.1)) / 0.08) ** 2)
        out += seg * w_
    return out * 0.9


def sfx_click():
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2400 * t) * env(n, 0.0005, 0.012) + RNG.normal(0, 0.4, n) * env(n, 0.0003, 0.006)) * 0.9


def sfx_shimmer(f0=1760):
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((f0, f0 * 1.5, f0 * 2.01, f0 * 2.98)))
    return x * env(n, 0.004, 0.5) * 0.12


def sfx_pop():
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    f = 700 * np.exp(-t * 30) + 160
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.07) * 0.7


def sfx_tick():
    n = int(0.03 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * 3200 * t) * env(n, 0.0005, 0.01) * 0.25


def sfx_ding():
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t)) * env(n, 0.002, 0.5) * 0.3


# ----------------------------------------------------------------------------- музыка
def music(T):
    n = int(T * SR)
    t = np.arange(n) / SR
    bpm = 100
    beat = 60 / bpm
    # гармония: Am - F - Dm - E (по 2 такта)
    prog = [(110.0, [220.0, 261.6, 329.6]), (87.3, [174.6, 220.0, 261.6]), (73.4, [146.8, 174.6, 220.0]),
            (82.4, [164.8, 207.7, 246.9])]
    bar = beat * 4
    out = np.zeros(n, np.float32)
    seg_len = bar * 2
    for i in range(int(T / seg_len) + 1):
        root, ch = prog[i % 4]
        s0 = int(i * seg_len * SR)
        s1 = min(n, int((i + 1) * seg_len * SR) + int(0.3 * SR))
        if s0 >= n:
            break
        tt = (np.arange(s1 - s0) / SR).astype(np.float32)
        fade = np.minimum(1, tt / 0.25) * np.minimum(1, np.maximum(0, (s1 - s0) / SR - tt) / 0.3)
        pad = np.zeros(s1 - s0, np.float32)
        for f in ch:
            for det in (-0.6, 0.6):
                ph = 2 * np.pi * (f + det) * tt
                pad += (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)).astype(np.float32)
        sub = np.sin(2 * np.pi * root / 2 * tt) * 1.4
        out[s0:s1] += (pad * 0.05 + sub * 0.25) * fade
    out = lowpass(out, 2200)
    # пульс: бочка на каждую долю, хэт на слабые
    for k in range(int(T / beat) + 1):
        s = int(k * beat * SR)
        if s >= n:
            break
        kick = sfx_hit(0.55)[: int(0.35 * SR)]
        e = min(n, s + len(kick))
        out[s:e] += kick[: e - s] * 0.55
        h = int((k + 0.5) * beat * SR)
        hat = highpass(RNG.normal(0, 1, int(0.04 * SR)).astype(np.float32), 7000) * env(int(0.04 * SR), 0.0005, 0.02)
        e = min(n, h + len(hat))
        if h < n:
            out[h:e] += hat[: e - h] * 0.08
    # тёмный гул
    out += (lowpass(RNG.normal(0, 1, n).astype(np.float32), 200) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * t / 7))).astype(np.float32)
    return out


def add(buf, x, t, gain):
    s = int(t * SR)
    if s < 0:
        x = x[-s:]
        s = 0
    e = min(len(buf), s + len(x))
    if e > s:
        buf[s:e] += x[: e - s] * gain


def main():
    T = S.T_END
    n = int(T * SR)
    voice = np.zeros(n, np.float32)
    v = read_wav(BUILD / "voice.wav")
    voice[: min(n, len(v))] = v[:n]
    mus = music(T)
    # сайдчейн: музыка тише, когда говорит голос
    ve = np.convolve(np.abs(voice), np.ones(2400) / 2400, "same")
    duck = 1 - 0.5 * np.clip(ve / (ve.max() * 0.25 + 1e-9), 0, 1)
    mus *= duck.astype(np.float32)
    fx = np.zeros(n, np.float32)
    for i, (st, _, kind) in enumerate(S.SHOTS):
        if i == 0:
            continue
        if kind == "flash":
            add(fx, sfx_hit(0.8), st - 0.01, 0.55)
        elif kind == "impact":
            add(fx, sfx_boom(), st, 0.7)
            add(fx, sfx_riser(0.3), st - 0.3, 0.6)
        elif kind == "white":
            add(fx, sfx_riser(0.35), st - 0.35, 0.7)
            add(fx, sfx_boom(), st, 0.65)
        elif kind == "whip":
            add(fx, sfx_whoosh(), st - 0.2, 0.8)
        elif kind in ("dissolve", "zoomfade"):
            add(fx, sfx_shimmer(1320), st - 0.1, 0.9)
            add(fx, sfx_whoosh(), st - 0.2, 0.35)
    for ev in S.EXTRA_WHITE:
        add(fx, sfx_riser(0.3), ev - 0.3, 0.6)
        add(fx, sfx_boom(), ev, 0.6)
    # шов петли: удар на последних кадрах, хвост в начале
    hit = sfx_hit(1.0)
    add(fx, hit, S.LOOP_EV, 0.6)
    tail = int((T - S.LOOP_EV) * SR)
    add(fx, hit[tail:], 0.0, 0.6)
    # события в планах
    w, cap = S.w, S.cap
    add(fx, sfx_click(), cap(1) - 0.16, 0.9)
    add(fx, sfx_pop(), cap(1) - 0.16, 0.5)
    for tt in (w("СЛЕПОЙ"), w("СЛЕПОЙ") + 0.12):
        add(fx, sfx_pop(), tt, 0.35)
    for tt, f0 in ((w("НОЧНОЕ"), 1760), (w("АЛУКАРДА"), 2093), (w("ГЛАЗА", 2), 1568), (w("ШЕСТНАДЦАТЬ"), 1760),
                   (w("СЕТЧАТКА"), 1318), (w("ПАЛОЧЕК"), 1760), (w("ФОТОН") - 0.05, 2349), (w("ТРИДЦАТЬ"), 1568),
                   (w("МИЛЛИОН"), 1760), (w("НОЧНОЕ", 2), 1760), (cap(50) + 0.45, 2093), (cap(54) + 0.1, 1568)):
        add(fx, sfx_shimmer(f0), tt, 1.0)
        add(fx, sfx_hit(0.5), tt, 0.25)
    add(fx, sfx_pop(), cap(6) + 0.08, 0.5)
    add(fx, sfx_ding(), w("ВСПЫШКА") - 0.25, 0.6)
    add(fx, sfx_click(), cap(53) + 0.05, 0.9)
    # тики счётчиков
    for a, b in ((cap(2) + 0.05, cap(2) + 0.85), (w("ДВУХ"), w("МИЛЛИМЕТРОВ") + 0.2), (w("СТО"), w("ПАЛОЧЕК") + 0.1),
                 (cap(31) + 0.1, w("ТРИДЦАТЬ") + 0.1), (w("СТАНОВИТСЯ") - 0.1, w("МИЛЛИОН") + 0.15)):
        tt = a
        while tt < b:
            add(fx, sfx_tick(), tt, 1.0)
            tt += 0.055
    # мастер
    mix = voice * 1.0 + mus * 0.22 + fx * 0.32
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.9
    stereo = np.stack([mix, mix], 1)
    raw = BUILD / "mix_raw.wav"
    with wave.open(str(raw), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((stereo * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                    "acompressor=threshold=-18dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.2:LRA=4",
                    "-ar", str(SR), str(BUILD / "mix.wav")], check=True)
    print("mix ->", BUILD / "mix.wav")


if __name__ == "__main__":
    main()
