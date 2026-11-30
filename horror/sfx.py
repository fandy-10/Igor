"""Синтез звуков без внешних файлов: дождь, гром, стук, шлепки шагов, капли, гул, сердце, колокольчик."""
from __future__ import annotations

import numpy as np

SR = 48000
RNG = np.random.default_rng(7)


def _t(d):
    return np.arange(int(d * SR)) / SR


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    # векторизовано через lfilter-подобную рекурсию блоками
    try:
        from scipy.signal import lfilter  # type: ignore
        return lfilter([1 - a], [1, -a], x).astype(np.float32)
    except Exception:
        for i, v in enumerate(x):
            acc = (1 - a) * v + a * acc
            y[i] = acc
        return y


def highpass(x, cutoff):
    return (x - lowpass(x, cutoff)).astype(np.float32)


def env_exp(n, decay):
    return np.exp(-np.arange(n) / SR / decay)


def rain(d, intensity=1.0):
    n = int(d * SR)
    w = RNG.normal(0, 1, n).astype(np.float32)
    hiss = highpass(lowpass(w, 6000), 400) * 0.18
    rumble = lowpass(w, 300) * 0.25
    # капли по крыше
    drops = np.zeros(n, np.float32)
    for pos in RNG.integers(0, max(1, n - 2000), int(d * 35)):
        k = np.arange(600)
        drops[pos:pos + 600] += (RNG.normal(0, 1, 600) * np.exp(-k / 90)).astype(np.float32) * RNG.uniform(0.05, 0.2)
    return (hiss + rumble + highpass(drops, 1500)) * intensity


def thunder(d=3.5):
    n = int(d * SR)
    w = RNG.normal(0, 1, n).astype(np.float32)
    e = np.minimum(1, np.arange(n) / (0.08 * SR)) * env_exp(n, 1.1)
    crackle = (RNG.random(n) < 0.002) * RNG.normal(0, 1, n) * env_exp(n, 0.4)
    return lowpass(w * e, 160) * 2.2 + lowpass(crackle.astype(np.float32), 2000) * 0.6


def knock():
    t = _t(0.35)
    body = np.sin(2 * np.pi * (95 + 40 * np.exp(-t / 0.02)) * t) * env_exp(len(t), 0.06)
    click = RNG.normal(0, 1, len(t)) * env_exp(len(t), 0.006)
    wood = np.sin(2 * np.pi * 310 * t) * env_exp(len(t), 0.03) * 0.4
    return (body * 0.9 + lowpass(click.astype(np.float32), 3000) * 0.5 + wood).astype(np.float32)


def wet_step():
    n = int(0.25 * SR)
    w = RNG.normal(0, 1, n).astype(np.float32)
    e = env_exp(n, 0.05)
    slap = lowpass(w * e, 2500) * 0.9
    squish = lowpass(w * env_exp(n, 0.12), 500) * 0.6 * np.sin(np.linspace(0, 30, n)) ** 2
    return (slap + squish).astype(np.float32)


def drip():
    t = _t(0.12)
    f = 1500 - 900 * (t / t[-1])
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(len(t), 0.03) * 0.5).astype(np.float32)


def bell():
    """Колокольчик почтальона (велосипедный звонок, нестройные обертоны)."""
    t = _t(1.8)
    s = sum(a * np.sin(2 * np.pi * f * t) * env_exp(len(t), dec)
            for f, a, dec in ((2093, 1.0, 0.6), (2960, 0.6, 0.45), (4170, 0.35, 0.3), (5600, 0.2, 0.2)))
    # второй удар
    s2 = np.zeros_like(s)
    o = int(0.14 * SR)
    s2[o:] = s[:-o] * 0.8
    return ((s + s2) * 0.18).astype(np.float32)


def drone(d, base=55.0, rise=0.0):
    t = _t(d)
    f = base * (1 + rise * t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 0.35 * t)
    s = (np.sin(ph) + 0.5 * np.sin(1.5 * ph) + 0.25 * np.sin(2.01 * ph)) * trem
    eerie = np.sin(2 * np.pi * (880 + 6 * np.sin(2 * np.pi * 5 * t)) * t) * 0.04
    fade = np.minimum(1, t / 2.0)
    return ((s * 0.22 + eerie) * fade).astype(np.float32)


def heartbeat(d, bpm=96):
    out = np.zeros(int(d * SR), np.float32)
    beat = _t(0.18)
    thump = (np.sin(2 * np.pi * 52 * beat) * env_exp(len(beat), 0.05)).astype(np.float32)
    per = 60 / bpm
    k = 0.0
    while k < d - 0.4:
        for off, g in ((0, 1.0), (0.22, 0.7)):
            i = int((k + off) * SR)
            out[i:i + len(thump)] += thump[:len(out) - i] * g
        k += per
    return out


