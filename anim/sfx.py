"""Процедурный звук: музыка, атмосфера и эффекты синтезируются numpy/scipy, голос — ElevenLabs.

Шины: music, amb (атмосфера), fx (эффекты), voice. Музыка и атмосфера приглушаются под голос,
всё уходит в стерео с реверберацией. Итог — float32 [N, 2].
"""
from __future__ import annotations

import math
import wave

import numpy as np
from scipy import signal

SR = 48000
RNG = np.random.default_rng(1234)


def note(name: str) -> float:
    """'D3' -> частота."""
    names = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5, "F": -4, "F#": -3, "Gb": -3,
             "G": -2, "G#": -1, "Ab": -1, "A": 0, "A#": 1, "Bb": 1, "B": 2}
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[n] + (o - 4) * 12) / 12)


def env(n, a=0.01, r=0.2, hold=None, curve=2.0):
    """ADSR-упрощение: атака a, спад r (секунды) в конце; hold — длина плато."""
    e = np.ones(n, np.float32)
    na = max(1, int(a * SR))
    nr = max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na) ** 1.5
    if nr < n:
        e[-nr:] *= np.linspace(1, 0, nr) ** curve
    return e


def exp_decay(n, tau):
    return np.exp(-np.arange(n) / (tau * SR)).astype(np.float32)


