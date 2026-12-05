"""
Звуки синтезируются здесь (numpy/scipy): чавканье, хлюп, укус, глоток, рвотный позыв,
шмыганье носом, топот погони, «дун-дун», сверчки, тиканье и музыка (крадущееся пиццикато,
в погоне — быстрый ритм).
"""
from __future__ import annotations

import math

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _n(d: float) -> int:
    return max(1, int(round(d * SR)))


def _t(d: float) -> np.ndarray:
    return np.arange(_n(d)) / SR


def _filt(x, kind, f, order=2):
    nyq = SR / 2
    if isinstance(f, (tuple, list)):
        wn = [max(10, f[0]) / nyq, min(nyq - 100, f[1]) / nyq]
    else:
        wn = min(nyq - 100, max(10, f)) / nyq
    return sosfilt(butter(order, wn, kind, output="sos"), x)


def lowpass(x, f, order=2):
    return _filt(x, "lowpass", f, order)


def highpass(x, f, order=2):
    return _filt(x, "highpass", f, order)


def bandpass(x, lo, hi, order=2):
    return _filt(x, "bandpass", (lo, hi), order)


def _norm(x, peak):
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * (peak / m) if m > 1e-9 else x


def _fade(x, a=0.005, r=0.02):
    x = x.copy()
    na, nr = min(len(x), _n(a)), min(len(x), _n(r))
    x[:na] *= np.linspace(0, 1, na)
    x[len(x) - nr:] *= np.linspace(1, 0, nr)
    return x


def _smooth_noise(rng, n, rate):
    k = max(2, int(n / SR * rate) + 2)
    pts = rng.standard_normal(k)
    return np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)


