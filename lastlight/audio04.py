"""
Звук части 4 «Сердце Лампады»: те же синтезаторы, что в части 1 (audio.py), новая партитура.

  python lastlight/audio04.py   ->  output/lastlight_ep04_audio.wav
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
from timeline04 import DURATION, LINES, load_line  # noqa: E402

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
    pts = [(0, 0.9), (10.5, 0.9), (10.7, 0.35), (13.9, 0.35), (14.1, 0.7), (21.7, 0.7), (21.9, 1.0), (24.9, 1.0),
           (25.1, 0.35), (29.9, 0.35), (30.1, 0.15), (43.5, 0.15), (43.7, 0.6), (48.5, 0.6), (48.7, 0.15),
           (89.1, 0.15), (89.3, 0.5), (95.0, 0.0)]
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
            gain, ir, wet = 1.05, ir_big, 0.3
        elif who == "F":
            gain, ir, wet = 1.1, ir_big, 0.16
        elif who == "M":
            # голос из-за грани: хорус из задержанных копий и длинный холодный хвост
            a = hp(a, 140)
            ch = np.zeros(len(a) + 4000)
            ch[:len(a)] += a
            for dly, g in ((0.023, 0.25), (0.037, 0.18), (0.051, 0.12)):
                k = int(dly * SR)
                ch[k:k + len(a)] += a * g
            a = ch
            gain, ir, wet = 1.12, ir_big, 0.2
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


def clank(gain=1.0, seed=0, f=180):
    """Металлический лязг цепи."""
    t = tvec(1.2)
    s = fm_bell(f, 1.2, ratio=1.41, index=3.0, decay=0.5, gain=1.0)
    s = s[: len(t)] + bp(noise(len(t), seed), 1500, 6000) * np.exp(-t * 30) * 0.6
    return s * gain


def click(gain=1.0, seed=0):
    t = tvec(0.15)
    return (bp(noise(len(t), seed), 2000, 8000) * np.exp(-t * 90) + np.sin(2 * np.pi * 900 * t) * np.exp(-t * 60)) * gain


def build():
    music = np.zeros((N, 2))
    sfx = np.zeros((N, 2))
    amb = np.zeros((N, 2))
    r = np.random.default_rng(11)

    wb = wind_bed(DURATION + 1, seed=17)
    g = ext_gain_curve()[: len(wb)]
    amb[: len(wb)] += wb * g[:, None] * 0.22

    # 1-2. у Стены: мама отпускает, колыбельная издалека; шаги к водостоку
    place(music, pad(["D3", "F3", "A3"], 7.5, gain=0.3, cutoff=1000, attack=1.5, release=2.0), 0.0)
    music_box(0.8, music, tempo=52, gain=0.24, notes=LULLABY[:7], chords=[])
    place(music, choir(["D4", "A4"], 6.0, vowel="u", gain=0.14, attack=2.0, release=2.0), 1.2)
    place(music, fm_bell(note_freq("A5"), 3.0, ratio=2.0, index=0.4, decay=1.5, gain=0.1), 5.6, 1.0, 0.3)
    for k in range(7):
        place(sfx, crunch(seed=800 + k, gain=0.3), 7.3 + k * 0.48, 1.0, 0.1)
    place(sfx, breath(0.8, 0.3, seed=801, shaky=0.6), 9.6, 1.0)
    place(music, pad(["Bb2", "D3", "F3"], 4.0, gain=0.26, cutoff=800, attack=1.0, release=1.5), 7.0)

    # 3. водосток: капли, гулкие шаги
    for k in range(9):
        place(sfx, drip(seed=810 + k, gain=0.25), 10.7 + k * 0.37 + 0.1 * r.random(), 1.0, r.uniform(-0.6, 0.6))
    for k in range(8):
        place(sfx, thud(0.18, seed=820 + k, f0=110, dur=0.3), 10.8 + k * 0.42, 1.0, -0.1)
    place(music, pad(["D2", "A2"], 3.6, gain=0.3, cutoff=300, attack=0.8, release=1.0), 10.6)

    # 4. город спит; окна гаснут одно за другим
    place(music, pad(["D3", "F3", "C4"], 4.8, gain=0.28, cutoff=900, attack=1.2, release=1.5), 14.0)
    for j, t0 in enumerate((15.0, 15.9, 16.7, 17.5)):
        place(music, fm_bell(note_freq(["A5", "F5", "D5", "A4"][j]), 2.5, ratio=2.0, index=0.3, decay=1.2,
                             gain=0.08), t0, 1.0, -0.4 + 0.25 * j)
    for k in range(9):
        place(sfx, crunch(seed=830 + k, gain=0.18), 14.2 + k * 0.5, 1.0, 0.2)

    # 5. патруль: тяжёлые шаги, ключи, сердце колотится
    for k in range(int(3.2 / 0.46) + 1):
        place(sfx, crunch(seed=840 + k, gain=0.42, heavy=True), 18.7 + k * 0.46, 1.0, 0.35)
    place(sfx, keys_jingle(seed=841, gain=0.3), 19.0, 1.0, 0.4)
    place(sfx, keys_jingle(seed=842, gain=0.25), 20.3, 1.0, 0.5)
    for k in range(6):
        place(sfx, heartbeat(0.8, seed=850 + k), 18.8 + k * 0.5, 0.55)
    place(music, pad(["D2", "Eb2"], 3.4, gain=0.38, cutoff=250, attack=0.5, release=1.0), 18.6)

    # 6. башня: низкий удар, хор поднимается, треск огня высоко
    place(sfx, boom(0.5, 3.0), 21.9, 1.0)
    place(music, choir(["D3", "A3", "D4"], 4.0, vowel="a", gain=0.32, attack=1.2, release=1.5), 21.9)
    place(music, pad(["D2", "A2", "F3"], 4.0, gain=0.35, cutoff=600, attack=0.8, release=1.5), 21.9)
    place(sfx, hp(crackle(3.0, density=10, seed=860, gain=0.05), 2000), 22.0, 1.0)

    # 7. лестница: шаги по камню, тепло нарастает
    for k in range(int(5.0 / 0.4)):
        place(sfx, thud(0.22, seed=870 + k, f0=140, dur=0.25), 25.1 + k * 0.4, 1.0, 0.1 * (-1) ** k)
    place(sfx, breath(0.6, 0.22, seed=871), 27.2, 1.0)
    place(sfx, breath(0.6, 0.22, seed=872), 28.6, 1.0)
    place(music, riser(5.0, 0.25, 100, 900, seed=873), 25.0, 1.0)
    place(music, pad(["D3", "A3", "E4"], 5.2, gain=0.3, cutoff=1200, attack=2.5, release=1.0), 25.0)
    hum = np.sin(2 * np.pi * 55 * tvec(60.0)) * 0.18 + np.sin(2 * np.pi * 110.5 * tvec(60.0)) * 0.06
    hum *= env_asr(len(hum), 4.0, 2.0)
    place(sfx, hum, 28.0, 1.0)

    # 8. зал Сердца: распахивается звук — хор, колокольчики, треск искр
    place(music, choir(["D4", "F#4", "A4", "D5"], 5.0, vowel="a", gain=0.42, attack=0.4, release=2.0), 30.0)
    place(music, pad(["D2", "A2", "D3", "F#3"], 9.0, gain=0.4, cutoff=1500, attack=0.4, release=2.5), 30.0)
    for j, nm in enumerate(["D6", "F#6", "A6", "D7", "A6"]):
        place(music, fm_bell(note_freq(nm), 3.5, ratio=2.0, index=0.4, decay=1.8, gain=0.1), 30.05 + 0.11 * j, 1.0,
              -0.6 + 0.3 * j)
    cr = crackle(59.0, density=22, seed=880, gain=0.07)
    place(sfx, cr * env_asr(len(cr), 1.0, 3.0), 30.0, 1.0)

    # 9. мотыльки бьются о стекло
    for k in range(26):
        place(sfx, glass_clink(seed=900 + k, gain=0.12 + 0.12 * r.random()), 35.0 + k * 0.14 + 0.08 * r.random(), 1.0,
              r.uniform(-0.2, 0.7))
    for k in range(5):
        place(sfx, heartbeat(0.5, seed=930 + k), 35.2 + k * 0.7, 0.4)

    # 10. цепь вверх
    place(sfx, riser(4.0, 0.3, 150, 2400, seed=940), 39.0, 1.0)
    for k in range(10):
        place(sfx, clank(0.06, seed=941 + k, f=320 + 40 * k), 39.2 + k * 0.42, 1.0, 0.1 * (-1) ** k)
    place(music, choir(["D3", "A3", "E4"], 5.0, vowel="u", gain=0.35, attack=1.5, release=1.5), 38.8)

    # 11. солнце в цепях: рвётся проснуться — цепь затягивается
    place(music, pad(["D1", "D2", "A2"], 5.0, gain=0.55, cutoff=250, attack=0.8, release=2.0), 43.6)
    place(sfx, riser(2.0, 0.35, 60, 900, seed=950), 44.0, 1.0)
    place(sfx, boom(0.55, 2.5), 44.6, 1.0)
    place(sfx, boom(0.45, 2.5), 45.5, 1.0)
    place(sfx, clank(0.5, seed=951, f=120), 46.7, 1.0)
    place(sfx, clank(0.35, seed=952, f=95), 46.85, 1.0)
    place(sfx, boom(0.9, 3.5), 46.75, 1.0)
    place(music, choir(["D3", "Eb3", "A3"], 3.0, vowel="u", gain=0.38, attack=0.2, release=2.0), 46.8)

    # 12. Гаситель кормит Сердце
    for k in range(4):
        place(sfx, crunch(seed=960 + k, gain=0.25, heavy=True), 48.8 + k * 0.55, 1.0, -0.4)
    place(sfx, crackle(3.2, density=90, seed=961, gain=0.1), 49.9, 1.0, -0.3)
    growl = lp(noise(int(4.0 * SR), 962), 120) * env_asr(int(4.0 * SR), 1.0, 1.5) * 1.6
    place(sfx, growl, 49.0, 1.0)
    place(music, pad(["D2", "Ab2"], 4.6, gain=0.4, cutoff=300, attack=0.6, release=1.5), 48.6)

    # 13. заслонка: ключ, щелчок, скрип — и пустота
    place(sfx, whoosh(0.3, 0.2, 600, 4000, seed=970), 53.4, 1.0, 0.4)
    place(sfx, click(0.5, seed=971), 53.9, 1.0)
    place(sfx, click(0.7, seed=972), 54.6, 1.0)
    place(sfx, thud(0.25, seed=973, f0=200, dur=0.2), 54.62, 1.0)
    place(sfx, creak(1.4, 0.45, seed=974), 55.0, 1.0, -0.3)
    hollow = bp(pink(int(5.0 * SR), 975), 200, 700) * env_asr(int(5.0 * SR), 1.0, 1.5) * 0.5
    place(sfx, hollow, 55.4, 1.0)
    place(sfx, whispers(3.0, n=10, seed=976, gain=0.03), 56.5, 1.0)
    place(music, pad(["D2"], 4.5, gain=0.45, cutoff=200, attack=1.0, release=1.5), 55.6)
    place(music, fm_bell(note_freq("D7"), 3.0, ratio=1.0, index=0.3, decay=2.0, gain=0.08), 59.4, 1.0)

    # 14-15. нити марионеток: каждый рывок — дёрганье струны
    for t0 in (61.7, 63.0, 65.0, 66.2, 67.5, 68.6):
        place(music, fm_bell(note_freq("D3"), 1.6, ratio=1.0, index=1.2, decay=0.6, gain=0.18), t0, 1.0)
        place(sfx, thud(0.18, seed=int(t0 * 10), f0=90, dur=0.3), t0, 1.0)
    place(music, choir(["D3", "Ab3", "C4"], 9.6, vowel="u", gain=0.32, attack=2.0, release=2.0), 60.2)
    place(music, pad(["D2", "Ab2"], 9.6, gain=0.35, cutoff=350, attack=1.5, release=2.0), 60.2)
    place(sfx, riser(1.2, 0.3, 300, 2500, seed=980), 66.4, 1.0)
    place(sfx, boom(0.45, 2.5), 67.5, 1.0)

    # 16. отец у клетки: шипит горячее стекло; он видит её
    place(sfx, hp(crackle(3.8, density=60, seed=990, gain=0.08), 3000), 69.8, 1.0, 0.3)
    for k in range(4):
        place(sfx, glass_clink(seed=991 + k, gain=0.1), 70.0 + k * 0.4, 1.0, 0.3)
    place(music, pad(["F3", "A3", "D4"], 4.0, gain=0.3, cutoff=1300, attack=0.5, release=1.5), 70.0)
    music_box(70.3, music, tempo=56, gain=0.22, notes=LULLABY[:3], chords=[])

    # 17. «Это твоя клетка»
    for k in range(3):
        place(sfx, crunch(seed=1000 + k, gain=0.3, heavy=True), 73.8 + k * 0.5, 1.0, -0.4)
    place(sfx, boom(0.7, 3.0), 76.8, 1.0)
    place(music, choir(["D3", "Ab3"], 5.0, vowel="u", gain=0.4, attack=0.3, release=2.0), 76.8)
    place(music, pad(["D2", "Ab2"], 5.0, gain=0.4, cutoff=300, attack=0.3, release=2.0), 76.8)

    # 18-19. «Его клетка?..» — признание
    for k in range(4):
        place(sfx, heartbeat(0.7, seed=1010 + k), 78.9 + k * 0.6, 0.55)
    place(music, pad(["D3", "F3", "Bb3"], 7.0, gain=0.32, cutoff=900, attack=1.0, release=2.0), 79.0)
    music_box(81.9, music, tempo=48, gain=0.2, notes=LULLABY[:5], chords=[])

    # 20. клеймо: блик по латуни, удар
    place(sfx, boom(0.6, 3.0), 86.5, 1.0)
    for j, nm in enumerate(["D5", "A5", "D6"]):
        place(music, fm_bell(note_freq(nm), 3.0, ratio=1.41, index=0.8, decay=1.5, gain=0.13), 86.8 + j * 0.5, 1.0,
              -0.3 + 0.3 * j)
    place(sfx, riser(1.8, 0.25, 200, 2000, seed=1020), 87.2, 1.0)

    # 21. титр
    place(sfx, church_bell(0.6), 89.3, 0.7)
    place(music, pad(["D2", "A2", "F3"], 6.0, gain=0.35, cutoff=600, attack=1.5, release=2.5), 89.2)
    place(sfx, crackle(6.0, density=6, seed=1030, gain=0.08), 89.3, 1.0)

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
    write_wav(out / "lastlight_ep04_audio.wav", mix)
    print("audio ok", mix.shape, float(np.sqrt(np.mean(mix ** 2))))
