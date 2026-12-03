"""
Звук части 2 «Те, кто за Стеной»: те же синтезаторы, что в части 1 (audio.py), новая партитура.

  python lastlight/audio02.py   ->  output/lastlight_ep02_audio.wav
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
from timeline02 import DURATION, LINES, load_line  # noqa: E402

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
    pts = [(0, 0.7), (2.4, 0.7), (2.5, 1.0), (21.0, 1.0), (21.1, 0.18), (43.0, 0.18), (43.1, 0.08), (50.1, 0.08),
           (50.2, 0.25), (55.5, 0.25), (55.7, 1.15), (83.6, 1.1), (90.0, 0.0)]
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
            for dly, g in ((0.023, 0.45), (0.037, 0.35), (0.051, 0.25)):
                k = int(dly * SR)
                ch[k:k + len(a)] += a * g
            a = ch
            gain, ir, wet = 1.15, ir_ghost, 0.4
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

    # атмосфера: ветер (на улице громко, в доме глухо)
    wb = wind_bed(DURATION + 1, seed=5)
    g = ext_gain_curve()[: len(wb)]
    amb[: len(wb)] += wb * g[:, None] * 0.22
    room = lp(wb[:, 0], 300)
    amb[: len(wb), 0] += room * (1 - np.minimum(g, 1)) * 0.25
    amb[: len(wb), 1] += room * (1 - np.minimum(g, 1)) * 0.25
    m = murmur(6.0, voices=7, seed=3)
    place(amb, m * env_asr(len(m), 0.5, 1.5), 2.5, 0.05)

    # 1. эхо колокола, колпак отлетает, огонёк вспыхивает
    place(sfx, church_bell(0.8), 0.05, 0.75)
    place(sfx, boom(0.4, 3.0), 0.05, 1.0)
    place(sfx, whoosh(0.6, 0.7, 300, 2200, seed=1), 0.5, 1.0, 0.3)
    place(sfx, whoosh(0.5, 0.5, 150, 1200, seed=2), 0.6, 1.0, -0.1)
    place(sfx, crackle(2.5, density=25, seed=3, gain=0.12), 0.0, 1.0)
    for k in range(3):
        place(sfx, heartbeat(0.9, seed=k), 0.2 + k * 0.6, 0.45)
    place(sfx, breath(0.6, 0.35, seed=4, shaky=0.6), 1.7, 1.0)

    # 2-3. погоня: пульс + шаги бегом + дыхание
    for k in range(int(6.0 / 0.2)):
        s = np.sin(2 * np.pi * note_freq("D2") * tvec(0.18)) * env_ad(int(0.18 * SR), 0.004, 0.08)
        place(music, s, 2.6 + k * 0.2, 0.32 if k % 2 == 0 else 0.2)
    place(music, pad(["D2", "Eb2", "A2"], 8.5, gain=0.4, cutoff=600, attack=1.0, release=1.0), 2.5)
    for k in range(int(4.2 / 0.39)):
        place(sfx, crunch(seed=500 + k, gain=0.55), 4.45 + k * 0.39, 1.0, -0.2)
    for k in range(5):
        place(sfx, breath(0.35, 0.3, inhale=k % 2 == 0, seed=510 + k, lo=400, hi=2200), 4.6 + k * 0.8, 1.0)
    place(sfx, riser(2.2, 0.35, 120, 1600, seed=12), 8.35, 1.0)

    # 4. ворота и засов
    place(sfx, creak(1.8, 0.55, seed=6), 8.8, 1.0)
    place(sfx, whoosh(0.45, 0.6, 200, 900, seed=13), 10.1, 1.0)
    place(sfx, boom(0.9, 3.0), 10.55, 1.0)
    place(sfx, thud(0.8, seed=14, f0=55, dur=0.8), 10.55, 1.0)

    # 5-6. Гасители, проверка искр
    place(music, choir(["D3", "Ab3"], 10.5, vowel="u", gain=0.5, attack=2.5, release=2.0), 11.0)
    for k in range(14):
        place(sfx, crunch(seed=520 + k, gain=0.55, heavy=True), 11.3 + k * 0.45, 1.0, 0.3 * math.sin(k))
    place(sfx, keys_jingle(7, 0.4), 12.2, 1.0, 0.4)
    for k in range(3):
        place(sfx, thud(0.25, seed=530 + k, f0=90), 14.3 + k * 0.32, 1.0, 0.6)
    clink = fm_bell(2400, 0.8, ratio=1.41, index=1.0, decay=0.25, gain=0.5)
    place(sfx, clink, 16.6, 1.0, 0.2)
    hum = np.sin(2 * np.pi * 110 * tvec(4.0)) * env_asr(int(4.0 * SR), 0.3, 1.0) * 0.12
    hum += np.sin(2 * np.pi * 165 * tvec(4.0)) * env_asr(int(4.0 * SR), 0.5, 1.0) * 0.06
    place(sfx, hum, 16.7, 1.0)
    for j, nm in enumerate(["D5", "A5", "F#5", "D6"]):
        place(music, fm_bell(note_freq(nm), 4.0, ratio=2.0, index=0.5, decay=2.0, gain=0.16), 18.4 + j * 0.12, 1.0,
              -0.3 + 0.2 * j)

    # 7. огонь задыхается под ладонью
    place(music, pad(["D3", "F3", "A3"], 8.0, gain=0.25, cutoff=900, attack=1.0, release=1.5), 21.0)
    sput = crackle(2.0, density=40, seed=40, gain=0.2) * np.linspace(1, 0.2, int(2.0 * SR))
    place(sfx, sput, 21.6, 1.0)
    place(sfx, whoosh(0.5, 0.35, 120, 600, seed=41), 21.6, 1.0)
    place(sfx, breath(0.5, 0.45, seed=42, shaky=0.8), 23.35, 1.0)
    place(sfx, whoosh(0.4, 0.4, 200, 1400, seed=43), 23.5, 1.0)
    for k in range(5):
        place(sfx, heartbeat(0.9, seed=40 + k), 21.2 + k * 0.7, 0.4)

    # 8. стук в дверь, дверь распахивается, метель
    for k, t0 in enumerate((25.15, 25.5, 25.85)):
        place(sfx, thud(1.0, seed=60 + k, f0=75), t0, 1.0, 0.1)
    place(sfx, creak(1.2, 0.6, seed=61), 27.6, 1.0)
    gust = bp(pink(int(2.5 * SR), 62), 300, 3000) * env_asr(int(2.5 * SR), 0.15, 1.5) * 0.35
    place(sfx, gust, 27.7, 1.0, 0.0)

    # 9. шёпот отца, люк захлопывается
    place(music, pad(["Bb2", "F3", "D4"], 7.0, gain=0.22, cutoff=1000, attack=1.2, release=1.2), 28.6)
    place(sfx, crackle(14.4, density=10, seed=70, gain=0.1), 28.6, 1.0, -0.4)
    place(sfx, creak(0.8, 0.35, seed=71), 32.0, 1.0)
    place(sfx, thud(0.9, seed=72, f0=60, dur=0.7), 34.4, 1.0)

    # 10-11. отец под колпаком, «Забрать»
    place(sfx, fm_bell(2300, 0.8, ratio=1.41, index=1.0, decay=0.25, gain=0.45), 36.4, 1.0, 0.3)
    place(music, choir(["D3", "Eb3"], 7.5, vowel="u", gain=0.4, attack=2.0, release=1.5), 35.5)
    for k in range(10):
        place(sfx, heartbeat(0.8, seed=80 + k), 36.0 + k * 0.62, 0.38)
    place(sfx, whoosh(0.4, 0.8, 300, 2000, seed=85), 41.75, 1.0, -0.3)
    place(sfx, whoosh(0.4, 0.7, 300, 2000, seed=86), 41.85, 1.0, 0.3)
    place(sfx, keys_jingle(8, 0.4), 41.9, 1.0, 0.3)
    place(sfx, boom(0.3, 1.5), 41.9, 1.0)

    # 12-13. подпол: всё глухо, шаги над головой, колыбельная на подмигивании
    for k in range(7):
        s = lp(thud(0.7, seed=90 + k, f0=55, dur=0.4), 400)
        place(sfx, s, 43.3 + k * 0.55 + 0.1 * math.sin(k), 1.0, 0.2 * math.sin(k * 2))
    sad = [(43.0, ["D3", "F3", "A3"]), (45.4, ["Bb2", "D3", "F3"]), (47.6, ["G2", "Bb2", "D3"]), (49.0, ["A2", "C#3", "E3"])]
    for t0, nt in sad:
        place(music, pad(nt, 3.2, gain=0.3, cutoff=800, attack=0.8, release=1.2), t0)
    music_box(46.9, music, tempo=60, gain=0.3, notes=LULLABY[:6], chords=[])
    place(sfx, breath(0.8, 0.3, seed=95, shaky=1.0, lo=350, hi=1800), 43.1, 1.0)
    place(sfx, breath(0.8, 0.25, seed=96, shaky=1.0, lo=350, hi=1800), 45.0, 1.0)

    # 14. водосток: капель с эхом, шаги по льду, решётка
    tun = np.zeros((int(5.6 * SR), 2))
    r = np.random.default_rng(7)
    for k in range(18):
        place(tun, drip(seed=100 + k, gain=0.35), r.uniform(0, 5.2), 1.0, r.uniform(-0.8, 0.8))
    for k in range(10):
        place(tun, crunch(seed=110 + k, gain=0.35), 0.1 + k * 0.5, 1.0, 0.0)
    rumble = lp(pink(len(tun), 111), 120) * 0.25
    tun[:, 0] += rumble
    tun[:, 1] += rumble
    tun = reverb(tun, make_ir(3.0, 2.6, seed=112, bright=4000), 0.5)
    place(sfx, tun, 50.2, 1.0)
    place(sfx, creak(0.9, 0.5, seed=113), 54.95, 1.0, 0.5)
    place(sfx, thud(0.5, seed=114, f0=120, dur=0.5), 55.3, 1.0, 0.5)
    place(music, pad(["D2", "A2"], 6.0, gain=0.35, cutoff=300, attack=1.5, release=1.5), 50.0)

    # 15. Стена снаружи: огромный порыв, глубокий дрон
    gust = bp(pink(int(4.0 * SR), 120), 150, 2500) * env_asr(int(4.0 * SR), 0.8, 2.0) * 0.4
    place(sfx, gust, 55.6, 1.0)
    place(music, pad(["D1", "D2", "A2"], 5.0, gain=0.55, cutoff=250, attack=1.0, release=2.0), 55.6)

    # 16-17. Погасшие: хор, шёпот, расступаются, идут следом
    place(music, choir(["D3", "F3", "Ab3"], 12.0, vowel="u", gain=0.5, attack=3.0, release=2.5), 59.4)
    place(sfx, whispers(5.0, n=30, seed=130, gain=0.08), 60.2, 1.0)
    for k in range(30):
        place(sfx, crunch(seed=140 + k, gain=0.18), 64.2 + 0.05 * k + 0.4 * r.random(), 1.0, r.uniform(-0.9, 0.9))
    place(sfx, riser(1.6, 0.25, 300, 1500, seed=150), 63.0, 1.0)
    for j, nm in enumerate(["D5", "F5", "A5"]):
        place(music, fm_bell(note_freq(nm), 4.0, ratio=2.0, index=0.4, decay=2.0, gain=0.12), 64.6 + j * 0.1, 1.0)
    for k in range(20):
        place(sfx, crunch(seed=160 + k, gain=0.22), 66.5 + k * 0.25, 1.0, r.uniform(-0.8, 0.2))
    place(sfx, moan_layer := choir(["D2", "Eb2"], 6.0, vowel="u", gain=0.3, attack=2.0, release=2.0), 66.0, 1.0)

    # 18. тишина перед голосом
    place(music, np.sin(2 * np.pi * note_freq("A5") * tvec(4.0))[:, None] * env_asr(int(4.0 * SR), 1.5, 1.2)[:, None]
          * np.array([[0.05, 0.05]]), 71.0, 1.0)

    # 19-21. мамина колыбельная, глаза загораются
    music_box(75.3, music, tempo=56, gain=0.42, notes=LULLABY, chords=LULLABY_CHORDS)
    place(music, pad(["D3", "F3", "A3"], 5.5, gain=0.3, cutoff=900, attack=2.0, release=1.5), 75.0)
    place(music, pad(["D3", "F#3", "A3", "D4"], 7.0, gain=0.35, cutoff=1600, attack=0.4, release=3.0), 80.3)
    place(music, choir(["D4", "F#4", "A4"], 5.0, vowel="a", gain=0.3, attack=0.8, release=2.5), 80.3)
    for j, nm in enumerate(["D6", "A6", "F#6"]):
        place(music, fm_bell(note_freq(nm), 4.0, ratio=1.0, index=0.4, decay=2.0, gain=0.12), 80.32 + 0.06 * j, 1.0)
    place(music, pad(["D2", "A2", "F3"], 6.5, gain=0.35, cutoff=600, attack=1.5, release=2.5), 83.6)
    place(sfx, crackle(6.0, density=6, seed=170, gain=0.08), 83.7, 1.0)

    music = reverb(music, make_ir(3.5, 2.8, seed=5, bright=5500), 0.35)
    sfx = reverb(sfx, make_ir(1.8, 1.4, seed=6, bright=7000), 0.15)

    # в подполе всё глухо (кроме голоса)
    t = np.arange(N) / SR
    muff = ((t > 43.0) & (t < 50.2)).astype(float)
    k = int(0.1 * SR)
    muff = np.convolve(muff, np.ones(k) / k, "same")
    for bus in (sfx, amb):
        for ch in range(2):
            bus[:, ch] = bus[:, ch] * (1 - muff) + lp(bus[:, ch], 500) * muff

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
    write_wav(out / "lastlight_ep02_audio.wav", mix)
    print("audio ok", mix.shape, float(np.sqrt(np.mean(mix ** 2))))