def lp(x, fc, order=2):
    sos = signal.butter(order, min(fc, SR * 0.45), "low", fs=SR, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def hp(x, fc, order=2):
    sos = signal.butter(order, max(fc, 10), "high", fs=SR, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def bp(x, f0, f1, order=2):
    sos = signal.butter(order, [max(10, f0), min(f1, SR * 0.45)], "band", fs=SR, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def noise(dur):
    return RNG.standard_normal(int(dur * SR)).astype(np.float32)


def pink(dur):
    n = int(dur * SR)
    w = np.fft.rfft(RNG.standard_normal(n))
    f = np.arange(len(w))
    w[1:] /= np.sqrt(f[1:])
    x = np.fft.irfft(w, n).astype(np.float32)
    return x / (np.std(x) + 1e-9)


def osc(freq, dur, kind="sine", detune=0.0, phase=0.0, vib=0.0, vib_rate=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + detune) * (1 + vib * np.sin(2 * np.pi * vib_rate * t))
    ph = 2 * np.pi * np.cumsum(f) / SR + phase
    if kind == "sine":
        return np.sin(ph).astype(np.float32)
    if kind == "saw":
        return (2 * ((ph / (2 * np.pi)) % 1.0) - 1).astype(np.float32)
    if kind == "tri":
        return (2 * np.abs(2 * ((ph / (2 * np.pi)) % 1.0) - 1) - 1).astype(np.float32)
    if kind == "square":
        return np.sign(np.sin(ph)).astype(np.float32)
    raise ValueError(kind)


def sweep(f0, f1, dur, kind="sine", curve="exp"):
    n = int(dur * SR)
    if curve == "exp":
        f = f0 * (f1 / f0) ** np.linspace(0, 1, n)
    else:
        f = np.linspace(f0, f1, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) if kind == "sine" else 2 * ((ph / (2 * np.pi)) % 1.0) - 1).astype(np.float32)


# --------------------------------------------------------------------------- #
# Инструменты
# --------------------------------------------------------------------------- #
def pad(freqs, dur, bright=900, amp=0.12, a=1.5, r=2.0):
    x = np.zeros(int(dur * SR), np.float32)
    for f in freqs:
        for d in (-0.006, 0.0, 0.0065):
            x += osc(f, dur, "saw", detune=d, phase=RNG.uniform(0, 6.28), vib=0.002, vib_rate=0.3 + RNG.uniform(0, 0.4))
    x = lp(x, bright, 2) / (len(freqs) * 3) * 3.0
    return x * env(len(x), a, r) * amp


def strings_pulse(freqs, dur, rate, amp=0.12, bright=1600):
    """Остинато: ноты по кругу с частотой rate (нот в секунду)."""
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    step = int(SR / rate)
    k = 0
    for i0 in range(0, n, step):
        f = freqs[k % len(freqs)]
        seg = min(step, n - i0)
        tone = osc(f, seg / SR, "saw", detune=0.003) + 0.6 * osc(f * 2, seg / SR, "saw", detune=-0.004)
        e = np.exp(-np.arange(seg) / (0.18 * SR)).astype(np.float32)
        e[: min(80, seg)] *= np.linspace(0, 1, min(80, seg))
        x[i0:i0 + seg] += tone * e
        k += 1
    return lp(x, bright, 2) * amp


def bell(freq, dur=2.5, amp=0.2, bright=1.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for mult, a, tau in ((1.0, 1.0, 1.2), (2.76, 0.5 * bright, 0.5), (5.40, 0.25 * bright, 0.25), (8.93, 0.12 * bright, 0.12)):
        x += a * osc(freq * mult, dur) * exp_decay(n, tau)
    x[: 60] *= np.linspace(0, 1, 60)
    return x * amp


def music_box(freq, amp=0.18):
    x = bell(freq, 2.2, amp, bright=1.3)
    y = bell(freq * 2, 1.2, amp * 0.5)
    x[: len(y)] += 0.3 * y
    return x


def boom(dur=3.0, f0=110, f1=30, amp=0.9, noise_amt=0.35):
    n = int(dur * SR)
    x = sweep(f0, f1, dur) * exp_decay(n, dur * 0.28)
    nz = lp(noise(dur), 1800) * exp_decay(n, 0.12) * noise_amt
    return (x + nz) * amp


def hit(amp=0.6, f=70):
    """Короткий барабанный удар (тайко/литавра)."""
    dur = 0.9
    n = int(dur * SR)
    x = sweep(f * 2.2, f, 0.9) * exp_decay(n, 0.22)
    x += lp(noise(dur), 900) * exp_decay(n, 0.05) * 0.6
    return x * amp


def tick(amp=0.2):
    dur = 0.05
    return bp(noise(dur), 2500, 7000) * exp_decay(int(dur * SR), 0.008) * amp


def step_tile(amp=0.35):
    dur = 0.22
    n = int(dur * SR)
    x = bp(noise(dur), 900, 4500) * exp_decay(n, 0.02) * 0.8
    x += lp(noise(dur), 300) * exp_decay(n, 0.04) * 0.9
    # дребезг черепицы
    x += bp(noise(dur), 2500, 6000) * exp_decay(n, 0.06) * 0.25 * (np.arange(n) > 0.03 * SR)
    return x * amp


def whoosh(dur=0.8, f0=300, f1=2500, amp=0.4):
    n = int(dur * SR)
    nz = noise(dur)
    # нарастающий полосовой шум с «качанием» частоты
    out = np.zeros(n, np.float32)
    chunks = 16
    for k in range(chunks):
        a, b = k * n // chunks, (k + 1) * n // chunks
        fc = f0 * (f1 / f0) ** (k / (chunks - 1))
        out[a:b] = bp(nz[max(0, a - 2000):b], fc * 0.6, fc * 1.6)[-(b - a):]
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return out * e * amp


def riser(dur=2.0, amp=0.35):
    n = int(dur * SR)
    x = whoosh(dur, 200, 6000, 1.0) * 0.6 + sweep(110, 880, dur, "saw") * 0.12
    e = (np.linspace(0, 1, n) ** 2.5).astype(np.float32)
    return lp(x, 7000) * e * amp


def heartbeat(amp=0.6):
    dur = 0.7
    n = int(dur * SR)
    one = sweep(70, 40, 0.18) * exp_decay(int(0.18 * SR), 0.05)
    x = np.zeros(n, np.float32)
    x[: len(one)] += one
    i2 = int(0.22 * SR)
    x[i2:i2 + len(one)] += one * 0.7
    return lp(x, 200) * amp


def crackle(dur, density=18, amp=0.12):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    k = int(dur * density)
    for _ in range(k):
        i = RNG.integers(0, max(1, n - 400))
        ln = RNG.integers(40, 300)
        x[i:i + ln] += RNG.standard_normal(ln).astype(np.float32) * np.exp(-np.arange(ln) / (ln / 4)) * RNG.uniform(0.3, 1)
    return hp(x, 1200) * amp


def wind(dur, amp=0.2, gust_rate=0.15, bright=700):
    n = int(dur * SR)
    x = lp(pink(dur), bright, 2)
    t = np.arange(n) / SR
    g = 0.6 + 0.4 * np.sin(2 * np.pi * gust_rate * t + 1.3) * np.sin(2 * np.pi * gust_rate * 0.37 * t)
    whistle = bp(noise(dur), 900, 1300) * 0.25 * np.clip(np.sin(2 * np.pi * 0.07 * t), 0, 1) ** 3
    return (x * g + whistle) * amp


def drone(freqs, dur, amp=0.15, bright=400):
    x = np.zeros(int(dur * SR), np.float32)
    for f in freqs:
        x += osc(f, dur, "saw", detune=RNG.uniform(-0.003, 0.003), vib=0.003, vib_rate=0.2)
        x += 0.5 * osc(f * 1.002, dur, "sine")
    return lp(x, bright, 2) / len(freqs) * env(len(x), 2.0, 2.0) * amp


def choir(freqs, dur, amp=0.12):
    """Хоровая «а-а»: пилы через две форманты."""
    x = np.zeros(int(dur * SR), np.float32)
    for f in freqs:
        for d in (-0.004, 0.004):
            x += osc(f, dur, "saw", detune=d, vib=0.004, vib_rate=5.2)
    y = bp(x, 600, 900) * 1.0 + bp(x, 1050, 1350) * 0.6 + bp(x, 2400, 2800) * 0.2
    return y / len(freqs) * env(len(y), 1.0, 2.5) * amp * 4


def drip(amp=0.15):
    f = RNG.uniform(1400, 2200)
    dur = 0.35
    x = sweep(f * 0.7, f * 1.3, dur) * exp_decay(int(dur * SR), 0.03)
    return x * amp


def metal_squeak(dur=0.4, amp=0.15):
    f = RNG.uniform(1800, 3000)
    x = osc(f, dur, "saw", vib=0.04, vib_rate=23) * env(int(dur * SR), 0.02, 0.15)
    return bp(x, f * 0.8, f * 2.5) * amp


def scream_burst(dur=1.0, amp=0.5):
    """Резкий «крик тени»: шум через гуляющую форманту + низ."""
    n = int(dur * SR)
    x = whoosh(dur, 3000, 400, 1.0)
    x += sweep(300, 90, dur, "saw") * 0.3 * exp_decay(n, 0.3)
    return lp(x, 5000) * env(n, 0.01, 0.6) * amp


def growl(dur=1.5, amp=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    base = osc(55, dur, "saw") * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * t))
    return lp(base + 0.3 * noise(dur), 300) * env(n, 0.3, 0.5) * amp


def shimmer(dur=3.0, amp=0.15, base=1760):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for k in range(24):
        i = int(RNG.uniform(0, dur * 0.8) * SR)
        b = bell(base * RNG.choice([1, 1.25, 1.5, 2, 2.5, 3]), 1.2, amp * RNG.uniform(0.3, 1))
        e = min(n, i + len(b))
        x[i:e] += b[: e - i]
    return x


# --------------------------------------------------------------------------- #
# Микшер
# --------------------------------------------------------------------------- #
class Mix:
    def __init__(self, total):
        self.n = int((total + 1.0) * SR)
        self.bus = {k: np.zeros((self.n, 2), np.float32) for k in ("music", "amb", "fx", "voice", "verb")}
        self.total = total

    def add(self, bus, t, x, gain=1.0, pan=0.0, verb=0.0):
        if x is None or len(x) == 0:
            return
        i = int(max(0.0, t) * SR)
        if i >= self.n:
            return
        x = x[: self.n - i] * gain
        lg = math.cos((pan + 1) * math.pi / 4) * 1.414
        rg = math.sin((pan + 1) * math.pi / 4) * 1.414
        self.bus[bus][i:i + len(x), 0] += x * lg
        self.bus[bus][i:i + len(x), 1] += x * rg
        if verb > 0:
            self.bus["verb"][i:i + len(x), 0] += x * lg * verb
            self.bus["verb"][i:i + len(x), 1] += x * rg * verb

    def span(self, bus, t0, t1, fn, gain=1.0, pan=0.0, verb=0.0, fade=0.4):
        dur = max(0.05, t1 - t0)
        x = fn(dur)
        n = len(x)
        f = min(int(fade * SR), n // 2)
        if f > 0:
            x = x.copy()
            x[:f] *= np.linspace(0, 1, f)
            x[-f:] *= np.linspace(1, 0, f)
        self.add(bus, t0, x, gain, pan, verb)


def reverb_ir(dur=2.8, seed=0, damp=3000):
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    x = r.standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / (dur * 0.22 * SR))
    x = lp(x, damp)
    x[: int(0.012 * SR)] = 0
    return x / np.sqrt(np.sum(x ** 2) + 1e-9)


def finish(mx: Mix, duck_env: np.ndarray | None = None, rate=100) -> np.ndarray:
    """Сведение: приглушение музыки под голос, реверберация, мягкий лимитер."""
    n = mx.n
    if duck_env is not None:
        d = np.interp(np.arange(n) / SR * rate, np.arange(len(duck_env)), duck_env).astype(np.float32)
        d = np.clip(d, 0, 1)
        # сглаживание
        k = int(0.08 * SR)
        d = np.convolve(d, np.ones(k, np.float32) / k, mode="same")
        g = 1 - 0.55 * d
        mx.bus["music"] *= g[:, None]
        mx.bus["amb"] *= (1 - 0.35 * d)[:, None]
    mx.bus["music"] *= 0.5
    dry = mx.bus["music"] + mx.bus["amb"] + mx.bus["fx"] + mx.bus["voice"]
    send = mx.bus["verb"] + mx.bus["music"] * 0.35 + mx.bus["fx"] * 0.12
    wet = np.zeros_like(dry)
    for ch in range(2):
        ir = reverb_ir(2.6, seed=ch + 1)
        wet[:, ch] = signal.fftconvolve(send[:, ch], ir, mode="full")[:n] * 0.55
    out = dry + wet
    peak = np.percentile(np.abs(out), 99.95) + 1e-6
    out = out * (0.7 / peak)
    out = np.tanh(out * 1.2) / np.tanh(1.2)
    return out.astype(np.float32)


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def report(mx: Mix, tl):
    """Уровни шин по планам (дБ RMS) — в лог, чтобы сводить на слух «по цифрам»."""
    def db(x):
        return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    print("[mix] план            music    amb     fx   voice", flush=True)
    for sh in tl.shots:
        a, b = int(sh.start * SR), int(sh.end * SR)
        row = [db(mx.bus[k][a:b]) for k in ("music", "amb", "fx", "voice")]
        print(f"[mix] {sh.name:12s} " + " ".join(f"{v:7.1f}" for v in row), flush=True)


def score(ep, tl, verbose=False) -> np.ndarray:
    mx = Mix(tl.total)
    ep.sound(mx, tl)
    # голоса: обработка по ролям
    for ln in tl.lines.values():
        if ln.audio is None:
            continue
        v = ln.audio
        fx = getattr(ep, "VOICE_FX", {}).get(ln.role, {})
        if fx.get("double"):
            d = int(0.021 * SR)
            v2 = np.zeros_like(v)
            v2[d:] = lp(v[:-d], 1800) * 0.55
            v = v + v2
        if fx.get("lowpass"):
            v = lp(v, fx["lowpass"])
        mx.add("voice", ln.start, v, gain=fx.get("gain", 1.0), pan=fx.get("pan", 0.0), verb=fx.get("verb", 0.12))
    if verbose:
        report(mx, tl)
    # огибающая голоса для приглушения
    n = int(tl.total * tl.env_rate) + 2
    duck = np.zeros(n, np.float32)
    for e in tl.env.values():
        duck = np.maximum(duck, np.clip(e[:n] * 1.5, 0, 1))
    return finish(mx, duck, tl.env_rate)
