"""Звуки серии «Ваня строит подводную лодку» и морская фоновая музыка (numpy, без внешних файлов).

Базовые звуки (thud, whoosh, pop, boom, clank, ...) берутся из bunker/audio.py, здесь — новые.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bunker"))
import audio as A  # noqa: E402

SR = A.SR
RNG = np.random.default_rng(7)
_t, lowpass, highpass, noise = A._t, A.lowpass, A.highpass, A.noise


def bandpass(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band")
    return lfilter(b, a, x).astype(np.float32)


def tone(f, d, decay=0.3, attack=0.004):
    """Синус с переменной частотой f (число или массив) и экспоненциальным затуханием."""
    t = _t(d)
    f = np.broadcast_to(np.asarray(f, np.float64), t.shape)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / attack) * np.exp(-t / decay)).astype(np.float32)


def saw(f, d):
    t = _t(d)
    f = np.broadcast_to(np.asarray(f, np.float64), t.shape)
    ph = np.cumsum(f) / SR
    return (2 * (ph % 1) - 1).astype(np.float32)


def place(out, s, at):
    i = int(at * SR)
    if i >= len(out):
        return out
    s = s[: len(out) - i]
    out[i:i + len(s)] += s
    return out


def fade(s, a=0.01, r=0.05):
    n = len(s)
    e = np.ones(n, np.float32)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return s * e


# --------------------------------------------------------------------------- #
# вода
# --------------------------------------------------------------------------- #
def bubble(f0=500, d=0.06):
    t = _t(d)
    return tone(f0 * (1 + 2.2 * t / d), d, decay=d * 0.5, attack=0.002)


def bubbles(d=1.2, rate=28, lo=350, hi=1100):
    out = np.zeros(int(d * SR) + SR // 4, np.float32)
    for _ in range(int(d * rate)):
        place(out, bubble(RNG.uniform(lo, hi), RNG.uniform(0.03, 0.08)) * RNG.uniform(0.3, 1), RNG.uniform(0, d))
    return out


def splash():
    d = 1.4
    t = _t(d)
    s = lowpass(noise(d), 2600) * np.exp(-t / 0.22) * 1.2
    s += highpass(noise(d), 3000) * np.exp(-t / 0.08) * 0.5
    s += np.sin(2 * np.pi * (90 * np.exp(-t / 0.15) + 45) * t) * np.exp(-t / 0.12) * 0.8
    out = s.astype(np.float32)
    for _ in range(14):
        place(out, bubble(RNG.uniform(900, 2400), 0.04) * 0.25, RNG.uniform(0.15, 0.9))
    return out


def gurgle():
    return bubbles(1.0, 34, 250, 700)


def dive():
    d = 1.8
    t = _t(d)
    w = noise(d)
    k = t / d
    lo = lowpass(w, 500) * (1 - k) * np.sin(np.pi * np.minimum(1, k * 1.5)) ** 2
    return (lo * 1.4 + bubbles(1.8, 22, 200, 600)[: len(t)] * 0.7).astype(np.float32)


def waves():
    d = 2.6
    t = _t(d)
    sw = 0.55 - 0.45 * np.cos(2 * np.pi * t / 2.6)
    return (lowpass(noise(d), 900) * sw * 0.9 + highpass(noise(d), 4000) * sw * 0.12).astype(np.float32)


def flush():
    d = 2.2
    t = _t(d)
    e = np.minimum(1, t / 0.15) * np.exp(-t / 1.0)
    s = lowpass(noise(d), 1500) * e * 1.2 + bandpass(noise(d), 300, 900) * e * 0.6
    return (s + bubbles(2.0, 30, 200, 500)[: len(t)] * 0.6).astype(np.float32)


# --------------------------------------------------------------------------- #
# мультяшное
# --------------------------------------------------------------------------- #
def steps():
    out = np.zeros(int(1.0 * SR), np.float32)
    for i in range(8):
        t = _t(0.08)
        s = (lowpass(noise(0.08), 700) * np.exp(-t / 0.02) + np.sin(2 * np.pi * 160 * t) * np.exp(-t / 0.03) * 0.6)
        place(out, s.astype(np.float32) * (0.7 + 0.3 * (i % 2)), i * 0.11)
    return out


def boing():
    d = 0.7
    t = _t(d)
    f = 230 + 150 * np.sin(2 * np.pi * 10 * t) * np.exp(-t / 0.25)
    return tone(f, d, decay=0.3) * 0.8


def quack():
    out = np.zeros(int(0.9 * SR), np.float32)
    for st, f in ((0.0, 420), (0.32, 380)):
        d = 0.2
        t = _t(d)
        s = saw(f * (1.1 - 0.35 * t / d), d) * np.minimum(1, t / 0.01) * np.exp(-t / 0.12)
        s = bandpass(s, 700, 1900) * 1.6 + bandpass(s, 2200, 3400) * 0.5
        place(out, s, st)
    return out


def peck():
    out = np.zeros(int(0.5 * SR), np.float32)
    for i in range(3):
        t = _t(0.05)
        s = tone(1700 + 200 * i, 0.05, decay=0.012) + highpass(noise(0.05), 2000) * np.exp(-t / 0.004) * 0.5
        place(out, s, i * 0.1)
    return out


def hiss():
    d = 1.1
    t = _t(d)
    e = np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.4)
    return (bandpass(noise(d), 2500, 9000) * e * 0.8).astype(np.float32)


def pump():
    out = np.zeros(int(2.0 * SR), np.float32)
    for i in range(4):
        d = 0.32
        t = _t(d)
        e = np.sin(np.pi * t / d) ** 2
        s = bandpass(noise(d), 500, 2500) * e * 1.2 + tone(1200 + 300 * np.sin(np.pi * t / d), d, decay=0.15) * 0.08
        place(out, s, i * 0.42)
    return out


def squeak():
    out = np.zeros(int(0.7 * SR), np.float32)
    for st in (0.0, 0.25):
        d = 0.2
        t = _t(d)
        f = 1500 + 500 * t / d + 60 * np.sin(2 * np.pi * 30 * t)
        place(out, fade(tone(f, d, decay=1.0), 0.02, 0.05) * 0.5, st)
    return out


def switch():
    t = _t(0.25)
    out = (np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.04) * 0.6).astype(np.float32)
    return place(out, A.click() * 1.2, 0)


def shutter():
    out = np.zeros(int(0.3 * SR), np.float32)
    place(out, A.click() * 1.2, 0)
    t = _t(0.06)
    place(out, (bandpass(noise(0.06), 1500, 6000) * np.exp(-t / 0.02)).astype(np.float32), 0.02)
    place(out, A.click() * 0.9, 0.09)
    return out


def sparkle():
    out = np.zeros(int(1.2 * SR), np.float32)
    for i, m in enumerate((84, 88, 91, 96, 100)):
        place(out, tone(440 * 2 ** ((m - 69) / 12), 0.5, decay=0.18) * 0.3, i * 0.07)
    return out


def stamp():
    t = _t(0.5)
    out = (bandpass(noise(0.5), 800, 4000) * np.exp(-t / 0.03) * 0.6).astype(np.float32)
    return place(out, A.thud(), 0)


def tick():
    out = np.zeros(int(1.1 * SR), np.float32)
    for i in range(4):
        place(out, tone(2400 if i % 2 else 1900, 0.04, decay=0.008) * 0.6, i * 0.25)
    return out


def cricket():
    out = np.zeros(int(1.4 * SR), np.float32)
    for c in range(2):
        for p in range(3):
            d = 0.035
            place(out, fade(tone(4600, d, decay=1.0), 0.005, 0.01) * 0.35, 0.1 + c * 0.6 + p * 0.06)
    return out


def projector():
    d = 2.2
    out = np.zeros(int(d * SR), np.float32)
    for i in range(int(d * 18)):
        place(out, A.click() * 0.35 * RNG.uniform(0.6, 1), i / 18)
    t = _t(d)
    out += lowpass(noise(d), 300) * 0.15
    return fade(out, 0.2, 0.5)


def crank(rate=5.5, d=2.0):
    out = np.zeros(int(d * SR), np.float32)
    for i in range(int(d * rate)):
        t = _t(0.05)
        s = tone(900 + 80 * (i % 3), 0.05, decay=0.01) * 0.5 + highpass(noise(0.05), 1500) * np.exp(-t / 0.006) * 0.5
        place(out, s.astype(np.float32), i / rate)
    t = _t(d)
    out += (bandpass(saw(95 + 15 * np.sin(2 * np.pi * rate * t), d), 300, 1400) * 0.08).astype(np.float32)
    return fade(out, 0.05, 0.2)


def hammer():
    t = _t(0.3)
    return (np.sin(2 * np.pi * 240 * t) * np.exp(-t / 0.05) * 0.7 + tone(2100, 0.3, decay=0.06) * 0.4
            + highpass(noise(0.3), 1500) * np.exp(-t / 0.008) * 0.6).astype(np.float32)


# --------------------------------------------------------------------------- #
# металл, давление
# --------------------------------------------------------------------------- #
def creak():
    d = 1.2
    t = _t(d)
    f = 85 + 25 * np.sin(2 * np.pi * 1.3 * t) + RNG.normal(0, 4, len(t)).cumsum() / 200
    s = bandpass(saw(f, d), 200, 1600) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t) ** 2)
    return fade(s * 0.8, 0.1, 0.3)


def crunch(d=0.8, hi=False):
    n = int(d * SR)
    out = np.zeros(n, np.float32)
    for _ in range(int(d * (220 if hi else 140))):
        dd = RNG.uniform(0.005, 0.02)
        t = _t(dd)
        s = bandpass(noise(dd), 1500 if hi else 400, 7000 if hi else 3500) * np.exp(-t / (dd / 3))
        place(out, s * RNG.uniform(0.3, 1.0), (RNG.random() ** 1.6) * d * 0.9)
    t = _t(d)
    if not hi:
        out += (np.sin(2 * np.pi * (70 * np.exp(-t / 0.2) + 35) * t) * np.exp(-t / 0.25) * 0.8).astype(np.float32)
    return out


def weld():
    d = 1.3
    t = _t(d)
    s = A.crackle(d, 90)[: len(t)] * 0.8 + bandpass(noise(d), 3000, 9000) * 0.35 * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t))
    return fade(s.astype(np.float32), 0.02, 0.2)


def rivets():
    out = np.zeros(int(1.0 * SR), np.float32)
    for i in range(10):
        place(out, hammer() * 0.6, i * 0.07)
    return out


def dong():
    d = 2.2
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / dd) * g for f, dd, g in
            ((196, 1.2, 0.5), (471, 0.8, 0.3), (843, 0.5, 0.2), (1237, 0.35, 0.12)))
    return (s * np.minimum(1, t / 0.002)).astype(np.float32)


def glass():
    d = 1.0
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / dd) * 0.15 for f, dd in ((2550, 0.3), (3810, 0.22), (5230, 0.15), (6900, 0.1)))
    s = s + highpass(noise(d), 3000) * np.exp(-t / 0.05) * 0.6 + np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.05) * 0.6
    return s.astype(np.float32)


def deep():
    d = 3.0
    t = _t(d)
    sw = np.sin(np.pi * t / d) ** 2
    s = (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.5 * t + 1) + 0.3 * np.sin(2 * np.pi * 41 * t)) * 0.35
    return ((s + lowpass(noise(d), 200) * 0.6) * sw).astype(np.float32)


# --------------------------------------------------------------------------- #
# глубина, сонар, киты
# --------------------------------------------------------------------------- #
def _reverb(s, d=1.5, taps=((0.11, 0.45), (0.23, 0.3), (0.37, 0.2), (0.53, 0.12), (0.71, 0.07))):
    out = np.zeros(len(s) + int(d * SR), np.float32)
    out[: len(s)] += s
    for dt, g in taps:
        place(out, lowpass(s, 2500) * g, dt)
    return out


def ping():
    d = 1.0
    t = _t(d)
    s = (np.sin(2 * np.pi * 1480 * t) + 0.25 * np.sin(2 * np.pi * 2960 * t)) * np.minimum(1, t / 0.003) * np.exp(-t / 0.35) * 0.5
    return _reverb(s.astype(np.float32), 1.2)


def ping_echo():
    return lowpass(ping(), 1600) * 0.6


def eerie():
    d = 2.8
    t = _t(d)
    s = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 233 * t)) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * t))
    s += np.sin(2 * np.pi * (1760 + 30 * np.sin(2 * np.pi * 5 * t)) * t) * 0.05
    return fade(s.astype(np.float32), 0.6, 1.0)


def whale(contour=((0, 170), (0.8, 330), (1.8, 260), (2.6, 140))):
    d = contour[-1][0] + 0.2
    t = _t(d)
    ts, fs = zip(*contour)
    f = np.interp(t, ts, fs) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
    s = lowpass(s.astype(np.float32), 1400) * np.sin(np.pi * np.minimum(1, t / d)) ** 0.7
    return _reverb(s * 0.6, 1.8)


def whale2():
    return whale(((0, 260), (0.5, 420), (1.2, 380), (2.0, 200)))


def sonar_hum(d=2.0):
    t = _t(d)
    return (np.sin(2 * np.pi * 60 * t) * 0.2).astype(np.float32)


# --------------------------------------------------------------------------- #
# люди
# --------------------------------------------------------------------------- #
def _voice(f, d, formants=((750, 1300), (1100, 2000)), rasp=0.0):
    t = _t(d)
    s = saw(f * (1 + 0.02 * np.sin(2 * np.pi * 6 * t)), d)
    if rasp:
        s = s + noise(d) * rasp
    out = sum(bandpass(s, lo, hi) for lo, hi in formants)
    return out.astype(np.float32)


def shout():
    d = 1.6
    t = _t(d)
    f = 280 + 40 * np.sin(2 * np.pi * 11 * t)
    s = _voice(f, d, ((650, 1200), (1500, 2600)), rasp=0.4) * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.25)
    return np.tanh(s * 3.0).astype(np.float32) * 0.6


def yawn():
    d = 1.3
    t = _t(d)
    f = np.interp(t, (0, 0.4, 1.3), (240, 300, 150))
    return (_voice(f, d, ((500, 1000),), rasp=0.3) * np.sin(np.pi * t / d) ** 2 * 0.8).astype(np.float32)


def snore():
    out = np.zeros(int(2.6 * SR), np.float32)
    for st in (0.0, 1.3):
        d = 0.9
        t = _t(d)
        s = (lowpass(noise(d), 400) * 1.2 + bandpass(saw(68, d), 120, 600) * 0.6) * (0.5 + 0.5 * np.sin(2 * np.pi * 35 * t) ** 2)
        place(out, (s * np.sin(np.pi * t / d) ** 2).astype(np.float32), st)
    return out


def breath():
    out = np.zeros(int(2.2 * SR), np.float32)
    for st in (0.0, 1.0):
        d = 0.8
        t = _t(d)
        place(out, (bandpass(noise(d), 400, 1800) * np.sin(np.pi * t / d) ** 2 * 0.5).astype(np.float32), st)
    return out


def suck():
    d = 0.9
    t = _t(d)
    k = t / d
    lo = lowpass(noise(d), 600) * k
    hi = lowpass(highpass(noise(d), 600), 4000) * k ** 2
    return ((lo + hi * 0.6) * np.minimum(1, (d - t) / 0.03)).astype(np.float32)


def squawk():
    out = np.zeros(int(1.0 * SR), np.float32)
    for st, f0 in ((0.0, 950), (0.33, 880)):
        d = 0.26
        t = _t(d)
        f = f0 * (1 - 0.25 * t / d)
        s = _voice(f, d, ((1200, 2400), (2800, 4200)), rasp=0.6) * np.minimum(1, t / 0.01) * np.exp(-t / 0.12)
        place(out, np.tanh(s * 2.5).astype(np.float32) * 0.6, st)
    return out


# --------------------------------------------------------------------------- #
# машины
# --------------------------------------------------------------------------- #
def motor():
    d = 2.6
    t = _t(d)
    f = 70 + 170 * (1 - np.exp(-t / 0.5))
    s = bandpass(saw(f, d), 80, 1600) * 0.5 + bandpass(saw(f * 4.02, d), 400, 3000) * 0.12
    return fade(s.astype(np.float32), 0.05, 0.6)


def servo():
    d = 1.1
    t = _t(d)
    f = np.interp(t, (0, 0.2, 0.9, 1.1), (380, 620, 640, 380))
    return fade((bandpass(saw(f, d), 300, 2500) * 0.35).astype(np.float32), 0.05, 0.15)


def fuse():
    d = 1.0
    t = _t(d)
    s = A.crackle(d, 120)[: len(t)] * 0.6 + bandpass(noise(d), 2000, 8000) * 0.3
    return fade(s.astype(np.float32), 0.05, 0.1)


def launch():
    d = 3.4
    t = _t(d)
    roar = lowpass(noise(d), 700) * np.minimum(1, t / 0.15) * np.exp(-t / 2.2) * 1.4
    rise = whoosh_up_long(d) * 0.8
    b = A.boom(d)[: len(t)] * 0.7
    return (roar + rise + b).astype(np.float32)


def whoosh_up_long(d):
    t = _t(d)
    k = t / d
    return (lowpass(highpass(noise(d), 300), 3000) * k * np.exp(-((k - 0.5) ** 2) / 0.1)).astype(np.float32)


def alarm():
    return A.siren(2.4) * 0.8


LIB = dict(A.LIB)
LIB.update(
    splash=splash, steps=steps, boing=boing, quack=quack, peck=peck, hiss=hiss, gurgle=gurgle, dive=dive,
    bubbles=bubbles, pump=pump, deep=deep, creak=creak, crunch=crunch, cancrush=lambda: crunch(0.45, True),
    weld=weld, rivets=rivets, dong=dong, squeak=squeak, switch=switch, eerie=eerie, shutter=shutter, glass=glass,
    ping=ping, ping_echo=ping_echo, shout=shout, whale=whale, whale2=whale2, breath=breath, tick=tick, yawn=yawn,
    snore=snore, suck=suck, cricket=cricket, projector=projector, crank=crank, crank_fast=lambda: crank(18, 2.0),
    motor=motor, servo=servo, waves=waves, squawk=squawk, sparkle=sparkle, stamp=stamp, flush=flush, alarm=alarm,
    hammer=hammer, fuse=fuse, launch=launch,
)


# --------------------------------------------------------------------------- #
# Морская фоновая музыка: укулеле-пиццикато, «пузырьковая» маримба, мягкий бас
# --------------------------------------------------------------------------- #
def _pluck(f, d=0.45):
    """Простой Карплус–Стронг: щипок струны."""
    n = int(d * SR)
    p = max(2, int(SR / f))
    buf = RNG.uniform(-1, 1, p).astype(np.float32)
    out = np.zeros(n, np.float32)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return out


def music(total):
    bpm = 100
    beat = 60 / bpm
    n = int(total * SR) + SR
    out = np.zeros(n, np.float32)
    mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    # F — Dm — B♭ — C, «морской» вальяжный ход
    prog = [(41, [65, 69, 72]), (38, [62, 65, 69]), (46, [62, 65, 70]), (48, [64, 67, 72])]
    mel = [77, 76, 74, 72, 74, 77, 81, 79, 77, 74, 72, 70, 72, 74, 76, 77]
    rnd = np.random.default_rng(11)
    cache = {}

    def pl(m, d=0.45):
        if (m, d) not in cache:
            cache[(m, d)] = _pluck(mid(m), d)
        return cache[(m, d)]

    bar, t = 0, 0.0
    while t < total:
        root, chord = prog[bar % 4]
        for b in range(4):
            tb = t + b * beat
            i = int(tb * SR)
            if i >= n:
                break
            if b in (0, 2):
                s = A._note(mid(root - 12 if b == 0 else root - 5), 0.55, "bass") * 0.5
                out[i:i + len(s)] += s[: n - i]
            # «укулеле»: аккорд щипком на 2 и 4, лёгкий на офбитах
            if b in (1, 3):
                for j, m in enumerate(chord):
                    k = i + int(j * 0.012 * SR)
                    s = pl(m) * 0.09
                    out[k:k + len(s)] += s[: max(0, n - k)]
            # мелодия маримбой
            for h in range(2):
                if rnd.random() < 0.5:
                    m = mel[(bar * 8 + b * 2 + h) % len(mel)]
                    k = int((tb + h * beat / 2) * SR)
                    s = A._note(mid(m), 0.3) * 0.08
                    out[k:k + len(s)] += s[: max(0, n - k)]
            # пузырёк вместо шейкера
            k = int((tb + beat / 2) * SR)
            s = bubble(rnd.uniform(600, 1200), 0.05) * 0.06
            out[k:k + len(s)] += s[: max(0, n - k)]
        t += 4 * beat
        bar += 1
    return out[: int(total * SR)]


if __name__ == "__main__":
    # быстрая проверка: все звуки синтезируются, длины разумные
    for k, fn in LIB.items():
        s = fn()
        assert np.isfinite(s).all() and len(s) > 0, k
        print(f"{k:12s} {len(s) / SR:5.2f} c  пик {np.max(np.abs(s)):.2f}")
