"""«После Солнца», часть 1 — «Вор света».

Монтажный лист (планы идут подряд; длительность плана = pre + реплики + post, либо dur),
контрольные кадры для проверки и вся звуковая партитура серии.
"""
from __future__ import annotations

import math
import re

import numpy as np

import scenes_a as A
import scenes_b as B
import sfx
from sfx import note as N

SHOTS = [
    dict(name="hook", scene=A.hook, lines=["01"], pre=0.15, post=0.25),
    dict(name="title", scene=A.title, dur=2.3, trans="flash"),
    dict(name="city", scene=A.city_shot, lines=["02"], pre=0.2, post=0.35),
    dict(name="rule", scene=A.rule, lines=["03"], pre=0.2, post=1.0),
    dict(name="standoff", scene=B.standoff, lines=["04", "05"], pre=0.3, post=0.45, gap=0.35),
    dict(name="fall", scene=B.fall, lines=["06"], pre=1.6, post=0.8, p={"out": "black"}),
    dict(name="dark", scene=B.dark, lines=["07"], pre=0.5, post=0.4),
    dict(name="partner", scene=B.partner, lines=["08"], pre=0.2, post=0.15),
    dict(name="jar", scene=B.jar_shot, lines=["09"], pre=0.25, post=0.45),
    dict(name="spark", scene=B.spark_shot, lines=["10"], pre=0.5, post=0.35, trans="flash"),
    dict(name="lookup", scene=B.look_up, lines=["11"], pre=0.15, post=0.15),
    dict(name="blink", scene=B.blink_shot, lines=["12"], pre=0.3, post=1.4),
    dict(name="mama", scene=B.mama, lines=["13"], pre=0.35, post=0.45),
    dict(name="damn", scene=B.damn, lines=["14"], pre=0.2, post=0.5),
    dict(name="end", scene=B.end_card, dur=3.2),
]

# контрольные кадры: доля плана (<=1) или секунды от начала плана (>1)
STILLS = {
    "hook": [1.2, 4.3, 6.6, 8.4],
    "title": [1.5],
    "city": [2.0, 5.2, 7.0, 10.0],
    "rule": [1.2, 3.0, 5.2, 7.0, 8.0],
    "standoff": [1.5, 4.0, 8.0, 12.6],
    "fall": [0.7, 1.25, 3.0],
    "dark": [1.2, 3.0, 6.5, 8.8],
    "partner": [1.2, 3.0],
    "jar": [2.0, 3.75],
    "spark": [1.5, 6.5],
    "lookup": [2.2],
    "blink": [2.0, 4.45, 5.7],
    "mama": [1.6],
    "damn": [2.6],
    "end": [2.0],
}

VOICE_FX = {
    "sych": dict(gain=1.0, verb=0.08),
    "captain": dict(gain=1.0, verb=0.25),
    "shadow": dict(gain=1.0, double=True, verb=0.32),
    "spark": dict(gain=0.95, verb=0.4),
}


# --------------------------------------------------------------------------- #
# Партитура
# --------------------------------------------------------------------------- #
def _shots(tl):
    return {sh.name: sh for sh in tl.shots}


def norm(w):
    return re.sub(r"[^\w]", "", w.lower()).replace("ё", "е")


def _w(tl, lid, word):
    """Глобальное время слова."""
    for w, s, _ in tl.lines[lid].words:
        if norm(w) == norm(word):
            return s
    raise KeyError(word)


def _melody(mx, t0, notes, beat, inst=sfx.music_box, gain=1.0, pan=0.0, verb=0.4):
    """notes: [(доля, нота)]."""
    for pos, nm in notes:
        if nm:
            mx.add("music", t0 + pos * beat, inst(sfx.note(nm)), gain=gain, pan=pan, verb=verb)


