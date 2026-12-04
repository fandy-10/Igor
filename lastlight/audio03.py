"""
Звук части 3 «Мама»: те же синтезаторы, что в части 1 (audio.py), новая партитура.

  python lastlight/audio02.py   ->  output/lastlight_ep03_audio.wav
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from audio import (LULLABY, LULLABY_CHORDS, SR, boom, bp, breath, choir, church_bell, crackle, creak, crunch,  # noqa: E402
                   env_ad, env_asr, fm_bell, glass_clink, heartbeat, hp, keys_jingle, lp, make_ir, murmur, music_box,
                   noise, note_freq, pad, pink, place, reverb, riser, tvec, whispers, whoosh, wind_bed, write_wav)
from timeline03 import DURATION, LINES, load_line  # noqa: E402

N = int(DURATION * SR) + SR


def thud(gain=1.0, seed=0, f0=70, dur=0.5):
    """Глухой удар по дереву (стук в дверь, люк)."""
    t = tvec(dur)
    f = f0 + 60 * np.exp(-t * 40)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)
    knock = bp(noise(len(t), seed), 300, 2200) * np.exp(-t * 60) * 0.8
    return (s + knock) * gain


def drip(seed=0, gain=1.0):
    r = np.random.default_rng(seed)
    f = r.uniform(900, 1700)
    t = tvec(0.5)
    sweep = f * (1 + 0.6 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(sweep) / SR) * np.exp(-t * 18) * gain


def ext_gain_curve():
    pts = [(0, 0.9), (24.0, 0.9), (24.1, 0.55), (33.4, 0.55), (33.5, 0.35), (42.4, 0.35), (42.5, 0.8), (49.6, 0.8),
           (49.7, 1.1), (62.6, 1.0), (68.6, 0.8), (76.4, 1.0), (80.2, 0.7), (88.4, 0.6), (94.5, 0.0)]
    t = np.arange(N) / SR
    xs, ys = zip(*pts)
    return np.interp(t, xs, ys)


def voice_track():
    out = np.zeros((N, 2))
    ir_room = make_ir(1.2, 0.9, seed=21, bright=5000)
    ir_big = make_ir(2.6, 2.0, seed=22, bright=4500)
    ir_ghost = make_ir(4.0, 3.2, seed=23, bright=3500)
    for lid, (t0, who) in LINES.items():
        a = load_line(lid).astype(np.float64)
        a = hp(a, 85)
        gain, ir, wet = 1.0, ir_room, 0.1
        if who == "G":
            d = int(0.0042 * SR)
            den = np.zeros(d + 1)
            den[0] = 1
            den[d] = -0.55
            y = lfilter([1.0], den, a)
            a = 0.55 * a + 0.45 * y / 2.2
            a = a + 0.4 * bp(a, 900, 2600)
            gain, ir, wet = 1.05, ir_big, 0.22
        elif who == "F":
            gain = 1.1
        elif who == "M":
            # голос из-за грани: хорус из задержанных копий и длинный холодный хвост
            a = hp(a, 140)
            ch = np.zeros(len(a) + 4000)
            ch[:len(a)] += a
            for dly, g in ((0.023, 0.25), (0.037, 0.18), (0.051, 0.12)):
                k = int(dly * SR)
                ch[k:k + len(a)] += a * g
            a = ch
            # лицом к лицу: призрачный хорус мягче, чем в части 2; в воспоминании — дальше и холоднее
            far = lid == "07"
            gain, ir, wet = 1.12, ir_ghost if far else ir_big, 0.34 if far else 0.2
        rms = np.sqrt(np.convolve(a * a, np.ones(480) / 480, "same")) + 1e-6
        a = a * np.minimum(1, (0.12 / rms) ** 0.35)
        a = a / (np.max(np.abs(a)) + 1e-9) * 0.7 * gain
        st = reverb(np.stack([a, a], -1), ir, wet)
        place(out, st, t0)
    env = np.abs(out[:, 0])
    k = int(0.15 * SR)
    env = np.convolve(env, np.ones(k) / k, "same")
    env = env / (env.max() + 1e-9)
    return out, np.clip(env * 3, 0, 1)


def build():
    music = np.zeros((N, 2))
    sfx = np.zeros((N, 2))
    amb = np.zeros((N, 2))
    r = np.random.default_rng(9)

    wb = wind_bed(DURATION + 1, seed=15)
    g = ext_gain_curve()[: len(wb)]
    amb[: len(wb)] += wb * g[:, None] * 0.22

    # 1-3. мама: колыбельная издалека, тёплый аккорд, глаза светятся
    place(music, pad(["D3", "F#3", "A3"], 6.0, gain=0.3, cutoff=1200, attack=1.5, release=2.0), 0.0)
    music_box(0.6, music, tempo=54, gain=0.28, notes=LULLABY[:8], chords=[])
    place(music, choir(["D4", "A4"], 5.0, vowel="a", gain=0.18, attack=2.0, release=2.0), 1.0)
    for k in range(4):
        place(sfx, crunch(seed=600 + k, gain=0.3), 4.9 + k * 0.45, 1.0, -0.3)
    place(sfx, breath(0.7, 0.3, seed=601, shaky=0.9), 6.3, 1.0)
    place(music, pad(["B2", "D3", "F#3"], 4.5, gain=0.28, cutoff=900, attack=1.0, release=1.5), 6.0)
    for j, nm in enumerate(["F#5", "A5", "D6"]):
        place(music, fm_bell(note_freq(nm), 4.0, ratio=2.0, index=0.4, decay=2.0, gain=0.13), 10.6 + j * 0.12, 1.0,
              -0.3 + 0.3 * j)
    place(sfx, hp(crackle(3.0, density=8, seed=602, gain=0.05), 3000), 9.0, 1.0)

    # 4-5. «Мы не мёртвые»: низкий хор Погасших вокруг
    place(music, choir(["D3", "A3"], 12.0, vowel="u", gain=0.38, attack=3.0, release=2.0), 12.2)
    place(music, pad(["D2", "A2"], 12.0, gain=0.3, cutoff=400, attack=2.0, release=2.0), 12.2)
    place(sfx, whispers(4.0, n=20, seed=610, gain=0.05), 19.4, 1.0)
    place(sfx, boom(0.35, 2.0), 22.9, 1.0)
    for k in range(4):
        place(sfx, heartbeat(0.7, seed=611 + k), 21.0 + k * 0.75, 0.3)

    # 6. ворот распахнут: шорох ткани, иней хрустит под пальцами
    place(sfx, whoosh(0.7, 0.35, 150, 900, seed=620), 24.4, 1.0, -0.2)
    place(sfx, whoosh(0.6, 0.3, 180, 1000, seed=621), 24.6, 1.0, 0.2)
    frost = hp(crackle(2.2, density=70, seed=622, gain=0.12), 4000) * env_asr(int(2.2 * SR), 0.2, 0.6)
    place(sfx, frost, 26.0, 1.0, 0.0)
    place(music, pad(["D3", "Eb3", "A3"], 6.5, gain=0.3, cutoff=700, attack=1.0, release=1.5), 24.0)
    place(music, fm_bell(note_freq("Eb5"), 3.0, ratio=1.41, index=1.2, decay=1.5, gain=0.12), 27.6, 1.0)

    # 7. ряд Погасших: хор шире
    place(music, choir(["D3", "F3", "Ab3"], 4.0, vowel="u", gain=0.45, attack=1.0, release=1.5), 30.0)
    for k in range(10):
        place(sfx, crunch(seed=630 + k, gain=0.12), 30.3 + k * 0.3, 1.0, r.uniform(-0.8, 0.8))

    # 8. воспоминание: глухо, щипцы, сердце останавливается, ворота
    mem = np.zeros((int(9.2 * SR), 2))
    for k in range(int(2.9 / 0.62) + 1):
        place(mem, heartbeat(0.9, seed=640 + k), 0.2 + k * 0.62, 0.55)
    place(mem, fm_bell(2600, 0.6, ratio=1.41, index=1.5, decay=0.2, gain=0.35), 0.6, 1.0, 0.3)
    place(mem, fm_bell(2400, 0.6, ratio=1.41, index=1.5, decay=0.2, gain=0.4), 2.75, 1.0, 0.0)
    place(mem, riser(2.0, 0.3, 200, 2000, seed=641), 0.9, 1.0)
    place(mem, whoosh(0.5, 0.7, 400, 4000, seed=642), 2.9, 1.0)
    place(mem, fm_bell(note_freq("D6"), 2.5, ratio=2.0, index=0.6, decay=1.2, gain=0.25), 2.9, 1.0)
    place(mem, crackle(1.5, density=40, seed=643, gain=0.12) * np.linspace(1, 0, int(1.5 * SR)), 2.9, 1.0)
    for k in range(10):
        place(mem, crunch(seed=644 + k, gain=0.3, heavy=True), 4.5 + k * 0.4, 1.0, 0.3)
    place(mem, creak(1.8, 0.6, seed=645), 5.9, 1.0)
    place(mem, boom(0.8, 3.0), 8.15, 1.0)
    place(mem, thud(0.8, seed=646, f0=55, dur=0.8), 8.15, 1.0)
    for ch in range(2):
        mem[:, ch] = lp(mem[:, ch], 2600)
    mem = reverb(mem, make_ir(3.2, 2.6, seed=647, bright=3000), 0.45)
    place(sfx, mem, 33.4, 1.0)
    place(music, choir(["D3", "Eb3"], 9.0, vowel="u", gain=0.35, attack=2.0, release=2.0), 33.4)
    place(music, pad(["D2", "Ab2"], 9.0, gain=0.35, cutoff=300, attack=1.5, release=2.0), 33.4)

    # 9. «До сегодняшнего дня»: тепло возвращается
    place(music, pad(["B2", "D3", "F#3"], 5.5, gain=0.3, cutoff=900, attack=1.5, release=1.5), 42.4)
    music_box(43.0, music, tempo=58, gain=0.3, notes=LULLABY[:6], chords=[])
    place(music, pad(["D3", "F#3", "A3", "D4"], 5.0, gain=0.38, cutoff=1800, attack=0.6, release=2.5), 47.6)
    place(music, choir(["D4", "F#4", "A4"], 4.5, vowel="a", gain=0.25, attack=0.8, release=2.0), 47.6)
    for j, nm in enumerate(["D6", "A6", "F#6"]):
        place(music, fm_bell(note_freq(nm), 4.0, ratio=1.0, index=0.4, decay=2.0, gain=0.11), 47.65 + 0.07 * j, 1.0)

    # 10. путь через равнину: шаги, процессия
    for k in range(int(5.6 / 0.42)):
        place(sfx, crunch(seed=660 + k, gain=0.35), 49.7 + k * 0.42, 1.0, 0.2)
        place(sfx, crunch(seed=690 + k, gain=0.25), 49.9 + k * 0.47, 1.0, -0.1)
    for k in range(24):
        place(sfx, crunch(seed=720 + k, gain=0.12), 49.8 + k * 0.23, 1.0, r.uniform(-0.9, -0.2))
    place(music, pad(["D3", "A3", "E4"], 6.0, gain=0.3, cutoff=1000, attack=1.0, release=1.5), 49.6)

    # 11-12. руины: порыв, каменная тишина, древний колокол
    gust = bp(pink(int(4.0 * SR), 750), 150, 2500) * env_asr(int(4.0 * SR), 0.8, 2.0) * 0.35
    place(sfx, gust, 55.2, 1.0)
    place(music, pad(["D1", "D2", "A2"], 7.5, gain=0.5, cutoff=250, attack=1.5, release=2.0), 55.2)
    place(music, choir(["D3", "A3", "E4"], 7.0, vowel="a", gain=0.3, attack=2.5, release=2.0), 55.6)
    place(sfx, church_bell(0.25), 56.0, 0.5)
    for j, nm in enumerate(["A4", "E5", "D5", "A5"]):
        place(music, fm_bell(note_freq(nm), 3.0, ratio=2.0, index=0.5, decay=1.5, gain=0.1), 59.2 + j * 0.6, 1.0,
              -0.5 + 0.3 * j)

    # 13. надпись наливается золотом — строка за строкой
    for t0, nm in ((63.0, "D5"), (65.0, "F#5"), (66.7, "A5")):
        place(music, fm_bell(note_freq(nm), 3.5, ratio=2.0, index=0.6, decay=1.8, gain=0.16), t0, 1.0)
        place(sfx, hp(crackle(1.4, density=30, seed=int(t0 * 10), gain=0.06), 2500), t0, 1.0)
    place(music, pad(["D3", "A3", "D4"], 6.0, gain=0.3, cutoff=1200, attack=1.0, release=1.5), 62.6)

    # 14-15. панно и небо: хор растёт, швы солнца вспыхивают
    place(music, choir(["D3", "F3", "A3", "C4"], 8.0, vowel="a", gain=0.4, attack=3.0, release=1.5), 68.6)
    place(music, pad(["D2", "A2", "F3"], 8.0, gain=0.35, cutoff=500, attack=2.0, release=1.5), 68.6)
    place(sfx, riser(2.8, 0.35, 100, 1800, seed=760), 70.6, 1.0)
    place(sfx, boom(0.9, 3.5), 73.3, 1.0)
    for j, nm in enumerate(["D5", "A5", "F5", "D6"]):
        place(music, fm_bell(note_freq(nm), 4.0, ratio=2.0, index=0.5, decay=2.0, gain=0.14), 73.35 + j * 0.1, 1.0)

    # 16-17. башня Сердца: огонь, гул, удар на луче
    place(music, pad(["D2", "Ab2", "D3"], 9.0, gain=0.4, cutoff=500, attack=1.5, release=2.0), 76.4)
    place(sfx, crackle(9.0, density=18, seed=770, gain=0.12), 80.2, 1.0)
    hum = np.sin(2 * np.pi * 55 * tvec(5.4)) * env_asr(int(5.4 * SR), 1.0, 1.0) * 0.25
    place(sfx, hum, 80.2, 1.0)
    for k in range(8):
        place(sfx, heartbeat(0.9, seed=780 + k), 80.4 + k * 0.6, 0.45)
    place(sfx, riser(2.0, 0.3, 200, 2200, seed=790), 80.3, 1.0)
    place(sfx, boom(0.8, 3.0), 82.3, 1.0)
    place(music, choir(["D3", "Ab3", "D4"], 5.0, vowel="u", gain=0.4, attack=1.0, release=2.0), 82.3)

    # 18-19. решимость и титр
    place(music, pad(["D3", "A3", "D4", "F4"], 4.0, gain=0.35, cutoff=1200, attack=0.5, release=2.0), 85.6)
    place(sfx, church_bell(0.6), 88.5, 0.7)
    place(music, pad(["D2", "A2", "F3"], 6.0, gain=0.35, cutoff=600, attack=1.5, release=2.5), 88.4)
    place(sfx, crackle(6.0, density=6, seed=800, gain=0.08), 88.5, 1.0)

    music = reverb(music, make_ir(3.5, 2.8, seed=5, bright=5500), 0.35)
    sfx = reverb(sfx, make_ir(1.8, 1.4, seed=6, bright=7000), 0.15)

    voice, venv = voice_track()
    L = int(DURATION * SR)
    music, sfx, amb, voice, venv = music[:L], sfx[:L], amb[:L], voice[:L], venv[:L]
    mix = (music * (0.42 * (1 - 0.68 * venv))[:, None]
           + sfx * (0.55 * (1 - 0.58 * venv))[:, None]
           + amb * (3.2 * (1 - 0.3 * venv))[:, None]
           + voice)
    speech = venv > 0.15
    vr = np.sqrt(np.mean(voice[speech] ** 2)) + 1e-9
    mix = mix * (10 ** (-16 / 20) / vr)
    thr = 0.7
    a = np.abs(mix)
    over = a > thr
    mix[over] = np.sign(mix[over]) * (thr + (1 - thr) * np.tanh((a[over] - thr) / (1 - thr)))
    mix *= 0.97
    fade = np.ones(len(mix))
    k = int(0.8 * SR)
    fade[-k:] = np.linspace(1, 0, k)
    return mix * fade[:, None]


if __name__ == "__main__":
    out = HERE.parent / "output"
    out.mkdir(exist_ok=True)
    mix = build()
    write_wav(out / "lastlight_ep03_audio.wav", mix)
    print("audio ok", mix.shape, float(np.sqrt(np.mean(mix ** 2))))
