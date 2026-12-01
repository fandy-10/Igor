"""
Звук «Последнего света», часть 1: музыка, шумы и сведение — всё синтезируется здесь (numpy/scipy),
голоса — файлы ElevenLabs из voice/lastlight01.

  python lastlight/audio.py   ->  output/lastlight_ep01_audio.wav
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from timeline import DURATION, LINES, load_line  # noqa: E402

SR = 48000
N = int(DURATION * SR) + SR
RNG = np.random.default_rng(7)


# --------------------------------------------------------------------------- #
# Примитивы
# --------------------------------------------------------------------------- #
def tvec(dur):
    return np.arange(int(dur * SR)) / SR


def sos_bp(lo, hi, order=2):
    return butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], btype="band", output="sos")


def bp(x, lo, hi, order=2):
    return sosfilt(sos_bp(lo, hi, order), x)


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc / (SR / 2), 0.99), btype="low", output="sos"), x)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), btype="high", output="sos"), x)


def noise(n, seed=None):
    r = RNG if seed is None else np.random.default_rng(seed)
    return r.standard_normal(n).astype(np.float64)


def pink(n, seed=None):
    w = noise(n, seed)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return lfilter(b, a, w) * 3.5


def env_ad(n, a, d, curve=4.0):
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-4), np.exp(-(t - a) / max(d, 1e-4) * curve / 4))
    return e


def env_asr(n, a, r):
    t = np.arange(n) / SR
    dur = n / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.minimum(1, (dur - t) / max(r, 1e-4))
    return np.clip(e, 0, 1)


def place(buf, sig, t0, gain=1.0, pan=0.0):
    """buf: (N,2). pan -1..1."""
    i = int(t0 * SR)
    if i >= len(buf):
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), len(buf) - i)
    if n <= 0:
        return
    if sig.ndim == 1:
        l = math.cos((pan + 1) * math.pi / 4)
        r = math.sin((pan + 1) * math.pi / 4)
        buf[i:i + n, 0] += sig[:n] * gain * l * 1.414
        buf[i:i + n, 1] += sig[:n] * gain * r * 1.414
    else:
        buf[i:i + n] += sig[:n] * gain


def note_freq(name):
    names = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
             "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
    p, o = name[:-1], int(name[-1])
    m = names[p] + (o + 1) * 12
    return 440.0 * 2 ** ((m - 69) / 12)


def saw(f, dur, detune=0.0, harm=40, phase=0.0):
    t = tvec(dur)
    out = np.zeros_like(t)
    f = f * (1 + detune)
    for k in range(1, harm + 1):
        if f * k > SR / 2 * 0.9:
            break
        out += np.sin(2 * np.pi * f * k * t + phase * k) / k
    return out * 0.6


def make_ir(dur=3.0, decay=2.2, seed=3, bright=6000):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for ch in range(2):
        x = noise(n, seed + ch) * np.exp(-t * 6.9 / decay)
        x = lp(x, bright)
        x[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
        ir[:, ch] = x
    ir /= np.sqrt((ir ** 2).sum(axis=0, keepdims=True)) + 1e-9
    return ir


def reverb(x, ir, wet=0.3):
    """x: (n,2)"""
    out = np.zeros((len(x) + len(ir) - 1, 2))
    for ch in range(2):
        out[:, ch] = fftconvolve(x[:, ch], ir[:, ch])
    out = out[: len(x)]
    return x * (1 - wet) + out * wet


# --------------------------------------------------------------------------- #
# Звуки
# --------------------------------------------------------------------------- #
def heartbeat(gain=1.0, seed=0):
    dur = 0.6
    t = tvec(dur)
    out = np.zeros_like(t)
    for k, (t0, g) in enumerate(((0.0, 1.0), (0.2, 0.65))):
        tt = np.clip(t - t0, 0, None)
        f = 48 + 30 * np.exp(-tt * 30)
        ph = 2 * np.pi * np.cumsum(f) / SR
        e = (t >= t0) * np.exp(-tt * 18) * np.minimum(1, tt / 0.004)
        out += np.sin(ph) * e * g
        out += lp(noise(len(t), seed + k), 200) * e * 0.15 * g
    return out * gain


def crunch(seed=0, gain=1.0, heavy=False):
    """Шаг по снегу."""
    dur = 0.24 if not heavy else 0.32
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    x = np.zeros(n)
    k = 90 if not heavy else 120
    pos = (r.beta(1.3, 3.0, k) * n * 0.85).astype(int)
    x[pos] = r.standard_normal(k) * r.uniform(0.3, 1.0, k)
    x = bp(x, 700, 6000, 2) * 2.0
    thump = np.sin(2 * np.pi * (70 if heavy else 95) * tvec(dur)) * env_ad(n, 0.004, 0.05) * (0.5 if heavy else 0.25)
    e = env_ad(n, 0.01, dur * 0.6)
    return (x * e + thump) * gain


def fizzle(dur=1.1):
    """Шипение гаснущей искры."""
    n = int(dur * SR)
    t = tvec(dur)
    nz = noise(n, 11)
    hi = hp(nz, 3000) * np.exp(-t * 4) * 0.5
    sweep_f = 2200 * np.exp(-t * 3.5) + 120
    ph = 2 * np.pi * np.cumsum(sweep_f) / SR
    tone = np.sin(ph) * np.exp(-t * 3.0) * 0.18
    crack = np.zeros(n)
    r = np.random.default_rng(12)
    for _ in range(40):
        i = int(r.beta(1, 4) * n)
        crack[i:i + 40] += r.standard_normal(min(40, n - i)) * r.uniform(0.2, 1)
    crack = hp(crack, 1500) * 0.6
    return hi + tone + crack


def crackle(dur, density=12, seed=0, gain=1.0):
    """Треск огня/угольков."""
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    x = np.zeros(n)
    cnt = int(dur * density)
    for _ in range(cnt):
        i = r.integers(0, n - 200)
        L = r.integers(20, 160)
        x[i:i + L] += r.standard_normal(L) * np.exp(-np.arange(L) / (L / 4)) * r.uniform(0.2, 1.0)
    x = hp(x, 900) * 0.8
    rumble = lp(pink(n, seed + 1), 300) * 0.25
    return (x + rumble) * gain


def fm_bell(f, dur, ratio=3.5, index=2.5, decay=1.6, gain=1.0, detune=0.0):
    t = tvec(dur)
    e = np.exp(-t / decay) * np.minimum(1, t / 0.003)
    ie = index * np.exp(-t / (decay * 0.35))
    f2 = f * (1 + detune)
    s = np.sin(2 * np.pi * f2 * t + ie * np.sin(2 * np.pi * f2 * ratio * t))
    s += 0.25 * np.sin(2 * np.pi * f2 * 2.0 * t) * np.exp(-t / (decay * 0.5))
    return s * e * gain


def glass_clink(seed=0, gain=1.0):
    r = np.random.default_rng(seed)
    f = r.uniform(2400, 3600)
    out = np.zeros(int(0.8 * SR))
    for k, m in enumerate((1.0, 2.76, 5.4)):
        out += fm_bell(f * m, 0.8, ratio=1.41, index=0.6, decay=0.35 / (k + 1), gain=1.0 / (k + 1))
    return out * gain


def church_bell(gain=1.0, base=73.4):
    dur = 9.0
    t = tvec(dur)
    out = np.zeros_like(t)
    partials = [(0.5, 1.0, 7.0), (1.0, 0.8, 5.0), (1.2, 0.55, 3.2), (1.5, 0.35, 2.6), (2.0, 0.6, 2.2), (2.51, 0.25, 1.6),
                (3.0, 0.25, 1.2), (4.07, 0.18, 0.9), (5.2, 0.12, 0.6), (6.3, 0.08, 0.45)]
    for k, (m, a, d) in enumerate(partials):
        f = base * 2 * m
        beat = 1 + 0.002 * np.sin(2 * np.pi * (0.7 + k * 0.13) * t)
        out += a * np.sin(2 * np.pi * f * t * beat) * np.exp(-t / d)
    strike = bp(noise(len(t), 33), 400, 5000) * np.exp(-t * 40) * 0.6
    out = (out + strike) * np.minimum(1, t / 0.002)
    return out * gain * 0.5


def boom(gain=1.0, dur=4.0):
    t = tvec(dur)
    f = 30 + 55 * np.exp(-t * 3)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / 1.3) * np.minimum(1, t / 0.01)
    nz = lp(noise(len(t), 41), 180) * np.exp(-t / 0.5) * 0.6
    return (s + nz) * gain


def riser(dur=2.5, gain=1.0, f0=200, f1=1600, seed=5):
    t = tvec(dur)
    u = t / dur
    e = u ** 3
    nz = noise(len(t), seed)
    # плавающий полосовой фильтр — блоками
    out = np.zeros_like(t)
    blk = 2048
    for i in range(0, len(t), blk):
        c = f0 * (f1 / f0) ** (u[min(i, len(u) - 1)])
        seg = nz[i:i + blk]
        out[i:i + blk] = bp(seg, c * 0.7, c * 1.4, 1)
    tone = sum(np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u * m) / SR) for m in (1, 1.5, 2.02)) * 0.12
    return (out * 0.8 + tone) * e * gain


def whoosh(dur=0.5, gain=1.0, lo=300, hi=3000, seed=9):
    t = tvec(dur)
    nz = noise(len(t), seed)
    out = np.zeros_like(t)
    blk = 1024
    for i in range(0, len(t), blk):
        u = i / len(t)
        c = lo * (hi / lo) ** u
        out[i:i + blk] = bp(nz[i:i + blk], c * 0.6, c * 1.6, 1)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return out * e * gain


def breath(dur=0.9, gain=1.0, inhale=True, seed=3, lo=500, hi=2600, shaky=0.0):
    t = tvec(dur)
    nz = noise(len(t), seed)
    x = bp(nz, lo, hi, 2)
    u = t / dur
    e = (np.sin(np.pi * u) ** (1.5 if inhale else 0.8))
    if shaky > 0:
        e *= 1 - shaky * 0.5 * (1 + np.sin(2 * np.pi * 9 * t))
    return x * e * gain


def keys_jingle(seed=0, gain=1.0):
    out = np.zeros(int(0.8 * SR))
    r = np.random.default_rng(seed)
    for _ in range(6):
        t0 = r.uniform(0, 0.35)
        s = fm_bell(r.uniform(3000, 5200), 0.4, ratio=2.3, index=1.2, decay=0.12, gain=r.uniform(0.3, 0.7))
        i = int(t0 * SR)
        out[i:i + len(s)] += s[: len(out) - i]
    return out * gain


def creak(dur=1.6, gain=1.0, seed=4):
    t = tvec(dur)
    r = np.random.default_rng(seed)
    f = 55 + 35 * np.sin(np.pi * t / dur) + 8 * np.cumsum(r.standard_normal(len(t))) / np.sqrt(SR) * 4
    ph = 2 * np.pi * np.cumsum(np.clip(f, 30, 200)) / SR
    pulse_ = (np.sin(ph) > 0.92).astype(float)
    x = bp(pulse_, 300, 1800, 2) * 2.5
    x += bp(noise(len(t), seed), 200, 900) * 0.15
    return x * env_asr(len(t), 0.1, 0.4) * gain


def whispers(dur, n=14, seed=0, gain=1.0):
    out = np.zeros((int(dur * SR), 2))
    r = np.random.default_rng(seed)
    for k in range(n):
        t0 = r.uniform(0, dur - 0.5)
        L = r.uniform(0.25, 0.7)
        nn = int(L * SR)
        x = bp(noise(nn, seed * 100 + k), r.uniform(1500, 2500), r.uniform(4000, 7000), 2)
        syl = np.abs(np.sin(2 * np.pi * r.uniform(4, 7) * tvec(L))) ** 2
        x = x * syl * env_asr(nn, 0.05, 0.15)
        place(out, x, t0, r.uniform(0.3, 0.9), r.uniform(-0.9, 0.9))
    return out * gain


def murmur(dur, voices=6, seed=0, gain=1.0):
    n = int(dur * SR)
    out = np.zeros(n)
    r = np.random.default_rng(seed)
    for k in range(voices):
        f1 = r.uniform(350, 700)
        x = bp(noise(n, seed + k), f1, f1 * 2.2, 2)
        am = np.clip(np.sin(2 * np.pi * r.uniform(3, 5.5) * tvec(dur) + r.uniform(0, 6)), 0, 1) ** 2
        am *= np.clip(np.sin(2 * np.pi * r.uniform(0.15, 0.4) * tvec(dur) + r.uniform(0, 6)), 0, 1)
        out += x * am
    return lp(out, 1600) * gain


def _smooth_noise(x, seed):
    r = np.random.default_rng(seed)
    k = int(np.max(x)) + 3
    v = r.uniform(-1, 1, k)
    i = np.floor(x).astype(int)
    f = x - i
    u = f * f * (3 - 2 * f)
    return v[i] * (1 - u) + v[i + 1] * u


def wind_gust(t):
    g = 0.5 + 0.3 * _smooth_noise(t * 0.18, 1) + 0.15 * _smooth_noise(t * 0.5, 2)
    g += 0.6 * np.maximum(0, _smooth_noise(t * 0.35 + 10, 3)) ** 2
    return np.clip(g, 0.1, 1.4)


def wind_bed(dur, seed=1):
    """Ветер: шорох + свист, порывы по fbm."""
    n = int(dur * SR)
    t = tvec(dur)
    g = wind_gust(t)
    out = np.zeros((n, 2))
    for ch in range(2):
        pn = pink(n, seed + ch)
        body = bp(pn, 150, 900, 1) * 0.6
        hiss = bp(pn, 2000, 7000, 1) * 0.12
        # свист: полосовой с плавающим центром
        whistle = np.zeros(n)
        blk = 4096
        for i in range(0, n, blk):
            c = 500 + 500 * g[min(i, n - 1)] + 120 * math.sin(i / SR * 0.37 + ch)
            whistle[i:i + blk] = bp(pn[i:i + blk], c * 0.92, c * 1.08, 1)
        out[:, ch] = (body + hiss + whistle * 0.35) * (0.35 + 0.65 * g)
    return out


# --------------------------------------------------------------------------- #
# Музыка
# --------------------------------------------------------------------------- #
def pad(notes, dur, gain=1.0, cutoff=900, attack=2.0, release=2.0, detune=0.004, seed=0, vib=0.0):
    out = np.zeros((int(dur * SR), 2))
    for k, nm in enumerate(notes):
        f = note_freq(nm) if isinstance(nm, str) else nm
        for ch, d in ((0, -detune), (1, detune)):
            s = saw(f, dur, detune=d * (1 + 0.3 * k), harm=24, phase=k * 0.7 + ch)
            if vib:
                pass
            out[:, ch] += s
    for ch in range(2):
        out[:, ch] = lp(out[:, ch], cutoff, 2)
    e = env_asr(len(out), attack, release)
    return out * e[:, None] * gain / max(1, len(notes)) ** 0.5


def choir(notes, dur, vowel="a", gain=1.0, attack=2.5, release=2.0, seed=0):
    F = {"a": [(800, 1.0, 80), (1150, 0.5, 90), (2900, 0.25, 120)], "o": [(450, 1.0, 70), (800, 0.45, 80), (2830, 0.15, 100)],
         "u": [(325, 1.0, 50), (700, 0.3, 60), (2530, 0.1, 100)]}[vowel]
    n = int(dur * SR)
    out = np.zeros((n, 2))
    t = tvec(dur)
    for k, nm in enumerate(notes):
        f0 = note_freq(nm)
        for v in range(3):
            vib = 1 + 0.006 * np.sin(2 * np.pi * (4.8 + v * 0.37) * t + v + k)
            ph = 2 * np.pi * np.cumsum(f0 * vib * (1 + (v - 1) * 0.005)) / SR
            src_ = np.zeros(n)
            for h in range(1, 30):
                if f0 * h > 9000:
                    break
                src_ += np.sin(ph * h) / h
            sig = np.zeros(n)
            for (fc, a, bw) in F:
                sig += bp(src_, fc - bw, fc + bw, 1) * a
            pan = (v - 1) * 0.6
            out[:, 0] += sig * math.cos((pan + 1) * math.pi / 4)
            out[:, 1] += sig * math.sin((pan + 1) * math.pi / 4)
    e = env_asr(n, attack, release)
    return out * e[:, None] * gain / max(1, len(notes))


LULLABY = [("A4", 1), ("D5", 1), ("F5", 1), ("E5", 1.5), ("D5", 0.5), ("C5", 1), ("D5", 1), ("A4", 1), ("F4", 1),
           ("G4", 2), ("A4", 1), ("E4", 1), ("F4", 1), ("A4", 1), ("D4", 3)]
LULLABY_CHORDS = [["D3", "A3", "F3"], ["A2", "E3", "C3"], ["D3", "A3", "F3"], ["G2", "D3", "Bb2"], ["A2", "E3", "C#3"],
                  ["D3", "A3", "F3"]]


def music_box(t0, buf, tempo=72.0, gain=1.0, notes=LULLABY, chords=LULLABY_CHORDS, slow=1.0):
    beat = 60 / tempo * slow
    t = t0
    for k, (nm, d) in enumerate(notes):
        f = note_freq(nm)
        s = fm_bell(f, 3.0, ratio=3.5, index=2.0, decay=1.2, gain=0.5, detune=0.0015 * math.sin(k))
        s += fm_bell(f * 2, 3.0, ratio=4.1, index=1.0, decay=0.6, gain=0.12)
        place(buf, s, t, gain, pan=0.25 * math.sin(k * 1.3))
        t += d * beat
    # мягкие аккорды «челестой» на сильные доли
    for k, ch in enumerate(chords):
        for j, nm in enumerate(ch):
            s = fm_bell(note_freq(nm), 4.0, ratio=2.0, index=0.8, decay=2.2, gain=0.22)
            place(buf, s, t0 + k * 3 * beat + j * 0.03, gain, pan=-0.3 + 0.3 * j)


# --------------------------------------------------------------------------- #
# Сведение
# --------------------------------------------------------------------------- #
def voice_track():
    """Голоса с обработкой по ролям. Возвращает (stereo, огибающая для дакинга)."""
    out = np.zeros((N, 2))
    ir_room = make_ir(1.2, 0.9, seed=21, bright=5000)
    ir_big = make_ir(2.6, 2.0, seed=22, bright=4500)
    for lid, (t0, who) in LINES.items():
        a = load_line(lid).astype(np.float64)
        a = hp(a, 85)
        if who == "G":
            # маска: металлический гребёнчатый резонанс + чуть ниже
            idx = np.arange(0, len(a), 1.06)
            a = np.interp(idx, np.arange(len(a)), a)
            d = int(0.0042 * SR)
            den = np.zeros(d + 1)
            den[0] = 1
            den[d] = -0.55
            y = lfilter([1.0], den, a)
            a = 0.55 * a + 0.45 * y / 2.2
            a = a + 0.4 * bp(a, 900, 2600)
            gain = 1.05
        elif who == "F":
            gain = 1.1
        else:
            gain = 1.0
        # мягкая компрессия
        rms = np.sqrt(np.convolve(a * a, np.ones(480) / 480, "same")) + 1e-6
        g = np.minimum(1, (0.12 / rms) ** 0.35)
        a = a * g
        a = a / (np.max(np.abs(a)) + 1e-9) * 0.7 * gain
        st = np.stack([a, a], -1)
        ir = ir_big if who == "G" else ir_room
        wet = 0.22 if who == "G" else 0.1
        st = reverb(st, ir, wet)
        place(out, st, t0)
    env = np.abs(out[:, 0])
    k = int(0.15 * SR)
    env = np.convolve(env, np.ones(k) / k, "same")
    env = env / (env.max() + 1e-9)
    return out, np.clip(env * 3, 0, 1)


def ext_gain_curve():
    """1 — улица (ветер громко), 0.25 — в мастерской (приглушённо)."""
    pts = [(0, 0.8), (6.4, 0.8), (6.5, 1.0), (35.4, 1.0), (35.8, 0.18), (53.8, 0.18), (54.1, 1.0), (61.2, 1.0),
           (61.3, 0.7), (67.5, 0.7), (67.7, 1.1), (82.2, 1.0), (82.4, 0.55), (88.2, 0.6), (95, 0.0)]
    t = np.arange(N) / SR
    xs, ys = zip(*pts)
    return np.interp(t, xs, ys)


def build():
    from timeline import DURATION
    music = np.zeros((N, 2))
    sfx = np.zeros((N, 2))
    amb = np.zeros((N, 2))

    # ---------------- атмосфера
    wb = wind_bed(DURATION + 1)
    amb[: len(wb)] += wb * ext_gain_curve()[: len(wb), None] * 0.22
    # ветер в мастерской — глухой
    room = lp(wb[:, 0], 300)
    roomg = 1 - ext_gain_curve()[: len(wb)]
    amb[: len(wb), 0] += room * roomg * 0.25
    amb[: len(wb), 1] += room * roomg * 0.25
    # гул города на улицах
    for t0, t1 in ((12.1, 18.8), (22.2, 27.4), (54.0, 61.2)):
        m = murmur(t1 - t0, voices=7, seed=int(t0))
        m = m * env_asr(len(m), 0.6, 0.6)
        place(amb, m, t0, 0.05, 0.0)

    # ---------------- 1. сердце, треск искры, шипение
    for k in range(4):
        place(sfx, heartbeat(0.9), 0.05 + k * 0.85, 0.55)
    place(sfx, crackle(2.7, density=30, seed=3, gain=0.15), 0.0, 1.0, 0.0)
    place(sfx, fizzle(), 2.62, 0.55)
    place(sfx, whoosh(1.2, 0.5, 200, 900, seed=4), 2.9, 0.6, -0.3)
    place(sfx, boom(0.25, 2.5), 2.72, 1.0)
    # 2. дрожащее дыхание
    place(sfx, breath(0.7, 0.35, seed=5, shaky=0.8), 3.45, 1.0, 0.1)
    place(sfx, breath(0.9, 0.25, inhale=False, seed=6, lo=300, hi=1500), 5.9, 1.0, 0.1)
    for k in range(3):
        place(sfx, heartbeat(0.6), 3.6 + k * 1.05, 0.35)

    # ---------------- музыка: дрон всего пролога
    music_rng = [(6.2, 22.6, ["D2", "A2", "D3"], 700), (22.0, 35.8, ["D2", "Ab2", "D3"], 500)]
    for t0, t1, notes, cut in music_rng:
        place(music, pad(notes, t1 - t0, gain=0.5, cutoff=cut, attack=2.5, release=2.0), t0)
    # 3-5. колыбельная Лампады (музыкальная шкатулка)
    music_box(6.9, music, tempo=72, gain=0.42)
    place(music, pad(["F3", "A3", "D4"], 15.0, gain=0.18, cutoff=1400, attack=4, release=3), 7.5)
    # огромный медленный «вдох» при открытии города
    place(sfx, riser(3.0, 0.25, 80, 400, seed=8), 6.5, 1.0)
    # 4. шаги горожан
    for k in range(40):
        t0 = 12.2 + k * 0.33 + 0.1 * math.sin(k * 3.1)
        place(sfx, crunch(seed=100 + k, gain=0.25), t0, 1.0, math.sin(k * 1.7) * 0.7)
    # 5. «Лампада» — мерцающий аккорд
    for j, nm in enumerate(["D5", "F5", "A5", "E6"]):
        place(music, fm_bell(note_freq(nm), 5.0, ratio=2.0, index=0.6, decay=2.5, gain=0.18), 20.6 + j * 0.08, 1.0,
              -0.4 + j * 0.25)

    # ---------------- 6-8. Гасители: тяжёлые шаги, ключи, ворота, равнина
    place(music, choir(["D3", "Ab3"], 13.0, vowel="u", gain=0.5, attack=3, release=3), 22.4)
    for k in range(9):
        place(sfx, crunch(seed=200 + k, gain=0.6, heavy=True), 24.9 + k * 0.42, 1.0, 0.5)
    place(sfx, keys_jingle(1, 0.45), 25.4, 1.0, 0.6)
    place(sfx, keys_jingle(2, 0.35), 26.4, 1.0, 0.4)
    place(sfx, breath(1.4, 0.18, seed=9, lo=300, hi=1200), 23.0, 1.0, -0.3)
    place(sfx, creak(1.8, 0.5), 27.5, 1.0, 0.0)
    for k in range(10):
        place(sfx, crunch(seed=300 + k, gain=0.45, heavy=True), 27.6 + k * 0.45, 1.0, 0.1 * math.sin(k))
    place(sfx, whispers(3.5, n=10, seed=3, gain=0.05), 31.9, 1.0)
    place(sfx, boom(0.3, 3.0), 31.8, 1.0)

    # ---------------- 9-12. мастерская: печь, стекло, «сердце»
    place(sfx, crackle(18.4, density=14, seed=40, gain=0.12), 35.6, 1.0, -0.5)
    fur = lp(pink(int(18.4 * SR), 41), 220) * 0.25
    place(sfx, fur * env_asr(len(fur), 0.5, 0.8), 35.6, 1.0, -0.4)
    place(sfx, glass_clink(3, 0.25), 35.85, 1.0, 0.3)
    warm = [(35.6, 41.4, ["D3", "F3", "A3"]), (41.4, 45.6, ["Bb2", "F3", "D4"]), (45.6, 50.0, ["F3", "A3", "C4"]),
            (50.0, 54.2, ["A2", "E3", "C#4"])]
    for t0, t1, nt in warm:
        place(music, pad(nt, t1 - t0 + 1.5, gain=0.28, cutoff=1100, attack=1.2, release=1.4), t0)
    # выдувание: дыхание сквозь трубку + шипение стекла
    for k in range(3):
        place(sfx, breath(1.0, 0.3, inhale=False, seed=50 + k, lo=250, hi=900), 42.2 + k * 1.2, 1.0, -0.2)
    place(sfx, crackle(4.0, density=20, seed=55, gain=0.15), 41.6, 1.0, -0.6)
    # стекло позвякивает в ладонях
    for k in range(3):
        place(sfx, glass_clink(60 + k, 0.2), 46.0 + k * 0.6, 1.0, 0.1)
    # щелчок и вспышка огонька
    click = np.zeros(int(0.3 * SR))
    click[:60] = noise(60, 70) * np.linspace(1, 0, 60)
    click = hp(click, 2000) * 1.2 + fm_bell(3200, 0.3, ratio=1.5, index=0.5, decay=0.08, gain=0.4)
    place(sfx, click, 48.25, 0.8, 0.0)
    place(sfx, whoosh(0.6, 0.7, 150, 1400, seed=71), 48.25, 1.0)
    place(sfx, crackle(5.8, density=10, seed=72, gain=0.18), 48.3, 1.0)
    music_box(48.3, music, tempo=60, gain=0.3, notes=LULLABY[:6], chords=[])

    # ---------------- 13-16. улица, Гаситель, колпак
    place(music, pad(["D2", "D3"], 6.0, gain=0.35, cutoff=400, attack=0.8, release=0.4), 54.0)
    for k in range(int(5.4 / 0.3)):
        # глухой пульс-остинато
        s = np.sin(2 * np.pi * note_freq("D2") * tvec(0.25)) * env_ad(int(0.25 * SR), 0.005, 0.12)
        place(music, s, 54.05 + k * 0.3, 0.28)
    for k in range(6):
        place(sfx, crunch(seed=400 + k, gain=0.5), 54.2 + k * 0.933, 1.0, 0.0)
    for k in range(14):
        place(sfx, crunch(seed=420 + k, gain=0.25), 54.3 + k * 0.41, 1.0, math.sin(k * 2.3) * 0.8)
    place(sfx, crackle(13.6, density=12, seed=80, gain=0.1), 54.0, 1.0)
    # «Стоять»: свист шеста, удар, ключи, вздох
    place(sfx, whoosh(0.35, 0.9, 400, 2500, seed=81), 59.35, 1.0, 0.4)
    place(sfx, boom(0.35, 1.2), 59.62, 1.0)
    place(sfx, keys_jingle(5, 0.4), 59.65, 1.0, 0.5)
    place(sfx, breath(0.45, 0.4, seed=82, shaky=0.5), 59.75, 1.0, -0.1)
    # дыхание сквозь решётку маски и принюхивание
    for k, t0 in enumerate((61.3, 61.75, 62.0, 62.2, 63.4)):
        b = breath(0.35 if k in (1, 2, 3) else 0.9, 0.35, inhale=True, seed=90 + k, lo=700, hi=3000)
        d = int(0.0042 * SR)
        den = np.zeros(d + 1)
        den[0] = 1
        den[d] = -0.5
        y = lfilter([1.0], den, b)
        place(sfx, y * 0.6, t0, 1.0, 0.2)
    # сердце колотится
    for k in range(int(6.6 / 0.55)):
        place(sfx, heartbeat(1.0, seed=k), 61.3 + k * 0.55, 0.5 + 0.03 * k)
    place(sfx, riser(5.4, 0.35, 120, 1800, seed=95), 63.9, 1.0)
    place(music, choir(["D4", "Eb4", "A4"], 5.5, vowel="o", gain=0.35, attack=4.5, release=0.3), 63.8)

    # ---------------- 17. колокол
    bell = church_bell(1.0)
    place(sfx, bell, 69.25, 0.9, 0.0)
    place(sfx, boom(0.5, 4.0), 69.25, 1.0)
    snow_fall = bp(noise(int(2.5 * SR), 110), 2000, 8000) * env_ad(int(2.5 * SR), 0.05, 1.2) * 0.12
    place(sfx, snow_fall, 69.4, 1.0, 0.0)

    # ---------------- 18-19. Погасшие: хор, стон, шёпот
    place(music, choir(["D3", "F3", "A3", "E4"], 11.5, vowel="a", gain=0.6, attack=4.0, release=2.5), 70.6)
    place(music, pad(["D1", "D2"], 12.0, gain=0.6, cutoff=180, attack=3, release=2), 70.6)
    moan = choir(["D2", "Eb2"], 10.0, vowel="u", gain=0.35, attack=3.0, release=2.0)
    place(sfx, moan, 71.5, 1.0)
    place(sfx, whispers(3.4, n=40, seed=9, gain=0.12), 78.9, 1.0)
    place(sfx, riser(2.8, 0.25, 300, 2400, seed=120), 79.3, 1.0)
    place(sfx, boom(0.4, 3.0), 77.9, 1.0)

    # ---------------- 20-21. тишина, затем «моргание»
    tone = np.sin(2 * np.pi * note_freq("A5") * tvec(4.0)) * env_asr(int(4.0 * SR), 1.5, 1.0) * 0.06
    tone += np.sin(2 * np.pi * note_freq("A5") * 1.5 * tvec(4.0)) * env_asr(int(4.0 * SR), 2.0, 1.0) * 0.03
    place(music, tone, 82.4, 1.0)
    place(sfx, riser(1.25, 0.6, 100, 3000, seed=130), 84.88, 1.0)
    place(sfx, boom(0.9, 5.0), 86.12, 1.0)
    shimmer = pad(["D4", "F#4", "A4", "D5"], 5.0, gain=0.35, cutoff=3500, attack=0.05, release=3.0)
    place(music, shimmer, 86.12, 1.0)
    for j, nm in enumerate(["D6", "A6", "F#6"]):
        place(music, fm_bell(note_freq(nm), 4.0, ratio=1.0, index=0.4, decay=2.0, gain=0.12), 86.14 + 0.05 * j, 1.0)

    # ---------------- 22. титр: колыбельная медленно
    music_box(88.7, music, tempo=58, gain=0.38, notes=LULLABY[:9], chords=LULLABY_CHORDS[:3])
    place(music, pad(["D2", "A2", "F3"], 7.0, gain=0.35, cutoff=600, attack=1.5, release=2.5), 88.2)
    place(sfx, crackle(6.5, density=6, seed=150, gain=0.08), 88.3, 1.0)

    # ---------------- реверберация шин
    ir_hall = make_ir(3.5, 2.8, seed=5, bright=5500)
    music = reverb(music, ir_hall, 0.35)
    sfx = reverb(sfx, make_ir(1.8, 1.4, seed=6, bright=7000), 0.18)

    voice, venv = voice_track()
    L = int(DURATION * SR)
    music, sfx, amb, voice, venv = music[:L], sfx[:L], amb[:L], voice[:L], venv[:L]
    mix = (music * (0.42 * (1 - 0.68 * venv))[:, None]
           + sfx * (0.55 * (1 - 0.58 * venv))[:, None]
           + amb * (3.2 * (1 - 0.3 * venv))[:, None]
           + voice)
    # мастер: громкость по речи (-16 dBFS), пики — мягким лимитером
    speech = venv > 0.15
    vr = np.sqrt(np.mean(voice[speech] ** 2)) + 1e-9
    g = 10 ** (-16 / 20) / vr
    mix = mix * g
    thr = 0.7
    a = np.abs(mix)
    over = a > thr
    mix[over] = np.sign(mix[over]) * (thr + (1 - thr) * np.tanh((a[over] - thr) / (1 - thr)))
    mix *= 0.97
    # затухание в конце
    fade = np.ones(len(mix))
    k = int(0.8 * SR)
    fade[-k:] = np.linspace(1, 0, k)
    mix *= fade[:, None]
    return mix


def write_wav(path, x):
    x16 = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(x16.tobytes())


if __name__ == "__main__":
    out = HERE.parent / "output"
    out.mkdir(exist_ok=True)
    mix = build()
    write_wav(out / "lastlight_ep01_audio.wav", mix)
    print("audio ok", mix.shape, float(np.sqrt(np.mean(mix ** 2))))
