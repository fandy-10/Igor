"""Звуковой дизайн (раздел 8 скилла), синтез на numpy: дрон, «воздух», удары, райзеры,
сердцебиение, тиканье часов, звуки интерфейса, монитор и плоская линия."""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

SR = 48000


def _t(n):
    return np.arange(n, dtype=np.float32) / SR


def _fft_filter(x, lo=None, hi=None):
    """Полосовой фильтр через FFT (мягкие края)."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi:
        g *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, n).astype(np.float32)


class Mixer:
    def __init__(self, dur: float):
        self.n = int(dur * SR) + SR
        self.L = np.zeros(self.n, np.float32)
        self.R = np.zeros(self.n, np.float32)
        self.rng = np.random.default_rng(11)

    def add(self, sig, t0, gain=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= self.n or len(sig) == 0:
            return
        if i < 0:
            sig = sig[-i:]
            i = 0
        j = min(self.n, i + len(sig))
        s = sig[: j - i] * gain
        self.L[i:j] += s * math.sqrt(0.5 * (1 - pan))
        self.R[i:j] += s * math.sqrt(0.5 * (1 + pan))

    # ---------------- источники ----------------
    def drone(self, dur, level_fn):
        n = int(dur * SR)
        t = _t(n)
        lvl = np.array([level_fn(x) for x in np.arange(0, dur, 0.05)], np.float32)
        lvl = np.interp(t, np.arange(len(lvl)) * 0.05, lvl).astype(np.float32)
        sig = (0.55 * np.sin(2 * np.pi * 43 * t + 0.6 * np.sin(2 * np.pi * 0.07 * t))
               + 0.35 * np.sin(2 * np.pi * 55.2 * t)
               + 0.22 * np.sin(2 * np.pi * 86.3 * t + np.sin(2 * np.pi * 0.11 * t))
               + 0.10 * np.sin(2 * np.pi * 129.7 * t))
        sig *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.13 * t)
        air = _fft_filter(self.rng.normal(0, 1, n).astype(np.float32), 2500, 9000) * 0.06
        self.add(sig * lvl, 0, 0.32, -0.1)
        self.add(sig * lvl, 0, 0.32, 0.1)
        self.add(air * (0.4 + lvl), 0, 0.5, 0.3)

    def hit(self, t0, gain=1.0):
        n = int(1.2 * SR)
        t = _t(n)
        f = 38 + 80 * np.exp(-t * 9)
        ph = 2 * np.pi * np.cumsum(f) / SR
        sig = np.sin(ph) * np.exp(-t * 3.2)
        click = self.rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 90) * 0.5
        self.add(sig + _fft_filter(click, 200, 4000), t0, 0.9 * gain)

    def riser(self, t_end, dur=1.6, gain=1.0):
        n = int(dur * SR)
        t = _t(n)
        env = (t / dur) ** 2.2
        noise = self.rng.normal(0, 1, n).astype(np.float32)
        noise = _fft_filter(noise, 400, 6000)
        f = 200 + 900 * (t / dur) ** 2
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
        self.add((noise * 0.35 + tone) * env, t_end - dur, 0.5 * gain)

    def whoosh(self, t0, gain=1.0):
        n = int(0.5 * SR)
        t = _t(n)
        env = np.sin(np.pi * np.clip(t / 0.5, 0, 1)) ** 2
        noise = _fft_filter(self.rng.normal(0, 1, n).astype(np.float32), 600, 5000)
        self.add(noise * env * 0.35, t0 - 0.1, gain, -0.3)
        self.add(noise * env * 0.35, t0 - 0.05, gain, 0.3)

    def heartbeat(self, t0, gain=1.0):
        n = int(0.35 * SR)
        t = _t(n)
        beat = np.sin(2 * np.pi * 52 * t) * np.exp(-t * 22) + 0.4 * np.sin(2 * np.pi * 95 * t) * np.exp(-t * 35)
        self.add(beat, t0, 0.9 * gain)
        self.add(beat * 0.7, t0 + 0.14, 0.9 * gain)

    def tick(self, t0, gain=1.0, tock=False):
        n = int(0.06 * SR)
        t = _t(n)
        f = 2600 if not tock else 1900
        sig = np.sin(2 * np.pi * f * t) * np.exp(-t * 160) + self.rng.normal(0, 1, n) * np.exp(-t * 400) * 0.4
        self.add(sig.astype(np.float32), t0, 0.22 * gain, 0.2 if tock else -0.2)

    def blip(self, t0, gain=1.0, f=1250):
        n = int(0.08 * SR)
        t = _t(n)
        sig = np.sin(2 * np.pi * f * t) * np.minimum(1, t * 400) * np.exp(-t * 40)
        self.add(sig.astype(np.float32), t0, 0.09 * gain)

    def typing(self, t0, dur, gain=1.0):
        k = 0.0
        while k < dur:
            n = int(0.02 * SR)
            t = _t(n)
            sig = self.rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 300)
            self.add(_fft_filter(sig, 1500, 7000), t0 + k, 0.06 * gain, float(self.rng.uniform(-0.4, 0.4)))
            k += float(self.rng.uniform(0.05, 0.09))

    def buzz(self, t0, dur=0.35, gain=1.0):
        n = int(dur * SR)
        t = _t(n)
        sig = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.3 * np.exp(-t * 4)
        self.add(_fft_filter(sig.astype(np.float32), 80, 2000), t0, 0.12 * gain)

    def glitch(self, t0, dur=0.18, gain=1.0):
        n = int(dur * SR)
        sig = self.rng.normal(0, 1, n).astype(np.float32)
        sig = np.repeat(sig[::40], 40)[:n] * 0.5
        self.add(sig, t0, 0.18 * gain)

    def monitor_beep(self, t0, gain=1.0, dur=0.12):
        n = int(dur * SR)
        t = _t(n)
        sig = np.sin(2 * np.pi * 980 * t) * np.minimum(1, t * 300) * np.minimum(1, (dur - t) * 300)
        self.add(sig.astype(np.float32), t0, 0.12 * gain)

    def flatline(self, t0, dur=2.2, gain=1.0):
        n = int(dur * SR)
        t = _t(n)
        env = np.minimum(1, t * 200) * np.clip((dur - t) / 0.6, 0, 1)
        sig = np.sin(2 * np.pi * 980 * t) * env
        self.add(sig.astype(np.float32), t0, 0.13 * gain)

    def whisper_pad(self, t0, dur, gain=1.0):
        """Тревожные «шёпоты» в галлюцинациях: модулированный шум в средних частотах."""
        n = int(dur * SR)
        t = _t(n)
        noise = _fft_filter(self.rng.normal(0, 1, n).astype(np.float32), 900, 3500)
        mod = 0.5 + 0.5 * np.sin(2 * np.pi * (3 + 2 * np.sin(2 * np.pi * 0.3 * t)) * t)
        env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
        self.add(noise * mod * env * 0.3, t0, gain, float(self.rng.uniform(-0.6, 0.6)))

    # ---------------- сведение ----------------
    def mix_voice(self, voice: np.ndarray, t0=0.0, gain=1.0):
        """Голос по центру + приглушение подложки под речью (дакинг)."""
        v = voice.astype(np.float32)
        peak = float(np.max(np.abs(v))) or 1.0
        v = v / peak * 0.89 * gain
        env = np.abs(v)
        k = int(0.08 * SR)
        cs = np.concatenate([[0.0], np.cumsum(env, dtype=np.float64)])
        idx = np.arange(len(env))
        lo, hi = np.clip(idx - k // 2, 0, len(env)), np.clip(idx + k // 2, 0, len(env))
        env = ((cs[hi] - cs[lo]) / np.maximum(1, hi - lo)).astype(np.float32)
        env = np.clip(env / (env.max() or 1) * 3, 0, 1)
        duck = np.ones(self.n, np.float32)
        i = int(t0 * SR)
        j = min(self.n, i + len(env))
        duck[i:j] = 1 - 0.45 * env[: j - i]
        self.L *= duck
        self.R *= duck
        self.add(v, t0, 1.0 * math.sqrt(2), 0.0)

    def write(self, path: Path, dur: float):
        n = int(dur * SR)
        st = np.stack([self.L[:n], self.R[:n]], axis=1)
        peak = float(np.max(np.abs(st))) or 1.0
        if peak > 0.97:
            st = st / peak * 0.97
        pcm = (st * 32767).astype(np.int16)
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