def sound(mx, tl):
    S = _shots(tl)
    total = tl.total

    # ---------------- атмосфера на всю серию ----------------
    mx.span("amb", 0, S["rule"].start, lambda d: sfx.wind(d, 0.10, bright=900), fade=0.3)
    mx.span("amb", S["standoff"].start, S["fall"].start + 1.6, lambda d: sfx.wind(d, 0.11, bright=900), fade=0.3)
    mx.span("amb", S["dark"].start, S["blink"].start, lambda d: sfx.wind(d, 0.05, bright=400), fade=0.6)
    mx.span("amb", S["blink"].start, total, lambda d: sfx.wind(d, 0.08, bright=600), fade=0.6)

    # ---------------- 1. хук: погоня ----------------
    h = S["hook"]
    hb, hc = h.start + 3.05, h.start + 5.75
    mx.span("music", h.start, hc + 0.1, lambda d: sfx.drone([N("D2"), N("A2")], d, 0.32, 300), fade=0.05)
    mx.span("music", h.start, hc, lambda d: sfx.strings_pulse([N("D3"), N("D3"), N("F3"), N("D3"), N("A3"),
                                                              N("D3"), N("G3"), N("F3")], d, 8.0, 0.11),
            pan=-0.2, fade=0.05)
    mx.span("music", hb, hc, lambda d: sfx.strings_pulse([N("D4"), N("A4"), N("F4"), N("A4")], d, 8.0, 0.06, 2600),
            pan=0.3, fade=0.05)
    beat = 0.5
    k = 0
    while h.start + k * beat < hc - 0.1:
        tt = h.start + k * beat
        mx.add("music", tt, sfx.hit(0.55 if k % 4 == 0 else 0.3, 62 if k % 2 == 0 else 80), pan=0.0, verb=0.15)
        if k % 2 == 1:
            mx.add("music", tt + 0.25, sfx.tick(0.25), pan=0.4)
        k += 1
    # шаги по черепице
    cad = 2.7
    k = 0
    while k / (2 * cad) < 3.0:
        mx.add("fx", h.start + k / (2 * cad) + 0.05, sfx.step_tile(0.28 + 0.06 * (k % 2)), pan=-0.1 + 0.2 * (k % 2))
        k += 1
    for k in range(int(2.7 * 2.7 * 2)):
        mx.add("fx", hb + k / (2 * cad), sfx.step_tile(0.18), pan=0.1)
    mx.add("fx", h.start + 0.4, sfx.whoosh(1.2, 400, 2400, 0.12), pan=0.5)
    mx.add("fx", hb - 0.25, sfx.whoosh(0.5, 300, 3000, 0.2))
    # прыжок: замедление — всё глохнет, сердце, хор
    mx.add("fx", hc - 0.05, sfx.whoosh(0.7, 200, 3500, 0.35))
    mx.add("music", hc, sfx.boom(2.5, 90, 30, 0.45))
    mx.span("music", hc, h.end, lambda d: sfx.choir([N("D3"), N("F3"), N("A3")], d, 0.09), fade=0.3, verb=0.6)
    for k in range(3):
        mx.add("fx", hc + 0.4 + k * 0.75, sfx.heartbeat(0.55))
    t_run = _w(tl, "01", "гонятся.")
    mx.add("music", t_run - 0.1, sfx.hit(0.7, 55), verb=0.3)
    mx.add("fx", t_run, sfx.metal_squeak(0.5, 0.08), pan=-0.6)
    mx.add("fx", h.start + 5.75 + 2.6, sfx.step_tile(0.5), pan=0.2)

    # ---------------- 2. титр ----------------
    ti = S["title"]
    mx.add("music", ti.start, sfx.boom(3.5, 120, 28, 0.9), verb=0.5)
    mx.add("music", ti.start, sfx.shimmer(2.2, 0.06, 1320), pan=0.2, verb=0.6)
    mx.span("music", ti.start, ti.end + 0.6, lambda d: sfx.choir([N("D3"), N("A3"), N("D4")], d, 0.08), verb=0.5,
            fade=0.4)

    # ---------------- 3. город ----------------
    ci = S["city"]
    chords = [[N("D3"), N("F3"), N("A3")], [N("A#2"), N("D3"), N("F3")], [N("F2"), N("A2"), N("C3")],
              [N("C3"), N("E3"), N("G3")]]
    seg = (ci.end - ci.start) / 4
    for k, ch in enumerate(chords):
        mx.add("music", ci.start + k * seg - 0.3, sfx.pad(ch, seg + 1.4, bright=900, amp=0.14, a=0.8, r=1.2),
               pan=0.0, verb=0.5)
    melody = [(0, "A4"), (1, "D5"), (2, "C5"), (3, "A4"), (4, "G4"), (5, "F4"), (6, "E4"), (7, "F4"),
              (8, "D4"), (10, "F4"), (11, "A4"), (12, "G4"), (14, "E4"), (16, "D4")]
    _melody(mx, ci.start + 0.4, melody, beat=seg / 4.2, gain=0.55, pan=0.25)
    # базар/огонь у богатых
    t_rich = _w(tl, "02", "Богатые")
    mx.span("amb", t_rich - 0.1, t_rich + 2.0, lambda d: sfx.crackle(d, 40, 0.16), fade=0.2, pan=0.0)
    mx.add("fx", _w(tl, "02", "Свет") - 0.15, sfx.whoosh(0.4, 600, 3000, 0.1))
    mx.add("fx", _w(tl, "02", "денег.") - 0.1, sfx.bell(1900, 0.8, 0.06), pan=0.3)
    t_kop = _w(tl, "02", "а")
    mx.span("amb", t_kop - 0.1, ci.end, lambda d: sfx.crackle(d, 10, 0.06), fade=0.2)
    mx.span("music", t_kop - 0.2, ci.end + 0.3, lambda d: sfx.drone([N("D2")], d, 0.18, 250), fade=0.5)

    # ---------------- 4. правило тьмы ----------------
    ru = S["rule"]
    t_flick = _w(tl, "03", "Потому") - 0.4
    t_dark = _w(tl, "03", "темноте") + 0.1
    t_free = _w(tl, "03", "отрывается")
    t_hungry = _w(tl, "03", "голодная.")
    t_black = t_hungry + 0.75
    mx.span("amb", ru.start, t_dark, lambda d: sfx.crackle(d, 25, 0.08), fade=0.2, pan=0.5)
    for k in range(int((t_dark - ru.start - 0.2) / 0.55)):
        mx.add("fx", ru.start + 0.2 + k * 0.53, sfx.step_tile(0.12) if ru.start + k * 0.53 < ru.start + 2.1 else None,
               pan=-0.3 + k * 0.08)
    mx.span("music", ru.start, t_dark, lambda d: sfx.drone([N("D2"), N("A2")], d, 0.2, 300), fade=0.4)
    for k in range(int((t_dark - t_flick) / 0.12)):
        mx.add("fx", t_flick + k * 0.12 + 0.04 * math.sin(k * 3), sfx.crackle(0.08, 200, 0.18), pan=0.5)
    mx.add("fx", t_dark - 0.05, sfx.boom(1.2, 160, 60, 0.35), pan=0.5)
    mx.span("music", t_dark, t_black, lambda d: sfx.drone([N("D2"), N("D#2"), N("A2")], d, 0.32, 380), fade=0.2)
    for k in range(int((t_black - t_dark) / 0.62)):
        mx.add("fx", t_dark + 0.2 + k * 0.62 * (1 - 0.04 * k), sfx.heartbeat(0.5 + 0.05 * k))
    mx.add("fx", t_free - 0.1, sfx.whoosh(1.4, 2500, 300, 0.25))
    mx.add("fx", t_free, sfx.growl(2.0, 0.22))
    mx.add("music", t_hungry, sfx.riser(0.7, 0.35))
    mx.add("fx", t_black - 0.25, sfx.scream_burst(1.1, 0.6), verb=0.5)
    mx.add("music", t_black - 0.05, sfx.boom(2.0, 70, 25, 0.8))

    # ---------------- 5. противостояние ----------------
    so = S["standoff"]
    mx.span("music", so.start, so.end, lambda d: sfx.drone([N("D2"), N("A2")], d, 0.24, 350), fade=0.4)
    mx.span("music", so.start, so.end, lambda d: sfx.strings_pulse([N("D3"), N("A2"), N("D3"), N("C3")], d, 4.0,
                                                                  0.07, 1200), pan=-0.25, fade=0.4)
    for word, amp in (("Конец", 0.75), ("Верни", 0.5), ("глаза.", 0.8)):
        mx.add("music", _w(tl, "04", word) - 0.05, sfx.hit(amp, 52), verb=0.35)
    t05 = tl.lines["05"].start
    mx.add("music", t05 - 0.1, sfx.boom(1.4, 90, 40, 0.3))
    for word in ("должны.", "умник."):
        mx.add("music", _w(tl, "05", word), sfx.hit(0.45, 70), verb=0.25)
    mx.add("fx", _w(tl, "05", "умник.") + 0.2, sfx.bell(N("A5"), 0.8, 0.07), pan=0.3)
    for k in range(5):
        mx.add("fx", so.start + 0.3 + k * 1.9, sfx.metal_squeak(0.4, 0.04), pan=-0.7 + k * 0.1)

    # ---------------- 6. падение ----------------
    fa = S["fall"]
    mx.add("fx", fa.start + 0.6, sfx.whoosh(0.5, 800, 2500, 0.15))
    mx.add("fx", fa.start + 0.9, sfx.whoosh(1.6, 2500, 200, 0.45))
    mx.span("amb", fa.start + 1.1, fa.end, lambda d: sfx.wind(d, 0.35, gust_rate=0.6, bright=1500), fade=0.3)
    mx.span("music", fa.start + 1.5, fa.end, lambda d: sfx.choir([N("D3"), N("G#3")], d, 0.07), verb=0.7, fade=0.4)
    mx.add("music", fa.start + 1.55, sfx.boom(2.5, 60, 30, 0.4))

    # ---------------- 7–8. тьма и Тень ----------------
    dk = S["dark"]
    mx.add("fx", dk.start, sfx.boom(1.2, 120, 45, 0.6))
    mx.add("fx", dk.start + 0.02, sfx.step_tile(0.6))
    mx.span("music", dk.start + 0.3, S["jar"].end, lambda d: sfx.drone([N("D2"), N("A2"), N("E3")], d, 0.2, 300),
            fade=0.8)
    rng = np.random.default_rng(3)
    tt = dk.start + 0.8
    while tt < S["spark"].end:
        mx.add("amb", tt, sfx.drip(0.06), pan=float(rng.uniform(-0.8, 0.8)), verb=0.6)
        tt += float(rng.uniform(0.7, 1.8))
    t_torn = _w(tl, "07", "оторвалась.")
    mx.add("fx", t_torn - 0.1, sfx.whoosh(1.0, 2000, 400, 0.18))
    mx.add("music", t_torn, sfx.bell(N("D5"), 2.5, 0.08, bright=0.5), verb=0.6)
    deal = _w(tl, "07", "сделку.")
    mx.add("music", deal, sfx.hit(0.4, 60), verb=0.4)
    # «тема сделки»: низкий щипок
    pa = S["partner"]
    bass = [(0, "D2"), (1, "F2"), (2, "A2"), (3, "G#2"), (4, "D2"), (5, "F2"), (6, "C3"), (7, "A2")]
    _melody(mx, pa.start, bass, 0.42, inst=lambda f: sfx.bell(f, 0.9, 0.22, bright=0.2), gain=1.0, verb=0.2)

    # ---------------- 9–10. банка и Искра ----------------
    ja = S["jar"]
    t_tw = _w(tl, "09", "просто")
    mx.span("fx", t_tw, ja.end - 0.5, lambda d: sfx.metal_squeak(d, 0.05), fade=0.1)
    mx.add("music", t_tw, sfx.riser(ja.end - t_tw, 0.25))
    sp = S["spark"]
    mx.add("fx", sp.start, sfx.bell(N("A5"), 2.5, 0.15, bright=1.5), verb=0.7)
    mx.add("fx", sp.start, sfx.whoosh(0.8, 400, 6000, 0.25))
    mx.add("music", sp.start, sfx.shimmer(3.0, 0.07, 1760), verb=0.8)
    mx.span("music", sp.start, sp.end + 0.3, lambda d: sfx.pad([N("F3"), N("A3"), N("C4")], d, 1400, 0.12, 0.6, 1.0),
            verb=0.6, fade=0.3)
    tune = [(0, "C5"), (1, "A4"), (2, "F4"), (3, "G4"), (4, "A4"), (6, "C5"), (7, "D5"), (8, "C5"),
            (10, "A4"), (12, "G4"), (13, "F4")]
    _melody(mx, sp.start + 0.6, tune, 0.5, gain=0.6, pan=0.2, verb=0.6)
    mx.span("amb", sp.start, sp.end, lambda d: sfx.crackle(d, 30, 0.05), fade=0.3)

    # ---------------- 11–12. небо и моргание ----------------
    lu = S["lookup"]
    mx.span("music", lu.start, S["blink"].start + 0.2, lambda d: sfx.drone([N("D2"), N("D#3")], d, 0.2, 500), fade=0.3)
    bl = S["blink"]
    t_bl = _w(tl, "12", "моргнуло.")
    mx.add("music", bl.start, sfx.riser(t_bl - bl.start + 0.4, 0.4))
    mx.span("music", bl.start, t_bl + 0.4, lambda d: sfx.choir([N("D3"), N("A3")], d, 0.07), verb=0.7, fade=0.4)
    mx.add("music", t_bl + 0.42, sfx.boom(4.0, 70, 22, 1.0), verb=0.4)
    mx.add("fx", t_bl + 0.42, sfx.hit(1.0, 45), verb=0.5)
    mx.span("music", t_bl + 0.42, S["damn"].end, lambda d: sfx.choir([N("D3"), N("F3"), N("A#3"), N("D4")], d, 0.1),
            verb=0.8, fade=0.6)
    mx.add("fx", t_bl + 0.9, sfx.whoosh(2.0, 300, 1200, 0.12), pan=-0.5)
    mx.add("fx", t_bl + 1.4, sfx.growl(2.0, 0.14), pan=0.5)

    # ---------------- 13–15. «Мама проснулась», финал ----------------
    ma = S["mama"]
    _melody(mx, ma.start + 0.2, [(0, "A4"), (1, "F4"), (2, "D5")], 0.7, gain=0.7, verb=0.7)
    da = S["damn"]
    mx.add("music", _w(tl, "14", "чёрт.") - 0.02, sfx.hit(0.9, 50), verb=0.5)
    en = S["end"]
    mx.add("music", en.start, sfx.boom(3.5, 100, 26, 0.85), verb=0.5)
    _melody(mx, en.start + 0.5, [(0, "D5"), (1, "A4"), (2, "F4"), (3, "G4"), (4, "D4")], 0.42, gain=0.6, verb=0.7)
    mx.span("music", en.start, total, lambda d: sfx.pad([N("D3"), N("A3"), N("F4")], d, 700, 0.12, 0.5, 1.5),
            verb=0.6, fade=0.6)
    _ = da
