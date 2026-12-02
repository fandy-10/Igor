"""Звуки и фоновая музыка, синтезированные в numpy (без внешних файлов)."""
from __future__ import annotations

import numpy as np

SR = 48000
RNG = np.random.default_rng(21)


def _t(d):
    return np.arange(int(d * SR)) / SR


def lowpass(x, cutoff):
    from scipy.signal import lfilter
    a = np.exp(-2 * np.pi * cutoff / SR)
    return lfilter([1 - a], [1, -a], x).astype(np.float32)


def highpass(x, cutoff):
    return (x - lowpass(x, cutoff)).astype(np.float32)


def env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def noise(d):
    return RNG.normal(0, 1, int(d * SR)).astype(np.float32)


def siren(d=3.0):
    t = _t(d)
    f = 700 + 380 * np.sin(2 * np.pi * 0.55 * t - np.pi / 2)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    e = np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.6)
    return (s * e * 0.28).astype(np.float32)


def boom(d=2.6):
    n = int(d * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (55 * np.exp(-t / 0.7) + 28) * t) * np.exp(-t / 0.8)
    r = lowpass(noise(d) * np.exp(-t / 0.5), 260) * 2.2
    c = highpass(noise(d) * np.exp(-t / 0.06), 1500) * 0.5
    return (s * 0.9 + r + c).astype(np.float32)


def whoosh(d=0.6, up=False):
    n = int(d * SR)
    k = np.linspace(0, 1, n)
    e = np.sin(np.pi * k) ** 2
    w = noise(d)
    lo = lowpass(w, 900) * (k if up else 1 - k)
    hi = lowpass(highpass(w, 900), 3500) * (1 - k if up else k)
    return ((lo + hi * 0.6) * e * 0.9).astype(np.float32)


def thud():
    t = _t(0.5)
    return (np.sin(2 * np.pi * (90 * np.exp(-t / 0.12) + 40) * t) * np.exp(-t / 0.14) * 1.1
            + lowpass(noise(0.5) * np.exp(-t / 0.05), 600) * 0.6).astype(np.float32)


def rumble(d=2.0):
    t = _t(d)
    e = np.minimum(1, t / 0.08) * np.exp(-t / (d * 0.45))
    return (lowpass(noise(d), 180) * 2.6 * e + highpass(lowpass(noise(d), 2500), 400) * 0.25 * e).astype(np.float32)


def pop():
    t = _t(0.12)
    f = 900 * np.exp(-t / 0.03) + 500
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03) * 0.5).astype(np.float32)


def party():
    """Хлопушка + свисток-«ура»."""
    d = 1.3
    t = _t(d)
    bang = highpass(noise(d) * np.exp(-t / 0.04), 800) * 0.9
    f = 900 + 900 * np.minimum(t / 0.5, 1)
    whistle = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.6) * 0.22 * (t > 0.05)
    out = bang + whistle
    # «бубенчики» конфетти
    for i in range(14):
        p = int(RNG.uniform(0.05, 1.0) * SR)
        tt = _t(0.15)
        out[p:p + len(tt)] += (np.sin(2 * np.pi * RNG.uniform(2500, 4200) * tt) * np.exp(-tt / 0.03) * 0.08)[:len(out) - p]
    return out.astype(np.float32)


def dig():
    d = 0.35
    t = _t(d)
    return (lowpass(highpass(noise(d), 300), 2500) * np.sin(np.pi * t / d) ** 2 * 0.7
            + lowpass(noise(d) * np.exp(-t / 0.05), 300) * 0.6).astype(np.float32)


def clank():
    d = 0.9
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / dd) * g for f, dd, g in
            ((420, 0.35, 0.4), (1130, 0.2, 0.25), (2270, 0.12, 0.18), (3150, 0.08, 0.1)))
    return (s + highpass(noise(d) * np.exp(-t / 0.01), 2000) * 0.6).astype(np.float32)


def click():
    t = _t(0.03)
    return (highpass(noise(0.03), 2500) * np.exp(-t / 0.003) * 0.9).astype(np.float32)


def crackle(d=2.2, rate=40):
    n = int(d * SR)
    out = np.zeros(n, np.float32)
    c = click()
    for p in np.sort(RNG.integers(0, n - len(c), int(d * rate))):
        out[p:p + len(c)] += c * RNG.uniform(0.5, 1.0)
    return out


def cluck():
    out = np.zeros(int(1.6 * SR), np.float32)
    for i, (st, f) in enumerate(((0.0, 520), (0.18, 610), (0.32, 560), (0.55, 900), (0.9, 640), (1.1, 980))):
        d = 0.09 if f < 800 else 0.22
        t = _t(d)
        ff = f * (1 + 0.25 * np.sin(np.pi * t / d))
        s = np.sign(np.sin(2 * np.pi * np.cumsum(ff) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(ff) / SR)
        s = lowpass(s.astype(np.float32), 2200) * np.sin(np.pi * t / d) * 0.35
        p = int(st * SR)
        out[p:p + len(s)] += s
    return out


def flutter(d=1.2):
    t = _t(d)
    am = (np.sin(2 * np.pi * 18 * t) > 0).astype(np.float32)
    return (lowpass(highpass(noise(d), 500), 2000) * am * np.sin(np.pi * t / d) * 0.5).astype(np.float32)


def fart():
    d = 1.0
    t = _t(d)
    f = 70 + 25 * np.sin(2 * np.pi * 6 * t) + 30 * (1 - t)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.6
    s = lowpass(s.astype(np.float32) + noise(d) * 0.3, 500) * np.minimum(1, t / 0.03) * np.exp(-t / 0.5)
    return (s * 1.4).astype(np.float32)


def fan_whir(d=1.6):
    t = _t(d)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * 14 * t)
    return (lowpass(noise(d), 700) * am * np.sin(np.pi * t / d) * 0.9).astype(np.float32)