def busy_tone():
    """Гудки «нет сети»."""
    out = np.zeros(int(1.6 * SR), np.float32)
    t = _t(0.25)
    tone = (np.sin(2 * np.pi * 425 * t) * 0.25).astype(np.float32)
    for k in range(3):
        i = int(k * 0.5 * SR)
        out[i:i + len(tone)] += tone
    return out


def boom():
    n = int(2.5 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (60 * np.exp(-t / 0.8) + 30) * t) * env_exp(n, 0.7)
    return (s * 0.9 + lowpass(RNG.normal(0, 1, n).astype(np.float32) * env_exp(n, 0.3), 200) * 0.6).astype(np.float32)


def whoosh():
    n = int(0.5 * SR)
    w = RNG.normal(0, 1, n).astype(np.float32)
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return (lowpass(w * e, 1800) * 0.35).astype(np.float32)


def splash():
    n = int(1.2 * SR)
    w = RNG.normal(0, 1, n).astype(np.float32)
    e = np.minimum(1, np.arange(n) / (0.03 * SR)) * env_exp(n, 0.35)
    return (lowpass(w * e, 3500) * 0.8 + highpass(w * env_exp(n, 0.12), 2000) * 0.3).astype(np.float32)


def lamp_out():
    n = int(0.4 * SR)
    w = RNG.normal(0, 1, n).astype(np.float32)
    return (lowpass(w * env_exp(n, 0.08), 900) * 0.6).astype(np.float32)


def wind(d):
    """Зимний ветер: шум с медленно гуляющей громкостью и «свистом»."""
    n = int(d * SR)
    t = np.arange(n) / SR
    w = RNG.normal(0, 1, n).astype(np.float32)
    body = lowpass(w, 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t) * np.sin(2 * np.pi * 0.047 * t + 1))
    whistle = highpass(lowpass(w, 1400), 900) * (0.2 + 0.2 * np.sin(2 * np.pi * 0.07 * t)) * 0.5
    return ((body + whistle) * 0.9).astype(np.float32)


def tape_rip():
    n = int(0.45 * SR)
    w = RNG.normal(0, 1, n).astype(np.float32)
    k = np.arange(n) / n
    crackle = (RNG.random(n) < 0.15).astype(np.float32) * w
    return (highpass(lowpass(w * 0.4 + crackle, 6000), 1200) * np.sin(np.pi * k) * 0.7).astype(np.float32)


def frost():
    """Треск инея на стекле."""
    n = int(1.8 * SR)
    out = np.zeros(n, np.float32)
    for pos in np.sort(RNG.integers(0, n - 600, 140)):
        k = np.arange(400)
        out[pos:pos + 400] += (RNG.normal(0, 1, 400) * np.exp(-k / 40)).astype(np.float32) * RNG.uniform(0.05, 0.3)
    return highpass(out, 2500) * 0.8


def ice_crack():
    """Треск льда: резкий щелчок, «пиу» по льду и низкий гул."""
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    w = RNG.normal(0, 1, n).astype(np.float32)
    snap = highpass(w * np.exp(-t / 0.02), 1500) * 0.9
    f = 2600 * np.exp(-t / 0.12) + 300
    zing = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.25) * 0.35
    rumble = lowpass(w * np.exp(-t / 0.5), 150) * 1.4
    return (snap + zing + rumble).astype(np.float32)


def ice_creak():
    """Скрип льда: низкий тон с дрожанием."""
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    f = 140 + 60 * np.sin(2 * np.pi * 1.3 * t) + 25 * np.sin(2 * np.pi * 17 * t)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) ** 2
    grit = lowpass(RNG.normal(0, 1, n).astype(np.float32), 800) * 0.3
    return ((s * 0.4 + grit * np.sin(np.pi * t / t[-1])) * 0.8).astype(np.float32)


def thud():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (70 * np.exp(-t / 0.15) + 35) * t) * np.exp(-t / 0.18) * 1.2).astype(np.float32)


LIB = {
    "knock": knock, "step": wet_step, "drip": drip, "bell": bell, "busy": busy_tone, "boom": boom,
    "whoosh": whoosh, "splash": splash, "lamp_out": lamp_out, "thunder": thunder,
    "tape": tape_rip, "frost": frost, "crack": ice_crack, "creak": ice_creak, "thud": thud,
}