def midi(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def add(out, x, t, gain=1.0):
    s = _n(t)
    if s >= len(out):
        return
    m = min(len(x), len(out) - s)
    out[s:s + m] += x[:m] * gain


# --------------------------------------------------------------------------- #
# Мокрые звуки
# --------------------------------------------------------------------------- #
def squelch(seed=1, d=0.45):
    """Хлюп: влажный низкий «чвяк» с пузырьками."""
    rng = np.random.default_rng(seed)
    t = _t(d)
    f = 180 * np.exp(-t * 6) + 70
    body = np.sin(np.cumsum(2 * math.pi * f / SR)) * np.exp(-t * 7)
    noise = bandpass(rng.standard_normal(len(t)), 300, 2200) * np.exp(-t * 9) * 0.8
    bub = np.zeros(len(t))
    for i in range(5):
        st = 0.04 + 0.07 * i + 0.02 * rng.random()
        bt = _t(0.05)
        fb = 600 + 900 * rng.random()
        b = np.sin(2 * math.pi * fb * bt * (1 + 3 * bt)) * np.exp(-bt * 70)
        add(bub, b, st, 0.4)
    return _norm(_fade(lowpass(body + noise, 2500) + bub, 0.003, 0.05), 0.85)


def chomp(seed=2):
    """Укус: хруст + хлюп."""
    rng = np.random.default_rng(seed)
    t = _t(0.25)
    crunch = bandpass(rng.standard_normal(len(t)), 1500, 7000) * np.exp(-t * 30)
    out = np.zeros(_n(0.6))
    add(out, crunch, 0.0, 0.8)
    add(out, squelch(seed + 1, 0.4), 0.05, 0.9)
    return _norm(out, 0.85)


def chew(d=2.0, rate=3.2, seed=3):
    """Чавканье: влажные «чвяк» в такт челюсти."""
    rng = np.random.default_rng(seed)
    out = np.zeros(_n(d))
    k = 0.0
    while k < d - 0.15:
        t = _t(0.16)
        x = bandpass(rng.standard_normal(len(t)), 600, 3600) * np.exp(-t * 28)
        x += 0.6 * np.sin(2 * math.pi * (240 + 160 * rng.random()) * t) * np.exp(-t * 40)
        add(out, x, k, 0.6 + 0.4 * rng.random())
        k += 1 / rate + 0.03 * rng.standard_normal()
    return _norm(_fade(out, 0.01, 0.05), 0.6)


def nom(d=2.5, seed=4):
    """Жадное поедание: быстрое чавканье + причмокивания."""
    out = chew(d, 6.0, seed)
    rng = np.random.default_rng(seed)
    for i in range(int(d * 2)):
        add(out, slurp(seed + i) * 0.6, 0.1 + i * 0.5 + 0.1 * rng.random(), 0.6)
    return _norm(out, 0.7)


def slurp(seed=5):
    rng = np.random.default_rng(seed)
    d = 0.5
    t = _t(d)
    x = rng.standard_normal(len(t))
    lo, hi = bandpass(x, 600, 1500), bandpass(x, 1500, 4200)
    k = t / d
    y = (lo * (1 - k) + hi * k) * np.sin(np.pi * k) ** 1.5 * (0.6 + 0.4 * np.sin(2 * math.pi * 28 * t))
    return _norm(y, 0.35)


def gulp():
    t = _t(0.32)
    f = 320 - 220 * t / 0.32
    x = np.sin(np.cumsum(2 * math.pi * f / SR)) * np.sin(np.pi * t / 0.32)
    return _norm(lowpass(x, 1200), 0.6)


def gag(seed=6, d=1.1):
    """Рвотный позыв без голоса: два спазма, хрип и «бульк»."""
    rng = np.random.default_rng(seed)
    out = np.zeros(_n(d))
    for i, st in enumerate((0.0, 0.45)):
        dd = 0.38
        t = _t(dd)
        f0 = 95 + 25 * np.sin(np.pi * t / dd)
        buzz = np.maximum(0, np.sin(np.cumsum(2 * math.pi * f0 / SR))) ** 3
        rasp = bandpass(rng.standard_normal(len(t)), 400, 2600)
        x = lowpass(buzz * 0.8 + rasp * 0.7, 2400) * np.sin(np.pi * t / dd) ** 0.7
        add(out, x, st, 1.0 - 0.2 * i)
    add(out, squelch(seed + 2, 0.3), 0.85, 0.35)
    return _norm(out, 0.6)


def sniff(seed=7):
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(3):
        d = 0.15
        t = _t(d)
        x = bandpass(rng.standard_normal(len(t)), 1200, 6000) * np.sin(np.pi * t / d) ** 2
        parts += [x, np.zeros(_n(0.06))]
    return _norm(np.concatenate(parts), 0.45)


def inhale(seed=8):
    rng = np.random.default_rng(seed)
    d = 1.3
    t = _t(d)
    x = bandpass(rng.standard_normal(len(t)), 700, 4500)
    env = np.sin(np.pi * np.minimum(1, t / d)) ** 0.7 * (0.5 + 0.5 * t / d)
    return _norm(_fade(x * env, 0.05, 0.2), 0.4)


# --------------------------------------------------------------------------- #
# Прочее
# --------------------------------------------------------------------------- #
def whoosh(seed=9, d=0.5):
    rng = np.random.default_rng(seed)
    t = _t(d)
    x = rng.standard_normal(len(t))
    k = t / d
    y = (bandpass(x, 200, 900) * (1 - k) + bandpass(x, 900, 3500) * k) * np.sin(np.pi * k) ** 2
    return _norm(y, 0.5)


def pop():
    t = _t(0.09)
    f = 500 + 1400 * t / 0.09
    return _norm(_fade(np.sin(np.cumsum(2 * math.pi * f / SR)) * np.exp(-t * 30), 0.001, 0.01), 0.6)


def bell(freq, d=1.2, decay=3.0):
    t = _t(d)
    x = (np.sin(2 * math.pi * freq * t) + 0.35 * np.sin(2 * math.pi * freq * 2.0 * t) * np.exp(-t * 3)
         + 0.12 * np.sin(2 * math.pi * freq * 3.01 * t) * np.exp(-t * 6))
    return _fade(x * np.exp(-t * decay), 0.002, 0.05)


def ding():
    return _norm(bell(midi(88), 1.2, 4) + 0.5 * bell(midi(95), 1.2, 5), 0.45)


def sparkle():
    out = np.zeros(_n(1.6))
    for i, m in enumerate([84, 88, 91, 96, 100]):
        add(out, bell(midi(m), 1.0, 5) * 0.6, 0.07 * i)
    return _norm(out, 0.4)


def sting():
    """«Дун-дун-дуун»."""
    out = np.zeros(_n(2.4))
    for i, (m, d) in enumerate([(52, 0.35), (51, 0.35), (47, 1.5)]):
        t = _t(d + 0.4)
        f = midi(m)
        x = sum((0.6 ** k) * np.sin(2 * math.pi * f * (k + 1) * t) for k in range(5)) * np.exp(-t * 2.2)
        add(out, _fade(x), 0.38 * i)
    return _norm(lowpass(out, 2500), 0.5)


def hit():
    """Резкий оркестровый удар (испуг)."""
    rng = np.random.default_rng(10)
    t = _t(1.2)
    x = sum(np.sin(2 * math.pi * midi(m) * t) for m in (38, 45, 50, 53, 57)) * np.exp(-t * 3)
    x += lowpass(rng.standard_normal(len(t)), 500) * np.exp(-t * 12) * 3
    return _norm(_fade(x, 0.002, 0.2), 0.7)


def tick():
    t = _t(0.04)
    return _norm(np.sin(2 * math.pi * 2200 * t) * np.exp(-t * 180), 0.35)


def thump(seed=11):
    rng = np.random.default_rng(seed)
    t = _t(0.35)
    body = np.sin(2 * math.pi * (70 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14)
    hitn = lowpass(rng.standard_normal(len(t)), 900) * np.exp(-t * 35) * 3
    return _norm(body + hitn, 0.85)


def heartbeat(d, bpm=110):
    out = np.zeros(_n(d))
    beat = 60 / bpm
    k = 0.0
    while k < d:
        add(out, thump(int(k * 10)) * 0.8, k)
        add(out, thump(int(k * 10) + 1) * 0.5, k + 0.18)
        k += beat
    return lowpass(out, 300)


def footsteps(d, rate=7.0, seed=12):
    rng = np.random.default_rng(seed)
    out = np.zeros(_n(d))
    k = 0.0
    i = 0
    while k < d:
        t = _t(0.09)
        x = lowpass(rng.standard_normal(len(t)), 1400) * np.exp(-t * 60)
        x += np.sin(2 * math.pi * (110 + 30 * (i % 2)) * t) * np.exp(-t * 40)
        add(out, x, k, 0.7 + 0.3 * (i % 2))
        k += 1 / rate
        i += 1
    return _norm(out, 0.6)


def snore(d, seed=13):
    """Детское сопение во сне."""
    rng = np.random.default_rng(seed)
    n = _n(d)
    t = np.arange(n) / SR
    cyc = (t % 3.0) / 3.0
    inh = np.clip(np.sin(np.pi * np.clip(cyc / 0.4, 0, 1)), 0, 1)
    exh = np.clip(np.sin(np.pi * np.clip((cyc - 0.5) / 0.4, 0, 1)), 0, 1) * (cyc > 0.5)
    x = bandpass(rng.standard_normal(n), 300, 1600) * inh * 0.8 + bandpass(rng.standard_normal(n), 1500, 5000) * exh * 0.4
    return _norm(x, 0.3)


def crickets(d, seed=14):
    rng = np.random.default_rng(seed)
    out = np.zeros(_n(d))
    tt = 0.3
    while tt < d:
        f = rng.choice([4200, 4600, 3900])
        cd = 0.12
        t = _t(cd)
        x = np.sin(2 * math.pi * f * t) * (0.5 + 0.5 * np.sin(2 * math.pi * 55 * t)) * np.sin(np.pi * t / cd)
        add(out, x, tt, 0.3 + 0.7 * rng.random())
        tt += rng.uniform(0.35, 1.3)
    room = lowpass(rng.standard_normal(len(out)), 200) * 0.6
    return _norm(out * 0.5 + room * 0.2, 0.3)


def clock_ticks(d):
    out = np.zeros(_n(d))
    for i in range(int(d)):
        add(out, tick(), i + 0.0, 1.0 if i % 2 == 0 else 0.7)
    return out


# --------------------------------------------------------------------------- #
# Музыка
# --------------------------------------------------------------------------- #
# Крадущееся пиццикато в ля миноре (нота, доля); 0 = пауза
SNEAK = [(45, 1), (0, 1), (52, 1), (0, 1), (48, 1), (0, 1), (47, 1), (44, 1),
         (45, 1), (0, 1), (52, 1), (0, 1), (53, 1), (52, 1), (50, 1), (47, 1)]


def pluck(freq, d=0.35):
    t = _t(d)
    x = sum((0.55 ** k) * np.sin(2 * math.pi * freq * (k + 1) * t) for k in range(4)) * np.exp(-t * 11)
    return _fade(x, 0.002, 0.03)


def music(total, sections):
    """sections: [(t0, t1, mode)], mode: 'sneak' | 'chase' | 'none'."""
    n = _n(total)
    out = np.zeros(n)
    rng = np.random.default_rng(21)
    for t0, t1, mode in sections:
        if mode == "sneak":
            beat = 60 / 104 / 2
            k, i = t0, 0
            while k < t1:
                m, _ = SNEAK[i % len(SNEAK)]
                if m:
                    add(out, pluck(midi(m)) * 0.8, k)
                    if i % 4 == 0:
                        add(out, pluck(midi(m - 12), 0.5) * 0.6, k)
                k += beat
                i += 1
        elif mode == "chase":
            beat = 60 / 168
            k, i = t0, 0
            bass = [45, 45, 48, 45, 50, 48, 47, 44]
            while k < t1:
                tt = _t(0.12)
                kick = np.sin(2 * math.pi * (55 + 90 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 25)
                add(out, kick, k, 0.9 if i % 2 == 0 else 0.0)
                hat = highpass(rng.standard_normal(_n(0.04)), 6000) * np.exp(-_t(0.04) * 90)
                add(out, hat, k + beat / 2, 0.25)
                if i % 2 == 1:
                    sn = bandpass(rng.standard_normal(_n(0.15)), 900, 5000) * np.exp(-_t(0.15) * 30)
                    add(out, sn, k, 0.4)
                add(out, pluck(midi(bass[i % len(bass)]), 0.25), k, 0.9)
                add(out, pluck(midi(bass[i % len(bass)] + 24), 0.2), k + beat / 2, 0.35)
                k += beat
                i += 1
    return _norm(lowpass(out, 6000), 0.5)


SFX = {
    "squelch": lambda: squelch(1),
    "squelch2": lambda: squelch(31, 0.6),
    "chomp": chomp,
    "chew": lambda: chew(2.0),
    "chew_long": lambda: chew(3.2),
    "nom": lambda: nom(2.6),
    "nom_long": lambda: nom(4.0, 9),
    "slurp": slurp,
    "gulp": gulp,
    "gag": gag,
    "sniff": sniff,
    "inhale": inhale,
    "whoosh": whoosh,
    "pop": pop,
    "ding": ding,
    "sparkle": sparkle,
    "sting": sting,
    "hit": hit,
    "tick": tick,
    "thump": thump,
}