def slide(d=1.4):
    t = _t(d)
    e = np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.2)
    return (lowpass(highpass(noise(d), 200), 1400) * e * 0.8).astype(np.float32)


def can_clink():
    out = np.zeros(int(1.4 * SR), np.float32)
    for i in range(12):
        p = int(RNG.uniform(0, 1.1) * SR)
        t = _t(0.18)
        s = (np.sin(2 * np.pi * RNG.uniform(1800, 3200) * t) + 0.5 * np.sin(2 * np.pi * RNG.uniform(4000, 5200) * t)) \
            * np.exp(-t / 0.04) * 0.25
        out[p:p + len(s)] += s.astype(np.float32)
    return out


def ding():
    t = _t(1.0)
    return ((np.sin(2 * np.pi * 1320 * t) + 0.4 * np.sin(2 * np.pi * 2640 * t)) * np.exp(-t / 0.35) * 0.3).astype(np.float32)


def blip(f=880):
    t = _t(0.12)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.04) * 0.3).astype(np.float32)


def sad_trombone():
    out = np.zeros(int(2.2 * SR), np.float32)
    for i, f in enumerate((392, 370, 349, 330)):
        d = 0.36 if i < 3 else 0.9
        t = _t(d)
        ff = f * (1 + (0.02 * np.sin(2 * np.pi * 6 * t) if i == 3 else 0))
        ph = 2 * np.pi * np.cumsum(ff) / SR
        s = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.08)
        p = int(i * 0.38 * SR)
        out[p:p + len(s)] += (lowpass(s.astype(np.float32), 1800) * 0.22)
    return out


def chew():
    out = np.zeros(int(1.2 * SR), np.float32)
    for i in range(5):
        p = int(i * 0.22 * SR)
        t = _t(0.08)
        out[p:p + len(t)] += (highpass(noise(0.08), 1500) * np.exp(-t / 0.015) * 0.5 + np.sin(2 * np.pi * 2600 * t) * np.exp(-t / 0.02) * 0.2).astype(np.float32)
    return out


LIB = dict(siren=siren, boom=boom, whoosh=whoosh, whoosh_up=lambda: whoosh(0.5, True), thud=thud, rumble=rumble, pop=pop,
           party=party, dig=dig, clank=clank, click=click, crackle=crackle, cluck=cluck, flutter=flutter, fart=fart,
           fan=fan_whir, slide=slide, cans=can_clink, ding=ding, blip=blip, sad=sad_trombone, chew=chew)


# --------------------------------------------------------------------------- #
# Фоновая музыка: лёгкий «мультяшный» луп (бас-пиццикато, маримба, шейкер)
# --------------------------------------------------------------------------- #
def _note(f, d, kind="marimba"):
    t = _t(d)
    if kind == "marimba":
        s = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / 0.05)) * np.exp(-t / 0.22)
    elif kind == "bass":
        s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * np.exp(-t / 0.18) * np.minimum(1, t / 0.005)
    else:
        s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.5)
    return s.astype(np.float32)


def music(total):
    bpm = 112
    beat = 60 / bpm
    n = int(total * SR) + SR
    out = np.zeros(n, np.float32)
    mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [59, 62, 67])]
    mel = [72, 74, 76, 79, 76, 74, 72, 69, 72, 76, 74, 72, 67, 69, 72, 74]
    rnd = np.random.default_rng(4)
    bar = 0
    t = 0.0
    while t < total:
        root, chord = prog[bar % 4]
        for b in range(4):
            tb = t + b * beat
            i = int(tb * SR)
            if i >= n:
                break
            # бас на 1 и 3, «пиццикато» на офбитах
            if b in (0, 2):
                s = _note(mid(root - 12 if b == 0 else root - 5), 0.5, "bass") * 0.5
                out[i:i + len(s)] += s[:n - i]
            # маримба-аккорды на офбит
            j = int((tb + beat / 2) * SR)
            for m in chord:
                s = _note(mid(m), 0.35) * 0.07
                out[j:j + len(s)] += s[:max(0, n - j)]
            # мелодия: восьмые с паузами
            for h in range(2):
                if rnd.random() < 0.55:
                    m = mel[(bar * 8 + b * 2 + h) % len(mel)]
                    if m % 12 not in [x % 12 for x in chord] and rnd.random() < 0.5:
                        continue
                    k = int((tb + h * beat / 2) * SR)
                    s = _note(mid(m), 0.3) * 0.09
                    out[k:k + len(s)] += s[:max(0, n - k)]
            # шейкер
            for h in range(2):
                k = int((tb + h * beat / 2) * SR)
                d = 0.05
                s = highpass(noise(d), 5000) * np.exp(-_t(d) / 0.012) * (0.05 if h else 0.035)
                out[k:k + len(s)] += s[:max(0, n - k)]
        t += 4 * beat
        bar += 1
    return out[: int(total * SR)]
