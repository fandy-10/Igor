"""Звуки серии «Ваня строит воздушный шар» и светлая «воздушная» музыка (numpy, без внешних файлов).

Базовые звуки берутся из sub3d/sfx.py (а он — из bunker/audio.py), здесь — новые: огонь, горелка, ветер,
животные, птицы, иней, молния, рация, пропеллер и т. д.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

import importlib.util  # noqa: E402

# sub3d/sfx.py грузим под своим именем, чтобы не столкнуться с этим модулем (тоже «sfx»)
_spec = importlib.util.spec_from_file_location("sub3d_sfx", Path(__file__).resolve().parent.parent / "sub3d" / "sfx.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

A = B.A
SR = B.SR
RNG = np.random.default_rng(17)
_t, lowpass, highpass, bandpass, tone, saw, fade = B._t, B.lowpass, B.highpass, B.bandpass, B.tone, B.saw, B.fade


def noise(d):
    return RNG.normal(0, 1, int(d * SR)).astype(np.float32)


def env_ar(d, a=0.01, r=0.1):
    t = _t(d)
    return np.clip(np.minimum(t / max(a, 1e-4), (d - t) / max(r, 1e-4)), 0, 1).astype(np.float32)


def mix_at(out, s, at):
    i = int(at * SR)
    if i >= len(out):
        return out
    s = s[: len(out) - i]
    out[i:i + len(s)] += s
    return out


# --------------------------------------------------------------------------- #
# огонь и горелка
# --------------------------------------------------------------------------- #
def crackle_bed(d, rate=18):
    out = np.zeros(int(d * SR), np.float32)
    for _ in range(int(d * rate)):
        at = RNG.uniform(0, d - 0.03)
        t = _t(0.02)
        s = highpass(noise(0.02), 2000) * np.exp(-t / 0.003) * RNG.uniform(0.3, 1)
        mix_at(out, s, at)
    return out


def fire(d=1.6):
    roar = lowpass(noise(d), 500) * 1.4 + bandpass(noise(d), 400, 1600) * 0.3
    return ((roar + crackle_bed(d) * 0.8) * env_ar(d, 0.15, 0.5) * 0.6).astype(np.float32)


def fire_big():
    d = 2.2
    w = whoosh_soft(0.5, True)
    s = fire(d) * 1.4
    s[: len(w)] += w * 0.8
    return s


def burner(d=1.5):
    """Газовая горелка: мощное «ФШШШ» с низким гулом."""
    t = _t(d)
    roar = lowpass(noise(d), 1200) * 1.0 + bandpass(noise(d), 1500, 5000) * 0.35
    rumble = np.sin(2 * np.pi * 48 * t) * 0.35 * (1 + 0.3 * np.sin(2 * np.pi * 9 * t))
    e = np.minimum(1, t / 0.05) * np.clip((d - t) / 0.4, 0, 1)
    return ((roar + rumble) * e * 0.7).astype(np.float32)


def match():
    d = 0.5
    t = _t(d)
    scr = bandpass(noise(0.12), 2000, 7000) * np.exp(-_t(0.12) / 0.04)
    s = lowpass(noise(d), 700) * np.minimum(1, t / 0.08) * np.exp(-t / 0.3) * 0.7
    s[: len(scr)] += scr
    return s.astype(np.float32)


def whoosh_soft(d=0.6, up=False):
    return A.whoosh(d, up)


# --------------------------------------------------------------------------- #
# воздух, ветер, холод
# --------------------------------------------------------------------------- #
def wind(d=3.0):
    t = _t(d)
    w = noise(d)
    s = np.zeros_like(w)
    # «свист» ветра: полосовой шум с плавающей частотой — складываем несколько полос
    for lo, g, sp in ((250, 0.9, 0.31), (700, 0.45, 0.47), (1400, 0.18, 0.73)):
        s += bandpass(w, lo, lo * 1.8) * g * (0.6 + 0.4 * np.sin(2 * np.pi * sp * t + lo))
    return (s * env_ar(d, 0.8, 1.0) * 1.2).astype(np.float32)


def freeze():
    """Ледяное «дзынь»: звон + хруст инея."""
    d = 1.4
    t = _t(d)
    bell = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / dd) * g for f, dd, g in ((2093, 0.6, 0.5), (3136, 0.4, 0.35), (4186, 0.3, 0.25), (5274, 0.2, 0.15)))
    cr = B.crunch(0.5, True) * 0.4
    s = bell.astype(np.float32)
    s[: len(cr)] += cr
    return s


def teeth():
    d = 1.0
    out = np.zeros(int(d * SR), np.float32)
    for i in range(14):
        t = _t(0.03)
        out = mix_at(out, (bandpass(noise(0.03), 1500, 5000) * np.exp(-t / 0.006)).astype(np.float32), i * 0.065)
    return out


def stretch():
    """Натягивается ткань/верёвка: скрип вверх."""
    d = 0.7
    t = _t(d)
    f = 180 + 260 * t / d
    s = saw(f, d) * 0.3 + bandpass(noise(d), 600, 2400) * 0.4
    return (lowpass(s, 2500) * env_ar(d, 0.05, 0.15)).astype(np.float32)


# --------------------------------------------------------------------------- #
# шарики, удары, бытовое
# --------------------------------------------------------------------------- #
def bpop():
    """Лопнувший воздушный шарик."""
    d = 0.25
    t = _t(d)
    s = highpass(noise(d), 800) * np.exp(-t / 0.018) + np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.03) * 0.6
    return s.astype(np.float32)


def bang():
    d = 0.6
    t = _t(d)
    s = highpass(noise(d), 300) * np.exp(-t / 0.05) + np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.12)
    return s.astype(np.float32)


def fall_whistle():
    d = 1.4
    t = _t(d)
    f = 1900 * np.exp(-t * 0.9) + 300
    return (tone(f, d, 99) * env_ar(d, 0.05, 0.1) * 0.5).astype(np.float32)


def whistle():
    """Насвистывание: две ноты вверх-вниз."""
    d = 1.0
    t = _t(d)
    f = np.where(t < 0.45, 1500 + 300 * t / 0.45, 1800 - 600 * (t - 0.45) / 0.55)
    vib = 1 + 0.01 * np.sin(2 * np.pi * 6 * t)
    s = tone(f * vib, d, 99) * env_ar(d, 0.05, 0.2) + bandpass(noise(d), 1400, 2200) * 0.05
    return (s * 0.5).astype(np.float32)


def hay():
    """Шорох сена."""
    d = 1.2
    t = _t(d)
    s = bandpass(noise(d), 1500, 6000) * np.exp(-t / 0.35) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 13 * t)))
    return (s + crackle_bed(d, 40) * np.exp(-t / 0.3)).astype(np.float32)


def stitch():
    d = 0.16
    t = _t(d)
    s = bandpass(noise(d), 2500, 8000) * np.sin(np.pi * t / d) ** 2
    return s.astype(np.float32)


def zip_():
    d = 0.45
    t = _t(d)
    clicks = np.sign(np.sin(2 * np.pi * (60 + 140 * t / d) * t)) * 0.5
    s = bandpass(noise(d) * 0.4 + clicks, 1500, 7000) * env_ar(d, 0.02, 0.05)
    return s.astype(np.float32)


def pour():
    d = 1.4
    t = _t(d)
    s = bandpass(noise(d), 300, 1500) * 0.6
    out = s * env_ar(d, 0.1, 0.3)
    for i in range(20):
        out = mix_at(out, B.bubble(RNG.uniform(500, 1400), 0.05) * 0.4, RNG.uniform(0, d - 0.1))
    # тон наполняющейся кружки
    out += tone(500 + 500 * t / d, d, 99) * 0.05 * env_ar(d, 0.1, 0.3)
    return out.astype(np.float32)


def drip():
    return B.bubble(900, 0.12) * 1.0


def rope():
    """Канат ловят: шлепок + скрип."""
    d = 0.7
    t = _t(d)
    slap = highpass(noise(0.06), 600) * np.exp(-_t(0.06) / 0.012)
    s = B.creak()[: int(d * SR)] * 0.6
    s = np.pad(s, (0, max(0, int(d * SR) - len(s))))
    s[: len(slap)] += slap
    return s.astype(np.float32)


def radio():
    """Рация: щелчок + шипение + «пик»."""
    d = 0.9
    t = _t(d)
    s = bandpass(noise(d), 1200, 4500) * 0.35 * env_ar(d, 0.02, 0.1)
    s[: int(0.02 * SR)] += 0.8
    s += tone(1800, d, 99) * ((t > 0.6) & (t < 0.75)) * 0.4
    return s.astype(np.float32)


def propeller(d=2.0):
    t = _t(d)
    rate = 14 + 16 * np.minimum(1, t / 1.2)
    ph = np.cumsum(rate) / SR
    chop = (0.5 + 0.5 * np.cos(2 * np.pi * ph)) ** 4
    s = lowpass(noise(d), 900) * chop + np.sin(2 * np.pi * 70 * t) * 0.15
    return (s * env_ar(d, 0.2, 0.4)).astype(np.float32)


# --------------------------------------------------------------------------- #
# животные и птицы
# --------------------------------------------------------------------------- #
def baa():
    d = 0.8
    t = _t(d)
    f0 = 330 * (1 + 0.08 * np.sin(2 * np.pi * 22 * t)) * (1 - 0.1 * t)
    s = saw(f0, d)
    s = bandpass(s, 500, 1100) * 1.0 + bandpass(s, 2000, 3200) * 0.4
    return (s * env_ar(d, 0.04, 0.2) * 0.8).astype(np.float32)


def rooster():
    """Ку-ка-ре-ку: четыре слога с подъёмом и долгим концом."""
    out = np.zeros(int(1.6 * SR), np.float32)
    for at, d, f0, f1 in ((0.0, 0.12, 600, 650), (0.15, 0.12, 700, 760), (0.3, 0.18, 820, 900), (0.52, 0.9, 950, 640)):
        t = _t(d)
        s = saw(np.linspace(f0, f1, len(t)) * (1 + 0.02 * np.sin(2 * np.pi * 30 * t)), d)
        s = bandpass(s, 900, 2600) + bandpass(s, 2800, 4200) * 0.3
        out = mix_at(out, (s * env_ar(d, 0.02, 0.08)).astype(np.float32), at)
    return out


def honk():
    """Гусиное «га-га-га»."""
    out = np.zeros(int(1.0 * SR), np.float32)
    for i in range(3):
        d = 0.16
        t = _t(d)
        s = saw(400 * (1 - 0.15 * t / d) * (1 + 0.03 * np.sin(2 * np.pi * 40 * t)), d)
        s = bandpass(s, 700, 1800) + bandpass(s, 2200, 3200) * 0.4
        out = mix_at(out, (s * env_ar(d, 0.01, 0.05)).astype(np.float32), i * 0.24 + RNG.uniform(0, 0.03))
    return out


def chirp(f0, d=0.09):
    t = _t(d)
    f = f0 * (1 + 0.35 * np.sin(np.pi * t / d))
    return (tone(f, d, 99) * np.sin(np.pi * t / d) ** 2).astype(np.float32)


def birds(d=3.0):
    out = np.zeros(int(d * SR), np.float32)
    at = 0.1
    while at < d - 0.3:
        f0 = RNG.uniform(2600, 4200)
        for k in range(RNG.integers(2, 5)):
            out = mix_at(out, chirp(f0 * RNG.uniform(0.95, 1.08), RNG.uniform(0.05, 0.1)) * 0.4, at + k * 0.11)
        at += RNG.uniform(0.35, 0.8)
    return out


LIB = dict(B.LIB)
LIB.update(
    fire=fire, fire_big=fire_big, burner=burner, match=match, wind=wind, freeze=freeze, teeth=teeth, stretch=stretch,
    bpop=bpop, bang=bang, fall_whistle=fall_whistle, whistle=whistle, hay=hay, stitch=stitch, zip=zip_, pour=pour,
    drip=drip, rope=rope, radio=radio, propeller=propeller, baa=baa, rooster=rooster, honk=honk, birds=birds,
)


# --------------------------------------------------------------------------- #
# Светлая «воздушная» музыка: мажор, ~108 bpm — щипковые аккорды, маримба, «флейта», мягкий бас
# --------------------------------------------------------------------------- #
def _flute(f, d):
    t = _t(d)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.2)
    s = tone(f * vib, d, 99) + 0.15 * tone(2 * f * vib, d, 99) + bandpass(noise(d), f * 0.9, min(f * 2.5, SR / 2 - 100)) * 0.04
    return (s * env_ar(d, 0.06, d * 0.4)).astype(np.float32)


def music(total):
    bpm = 108
    beat = 60 / bpm
    n = int(total * SR) + SR
    out = np.zeros(n, np.float32)
    mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    # D — A — Bm — G, светлый подъём
    prog = [(38, [62, 66, 69]), (45, [61, 64, 69]), (47, [62, 66, 71]), (43, [62, 67, 71])]
    mel = [78, 76, 74, 76, 78, 81, 78, 76, 74, 73, 71, 73, 74, 76, 78, 74]
    rnd = np.random.default_rng(5)
    cache = {}

    def pl(m, d=0.5):
        if (m, d) not in cache:
            cache[(m, d)] = B._pluck(mid(m), d)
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
                s = A._note(mid(root - 12 if b == 0 else root - 5), 0.5, "bass") * 0.5
                out[i:i + len(s)] += s[: n - i]
            for h in range(2):   # щипковые аккорды на восьмых, акцент на долю
                k = int((tb + h * beat / 2) * SR)
                for j, m in enumerate(chord):
                    kk = k + int(j * 0.01 * SR)
                    s = pl(m) * (0.07 if h == 0 else 0.045)
                    out[kk:kk + len(s)] += s[: max(0, n - kk)]
            if rnd.random() < 0.55:   # маримба
                m = mel[(bar * 4 + b) % len(mel)]
                k = int((tb + beat / 2) * SR)
                s = A._note(mid(m), 0.3) * 0.07
                out[k:k + len(s)] += s[: max(0, n - k)]
            # шейкер
            k = int((tb + beat / 2) * SR)
            s = highpass(noise(0.05), 5000) * np.exp(-_t(0.05) / 0.012) * 0.05
            out[k:k + len(s)] += s[: max(0, n - k)]
        # «флейта»: длинная нота каждый второй такт
        if bar % 2 == 1:
            m = mel[(bar * 3) % len(mel)] - 12
            s = _flute(mid(m), 4 * beat * 0.95) * 0.06
            out[int(t * SR):int(t * SR) + len(s)] += s[: max(0, n - int(t * SR))]
        t += 4 * beat
        bar += 1
    return out[: int(total * SR)]


if __name__ == "__main__":
    for k, fn in LIB.items():
        s = fn()
        assert np.isfinite(s).all() and len(s) > 0, k
    print("ok", len(LIB), "звуков")
