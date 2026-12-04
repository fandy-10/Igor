"""
Все звуки мультика синтезируются здесь (numpy/scipy): пуки разных калибров,
шмыганье носом, подушка, «бойнг», тиканье, сверчки, храп и музыка-шкатулка,
которая постепенно «теплеет» вместе со шкалой любви.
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


def _filt(x: np.ndarray, kind: str, f, order: int = 2) -> np.ndarray:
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


def _norm(x: np.ndarray, peak: float) -> np.ndarray:
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * (peak / m) if m > 1e-9 else x


def _fade(x: np.ndarray, a: float = 0.005, r: float = 0.02) -> np.ndarray:
    x = x.copy()
    na, nr = min(len(x), _n(a)), min(len(x), _n(r))
    x[:na] *= np.linspace(0, 1, na)
    x[len(x) - nr:] *= np.linspace(1, 0, nr)
    return x


def _smooth_noise(rng, n: int, rate: float) -> np.ndarray:
    """Плавный случайный сигнал ~N(0,1) с характерной частотой rate (Гц)."""
    k = max(2, int(n / SR * rate) + 2)
    pts = rng.standard_normal(k)
    return np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)


# --------------------------------------------------------------------------- #
# Пуки
# --------------------------------------------------------------------------- #
FART_PRESETS = {
    #           длит. f0 начало/конец  дрожь  трепет  шум   яркость  гул  разрывы
    "classic": dict(dur=1.05, f0=(105, 72), jit=0.16, flut=17, noise=0.22, bright=1100, rumble=0.0, gaps=0.0),
    "big":     dict(dur=1.55, f0=(88, 52), jit=0.22, flut=12, noise=0.30, bright=900, rumble=0.8, gaps=0.0),
    "slow":    dict(dur=2.9, f0=(70, 60), jit=0.10, flut=5, noise=1.0, bright=2600, rumble=0.0, gaps=0.0, buzz=0.18),
    "squeak":  dict(dur=0.42, f0=(290, 360), jit=0.08, flut=30, noise=0.10, bright=3200, rumble=0.0, gaps=0.0),
    "long":    dict(dur=2.5, f0=(135, 62), jit=0.20, flut=14, noise=0.22, bright=1300, rumble=0.3, gaps=0.35),
    "epic":    dict(dur=3.1, f0=(95, 40), jit=0.28, flut=9, noise=0.35, bright=800, rumble=1.0, gaps=0.15),
}


def fart(kind: str = "classic", seed: int = 1) -> np.ndarray:
    p = dict(FART_PRESETS[kind])
    rng = np.random.default_rng(seed)
    n = _n(p["dur"])
    t = np.arange(n) / SR
    u = t / p["dur"]
    # основной тон: сползает вниз, «дрожит» (губы-клапан)
    f0 = p["f0"][0] + (p["f0"][1] - p["f0"][0]) * u ** 0.8
    f0 = f0 * (1 + p["jit"] * _smooth_noise(rng, n, 9))
    f0 = np.clip(f0, 25, 900)
    phase = np.cumsum(2 * math.pi * f0 / SR)
    buzz = np.maximum(0.0, np.sin(phase)) ** 5           # узкие импульсы = «вибрация»
    buzz -= lowpass(buzz, 20)                             # убираем постоянную составляющую
    # трепет амплитуды
    am = 0.62 + 0.38 * np.sin(2 * math.pi * p["flut"] * t + 2.0 * _smooth_noise(rng, n, 3))
    am *= 0.75 + 0.25 * _smooth_noise(rng, n, 6)
    # разрывы (тррр-у-у-у)
    if p["gaps"] > 0:
        g = _smooth_noise(rng, n, 7)
        am *= np.clip((g + 1.3 - 2.6 * p["gaps"]) * 3, 0.05, 1)
    noise = bandpass(rng.standard_normal(n), 180, 1400) * p["noise"]
    if kind == "slow":                                     # тихий шипящий «пфффф»
        noise = bandpass(rng.standard_normal(n), 900, 5200)
        noise *= 0.6 + 0.4 * _smooth_noise(rng, n, 4)
    sig = buzz * p.get("buzz", 1.0) + noise
    sig = lowpass(sig * am, p["bright"], 2)
    sig += 0.8 * bandpass(sig, 130, 320)                  # «корпус»
    if p["rumble"] > 0:                                   # басовый гул для больших
        rum = lowpass(rng.standard_normal(n), 90, 2) * 6 + 0.5 * np.sin(2 * math.pi * 46 * t)
        sig += p["rumble"] * rum * np.exp(-u * 1.5) * 0.6
    if kind == "epic":                                    # финальный «пик»
        tail = fart("squeak", seed + 7) * 0.5
        sig = np.concatenate([sig, np.zeros(_n(0.12)), tail])
        n = len(sig)
        u = np.arange(n) / n
    # огибающая
    env = np.minimum(1, np.arange(n) / _n(0.025)) * np.minimum(1, (n - np.arange(n)) / _n(0.18))
    env *= 1 - 0.35 * u
    return _norm(sig * env, 0.9)


# --------------------------------------------------------------------------- #
# Прочие эффекты
# --------------------------------------------------------------------------- #
def sniff(seed: int = 3, long: bool = False) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if long:      # глубокий кайфующий вдох
        d = 1.6
        t = _t(d)
        x = bandpass(rng.standard_normal(len(t)), 700, 4500)
        env = np.sin(np.pi * np.minimum(1, t / d)) ** 0.7 * (0.5 + 0.5 * t / d)
        x = x * env + 0.35 * highpass(x, 2500) * env
        return _norm(_fade(x, 0.05, 0.2), 0.45)
    parts = []
    for k in range(3):    # три коротких «шмыг»
        d = 0.16
        t = _t(d)
        x = bandpass(rng.standard_normal(len(t)), 1200, 6000)
        env = np.sin(np.pi * t / d) ** 2
        parts += [x * env, np.zeros(_n(0.07))]
    return _norm(np.concatenate(parts), 0.45)


def whoosh(seed: int = 4, d: float = 0.55) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = _t(d)
    x = rng.standard_normal(len(t))
    lo = bandpass(x, 200, 900)
    hi = bandpass(x, 900, 3500)
    k = t / d
    env = np.sin(np.pi * k) ** 2
    y = (lo * (1 - k) + hi * k) * env
    return _norm(y, 0.5)


def thump(seed: int = 5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = _t(0.35)
    body = np.sin(2 * math.pi * (70 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14)
    hit = lowpass(rng.standard_normal(len(t)), 900) * np.exp(-t * 35) * 3
    return _norm(body + hit, 0.85)


def boing() -> np.ndarray:
    t = _t(0.7)
    f = 260 * (1 + 0.35 * np.sin(2 * math.pi * 11 * t) * np.exp(-t * 4)) * (1 + 0.4 * t)
    x = np.sin(np.cumsum(2 * math.pi * f / SR)) * np.exp(-t * 5)
    return _norm(_fade(x, 0.003, 0.05), 0.5)


def pop() -> np.ndarray:
    t = _t(0.09)
    f = 500 + 1400 * t / 0.09
    x = np.sin(np.cumsum(2 * math.pi * f / SR)) * np.exp(-t * 30)
    return _norm(_fade(x, 0.001, 0.01), 0.6)


def bell(freq: float, d: float = 1.2, decay: float = 3.0) -> np.ndarray:
    t = _t(d)
    x = (np.sin(2 * math.pi * freq * t) + 0.35 * np.sin(2 * math.pi * freq * 2.0 * t) * np.exp(-t * 3)
         + 0.12 * np.sin(2 * math.pi * freq * 3.01 * t) * np.exp(-t * 6))
    return _fade(x * np.exp(-t * decay), 0.002, 0.05)


def sparkle() -> np.ndarray:
    out = np.zeros(_n(1.6))
    for i, m in enumerate([84, 88, 91, 96, 100]):
        b = bell(midi(m), 1.0, 5) * 0.6
        s = _n(0.07 * i)
        out[s:s + len(b)] += b[: len(out) - s]
    return _norm(out, 0.4)


def love_chord() -> np.ndarray:
    out = np.zeros(_n(3.0))
    for i, m in enumerate([65, 69, 72, 77, 81, 84]):
        b = bell(midi(m), 2.6, 1.6)
        s = _n(0.09 * i)
        out[s:s + len(b)] += b[: len(out) - s]
    return _norm(out, 0.45)


def ding() -> np.ndarray:
    return _norm(bell(midi(88), 1.2, 4) + 0.5 * bell(midi(95), 1.2, 5), 0.45)


def sting() -> np.ndarray:
    """«Дун-дун-дуун»: что-то пошло не так."""
    out = np.zeros(_n(2.4))
    for i, (m, d) in enumerate([(52, 0.35), (51, 0.35), (47, 1.5)]):
        t = _t(d + 0.4)
        f = midi(m)
        x = sum((0.6 ** k) * np.sin(2 * math.pi * f * (k + 1) * t) for k in range(5)) * np.exp(-t * 2.2)
        s = _n(0.38 * i)
        out[s:s + len(x)] += _fade(x)[: len(out) - s]
    return _norm(lowpass(out, 2500), 0.45)


def tick() -> np.ndarray:
    t = _t(0.04)
    x = np.sin(2 * math.pi * 2200 * t) * np.exp(-t * 180)
    return _norm(x, 0.35)


def ticks(d: float = 1.8, rate: float = 4.0) -> np.ndarray:
    out = np.zeros(_n(d))
    tk = tick()
    for i in range(int(d * rate)):
        s = _n(i / rate)
        out[s:s + len(tk)] += tk[: len(out) - s] * (0.7 if i % 2 else 1.0)
    return out


def sneak() -> np.ndarray:
    """Крадущиеся «на цыпочках» щипки."""
    out = np.zeros(_n(1.4))
    for i, m in enumerate([55, 58, 55, 58, 62, 58]):
        t = _t(0.18)
        x = np.sin(2 * math.pi * midi(m) * t) * np.exp(-t * 28)
        s = _n(0.2 * i)
        out[s:s + len(x)] += x[: len(out) - s]
    return _norm(out, 0.4)


def gulp() -> np.ndarray:
    t = _t(0.25)
    f = 300 - 200 * t / 0.25
    x = np.sin(np.cumsum(2 * math.pi * f / SR)) * np.sin(np.pi * t / 0.25)
    return _norm(lowpass(x, 1200), 0.5)


def snore(d: float, seed: int = 9) -> np.ndarray:
    """Мужской храп: цикл ~3.4 с (вдох-хрр, выдох-фью)."""
    rng = np.random.default_rng(seed)
    n = _n(d)
    t = np.arange(n) / SR
    cyc = (t % 3.4) / 3.4
    inh = np.clip(np.sin(np.pi * np.clip(cyc / 0.45, 0, 1)), 0, 1)
    exh = np.clip(np.sin(np.pi * np.clip((cyc - 0.55) / 0.35, 0, 1)), 0, 1) * (cyc > 0.55)
    rasp_f = 38 + 8 * _smooth_noise(rng, n, 2)
    rasp = np.maximum(0, np.sin(np.cumsum(2 * math.pi * rasp_f / SR))) ** 4
    x = lowpass(rasp * 1.5 + 0.4 * rng.standard_normal(n), 700) * inh
    x += 0.25 * bandpass(rng.standard_normal(n), 1500, 5000) * exh
    return _norm(x, 0.35)


def crickets(d: float, seed: int = 11) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros(_n(d))
    tt = 0.3
    while tt < d:
        f = rng.choice([4200, 4600, 3900])
        cd = 0.12
        t = _t(cd)
        x = np.sin(2 * math.pi * f * t) * (0.5 + 0.5 * np.sin(2 * math.pi * 55 * t)) * np.sin(np.pi * t / cd)
        s = _n(tt)
        amp = 0.3 + 0.7 * rng.random()
        out[s:s + len(x)] += x[: len(out) - s] * amp
        tt += rng.uniform(0.35, 1.3)
    room = lowpass(rng.standard_normal(len(out)), 200) * 0.6
    return _norm(out * 0.5 + room * 0.2, 0.3)


def smack(d: float = 2.0, seed: int = 21) -> np.ndarray:
    """Причмокивание: влажные «чмок» губами в такт рту (~2.7 раза в секунду) и довольное «м-м»."""
    rng = np.random.default_rng(seed)
    out = np.zeros(_n(d))
    rate = 8.5 / math.pi
    i = 0
    while True:
        st = (i + 0.5) / rate + 0.03 * rng.standard_normal()
        if st > d - 0.1:
            break
        t = _t(0.07)
        click = bandpass(rng.standard_normal(len(t)), 900, 5200) * np.exp(-t * 90)
        f = 700 + 900 * rng.random()
        tone = np.sin(2 * math.pi * f * t * (1 + 2.5 * t)) * np.exp(-t * 70) * 0.6
        wet = bandpass(rng.standard_normal(len(t)), 2500, 9000) * np.exp(-((t - 0.02) / 0.012) ** 2) * 0.5
        x = click + tone + wet
        s = _n(max(0.0, st))
        out[s:s + len(x)] += x[: len(out) - s] * (0.8 + 0.4 * rng.random())
        i += 1
    t = _t(d)
    hum = sum((0.5 ** k) * np.sin(2 * math.pi * 185 * (k + 1) * t) for k in range(4))
    hum = lowpass(hum, 500) * (0.5 + 0.5 * np.sin(2 * math.pi * 0.7 * t)) * np.sin(np.pi * t / d) * 0.18
    return _norm(_fade(out + hum, 0.01, 0.1), 0.5)


def slurp(seed: int = 22) -> np.ndarray:
    rng = np.random.default_rng(seed)
    d = 0.55
    t = _t(d)
    x = rng.standard_normal(len(t))
    lo, hi = bandpass(x, 600, 1500), bandpass(x, 1500, 4200)
    k = t / d
    gurgle = 0.6 + 0.4 * np.sin(2 * math.pi * 28 * t)
    y = (lo * (1 - k) + hi * k) * np.sin(np.pi * k) ** 1.5 * gurgle
    return _norm(y, 0.35)


def plip() -> np.ndarray:
    """Капля слюны."""
    t = _t(0.12)
    f = 500 + 1600 * (t / 0.12) ** 0.6
    x = np.sin(np.cumsum(2 * math.pi * f / SR)) * np.exp(-t * 40)
    return _norm(_fade(x, 0.002, 0.02), 0.4)


def creak(seed: int = 23, d: float = 0.6) -> np.ndarray:
    """Скрип кровати: «stick-slip» щелчки с плавающей частотой."""
    rng = np.random.default_rng(seed)
    t = _t(d)
    f = 45 + 30 * np.sin(np.pi * t / d) + 6 * _smooth_noise(rng, len(t), 6)
    ph = np.cumsum(f / SR)
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    ring = np.exp(-np.arange(int(0.012 * SR)) / (0.002 * SR))
    x = np.convolve(pulses, ring)[: len(t)]
    x = bandpass(x, 400, 2600) + 0.3 * bandpass(x, 2600, 5000)
    return _norm(_fade(x * np.sin(np.pi * t / d) ** 0.5, 0.01, 0.08), 0.4)


def tiptoe(seed: int = 24) -> np.ndarray:
    """Тихий шажок на цыпочках."""
    rng = np.random.default_rng(seed)
    t = _t(0.06)
    x = lowpass(rng.standard_normal(len(t)), 1800) * np.exp(-t * 90)
    x += 0.3 * np.sin(2 * math.pi * (820 + 120 * rng.random()) * t) * np.exp(-t * 120)
    return _norm(x, 0.3)


def thud(seed: int = 25) -> np.ndarray:
    """Тело падает на пол."""
    rng = np.random.default_rng(seed)
    t = _t(0.5)
    body = np.sin(2 * math.pi * (55 + 40 * np.exp(-t * 20)) * t) * np.exp(-t * 9)
    noise = lowpass(rng.standard_normal(len(t)), 600) * np.exp(-t * 18) * 1.5
    return _norm(body + noise, 0.9)


def midi(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


# --------------------------------------------------------------------------- #
# Музыка: шкатулка + тёплый пэд, который растёт вместе с любовью
# --------------------------------------------------------------------------- #
# Колыбельная в фа мажоре, 3/4. (нота, длительность в долях); 0 = пауза
MELODY = [
    (69, 1), (72, 1), (69, 1), (67, 2), (65, 1),
    (69, 1), (72, 1), (77, 1), (76, 3),
    (74, 1), (72, 1), (70, 1), (69, 2), (67, 1),
    (65, 1), (69, 1), (67, 1), (65, 3),
]
CHORDS = [  # по такту
    (53, 57, 60), (48, 52, 55), (53, 57, 60), (48, 52, 55),
    (46, 50, 53), (53, 57, 60), (48, 52, 55), (53, 57, 60),
]


def music(total: float, love) -> np.ndarray:
    """love(t) -> 0..1: чем больше, тем громче тёплый пэд и тем выше октава шкатулки."""
    bpm = 84.0
    beat = 60.0 / bpm
    n = _n(total)
    box = np.zeros(n)
    pad = np.zeros(n)
    bass = np.zeros(n)
    loop = sum(d for _, d in MELODY) * beat
    t0 = 0.0
    while t0 < total:
        tb = t0
        for m, d in MELODY:
            if tb >= total:
                break
            b = bell(midi(m + 12), 1.4, 2.6) * 0.5
            s = _n(tb)
            box[s:s + len(b)] += b[: n - s]
            tb += d * beat
        for i, ch in enumerate(CHORDS):
            tc = t0 + i * 3 * beat
            if tc >= total:
                break
            s = _n(tc)
            dur = 3 * beat + 0.4
            t = _t(dur)
            env = np.minimum(1, t / 0.5) * np.minimum(1, (dur - t) / 0.4)
            chord = sum(np.sin(2 * math.pi * midi(m + 12) * t + k) + 0.5 * np.sin(2 * math.pi * midi(m + 12) * 1.004 * t)
                        for k, m in enumerate(ch)) * env
            pad[s:s + len(chord)] += chord[: n - s]
            bt = _t(1.2)
            bn = np.sin(2 * math.pi * midi(ch[0] - 12) * bt) * np.exp(-bt * 3)
            bass[s:s + len(bn)] += bn[: n - s]
        t0 += loop
    pad = lowpass(pad, 1800)
    tt = np.arange(n) / SR
    lv = np.interp(tt, np.linspace(0, total, 400), [love(x) for x in np.linspace(0, total, 400)])
    mix = box * (0.55 + 0.25 * lv) + pad * (0.04 + 0.30 * lv ** 1.5) + bass * 0.35
    return _norm(mix, 0.5)


SFX = {
    "sniff": lambda: sniff(3),
    "inhale_long": lambda: sniff(5, long=True),
    "whoosh": whoosh,
    "thump": thump,
    "boing": boing,
    "pop": pop,
    "sparkle": sparkle,
    "love": love_chord,
    "ding": ding,
    "sting": sting,
    "tick": tick,
    "ticks": ticks,
    "sneak": sneak,
    "gulp": gulp,
    "smack": smack,
    "slurp": slurp,
    "plip": plip,
    "creak": creak,
    "tiptoe": tiptoe,
    "thud": thud,
}
