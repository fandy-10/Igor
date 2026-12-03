"""
Тайминг серии 2: старты реплик (глобальное время, с), огибающие голоса для липсинка, слова для субтитров.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
VOICE_DIR = HERE.parent / "voice" / "lastlight02"
FPS = 30
SR = 48000

# id реплики -> (старт, говорящий)
LINES = {
    "01": (0.60, "N"),
    "02": (9.00, "N"),
    "03": (15.00, "N"),
    "04": (21.40, "N"),
    "05": (26.00, "G"),
    "06": (29.20, "F"),
    "07": (35.20, "N"),
    "08": (39.80, "G"),
    "09": (43.60, "N"),
    "10": (53.60, "N"),
    "11": (59.80, "N"),
    "12": (66.40, "N"),
    "13": (71.80, "M"),
    "14": (75.20, "N"),
}
DURATION = 90.0

_AUDIO = {}


def load_line(lid):
    if lid in _AUDIO:
        return _AUDIO[lid]
    path = VOICE_DIR / f"{lid}.mp3"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    _AUDIO[lid] = a
    return a


_ENV = {}


def envelope(lid):
    """Огибающая громкости по кадрам (0..1) — для движения рта/решётки маски."""
    if lid in _ENV:
        return _ENV[lid]
    a = load_line(lid)
    hop = SR // FPS
    n = len(a) // hop + 1
    env = np.zeros(n, np.float32)
    for i in range(n):
        seg = a[i * hop:(i + 1) * hop]
        if len(seg):
            env[i] = np.sqrt(np.mean(seg * seg))
    if env.max() > 0:
        env = env / np.percentile(env[env > 0], 95)
    env = np.clip(env, 0, 1.2)
    # сглаживание
    k = np.array([0.25, 0.5, 0.25], np.float32)
    env = np.convolve(env, k, mode="same")
    _ENV[lid] = env
    return env


def speak(lid, T):
    """Открытость рта для реплики lid в момент T (глобальное время)."""
    t0 = LINES[lid][0]
    env = envelope(lid)
    i = int((T - t0) * FPS)
    if i < 0 or i >= len(env):
        return 0.0
    return float(env[i])


def words():
    data = json.loads((HERE / "ep02_words.json").read_text(encoding="utf-8"))
    out = []
    for lid, ws in data.items():
        t0, who = LINES[lid]
        for w, a, b in ws:
            out.append((t0 + a, t0 + b, w, who))
    out.sort()
    return out
