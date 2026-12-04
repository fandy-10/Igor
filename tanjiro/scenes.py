"""24 плана ролика «Твой мозг видит будущее — как Шаринган Итачи». Каждый план: draw(cv, t, lt).

Время событий — из build/words.json: w("СЛОВО", n) — старт n-го слова, cap(i) — старт экрана субтитров.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import skia

import chars as C
import gfx as G
from gfx import (W, H, CYAN, GOLD, RED, ORANGE, GREEN, PINK, WHITE, paint, col, mix, glow, lin, ease_out, ease_io,
                 ease_in, pop, clamp, text, title, chip, ring, rings, bokeh, embers, path_poly, ellipse_path, radial,
                 linear, bg_radial, vignette, comic, hud_card, bar, badge, counter_str)

HERE = Path(__file__).resolve().parent
DATA = json.load(open(HERE / "build" / "words.json", encoding="utf-8"))
WORDS = DATA["words"]
CAPS = DATA["captions"]
T_END = round(DATA["duration"] + 0.33, 2)
LOOP_EV = T_END - 0.10
CATCH = (880, 520)          # точка, где парень ловит мяч (для шва петли)


def w(word, n=1):
    k = 0
    for x in WORDS:
        if x["text"].upper().startswith(word.upper()):
            k += 1
            if k == n:
                return x["t"]
    raise KeyError(word)


def cap(i):
    return CAPS[i]["t0"]


def cam(cv, sc, cx=540, cy=960):
    cv.translate(cx, cy)
    cv.scale(sc, sc)
    cv.translate(-cx, -cy)


def dark_overlay(cv, a):
    if a > 0:
        cv.drawRect(skia.Rect(0, 0, W, H), paint("#000000", a))


# ============================================================================ общие элементы
def yard(cv, t, lit=1.0):
    """школьный двор вечером: небо, забор-сетка, фонарь, асфальт"""
    bg_radial(cv, 600, 500, 1400, mix("#0a1020", "#2c4a7a", lit), "#03050a", mid=mix("#05080f", "#142640", lit))
    r_ = G.rnd(2)
    for i in range(60):
        cv.drawCircle(r_.uniform(0, W), r_.uniform(0, 700), r_.uniform(1, 2.4), paint("#ffffff", r_.uniform(0.2, 0.7)))
    cv.drawRect(skia.Rect(0, 1150, W, H), paint(shader=linear(0, 1150, 0, H, [col("#1c2234"), col("#07080e")])))
    cv.drawLine(0, 1150, W, 1150, paint("#3a4a6a", 0.7, stroke=4))
    for i in range(-2, 16):   # сетка забора
        x = i * 80
        cv.drawLine(x, 820, x + 200, 1150, paint("#4a5a7a", 0.35, stroke=2))
        cv.drawLine(x + 200, 820, x, 1150, paint("#4a5a7a", 0.35, stroke=2))
    cv.drawLine(0, 820, W, 820, paint("#5a6a8a", 0.6, stroke=6))
    # фонарь
    cv.drawLine(120, 1150, 120, 380, paint("#2a3040", 1, stroke=14))
    cv.drawLine(120, 390, 220, 390, paint("#2a3040", 1, stroke=10))
    glow(cv, 220, 410, 520, "#ffd8a0", 0.45 * lit)
    glow(cv, 220, 410, 70, "#fff4dc", 0.9 * lit)
    bokeh(cv, t, seed=3, n=12, colors=("#5ec8ff", "#ffd27a", "#9b7bff"), a=0.14)


def ball(cv, x, y, r=34, rot=0.0, a=1.0, ghost=False):
    if ghost:
        cv.drawCircle(x, y, r, paint("#ffffff", 0.25 * a))
        cv.drawCircle(x, y, r, paint("#ffffff", 0.6 * a, stroke=4))
        return
    cv.drawCircle(x, y, r, paint(shader=radial(x - r * 0.3, y - r * 0.3, r * 1.4, [col("#ffffff", a), col("#d8d4cc", a)])))
    cv.drawCircle(x, y, r, paint(C.OUT, a, stroke=4))
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(rot))
    for sx in (-1, 1):
        cv.drawArc(skia.Rect(sx * r * 0.2 - r * 0.9, -r * 0.9, sx * r * 0.2 + r * 0.9, r * 0.9), 120 if sx < 0 else -60, 120,
                   False, paint("#d62828", a, stroke=3))
    cv.restore()


def crow(cv, x, y, s, flap, a=1.0):
    up = math.sin(flap * 6.283)
    body = path_poly([(x - 30 * s, y), (x + 10 * s, y - 8 * s), (x + 40 * s, y - 4 * s), (x + 52 * s, y + 2 * s),
                      (x + 34 * s, y + 6 * s), (x - 10 * s, y + 10 * s), (x - 40 * s, y + 18 * s)], smooth=0.5)
    cv.drawPath(body, paint("#050307", a))
    wing = path_poly([(x - 6 * s, y - 2 * s), (x - 30 * s, y - 40 * s * up - 10 * s), (x - 70 * s, y - 50 * s * up - 6 * s),
                      (x - 40 * s, y - 10 * s * up), (x + 10 * s, y)], smooth=0.4)
    cv.drawPath(wing, paint("#050307", a))
    cv.drawCircle(x + 40 * s, y - 4 * s, 2.5 * s, paint("#ff2a2a", a))


def crows(cv, t, seed=7, n=8, area=(0, 250, W, 900), a=1.0):
    r_ = G.rnd(seed)
    for i in range(n):
        x0 = r_.uniform(-200, W + 200)
        y0 = r_.uniform(area[1], area[3])
        sp = r_.uniform(120, 240) * (1 if i % 2 else -1)
        s = r_.uniform(0.8, 1.6)
        x = (x0 + sp * t) % (W + 400) - 200
        cv.save()
        if sp < 0:
            cv.translate(2 * x, 0)
            cv.scale(-1, 1)
        crow(cv, x, y0 + 20 * math.sin(t * 2 + i), s, t * 3 + i * 0.3, a)
        cv.restore()


def red_night(cv, t, moon_y=640, moon_r=280):
    bg_radial(cv, 540, moon_y, 1300, "#5a0a12", "#030102", mid="#1e0306")
    glow(cv, 540, moon_y, moon_r * 3.2, "#ff2a2a", 0.35)
    cv.drawCircle(540, moon_y, moon_r, paint(shader=radial(540, moon_y - moon_r * 0.3, moon_r * 1.2,
                                                           [col("#ffb0a0"), col("#e0303a"), col("#8a0a14")])))
    for dx, dy, rr in ((-0.3, -0.2, 0.2), (0.25, 0.15, 0.14), (-0.05, 0.4, 0.09)):
        cv.drawCircle(540 + dx * moon_r, moon_y + dy * moon_r, rr * moon_r, paint("#6a0610", 0.35))


def kanji_title(cv, t, t0, y=168):
    if t < t0:
        return
    k = ease_out(lin(t, t0, t0 + 0.14))
    text(cv, "写輪眼", 540, y, "jps", 150 * (1.2 - 0.2 * k), "#ffe6e6", k, "c", ca=4, glow_c="#ff4a4a", glow_r=18,
         blur=(1 - k) * 8)
    text(cv, "ШАРИНГАН", 540, y + 122, "osw", 56, WHITE, k, "c", tracking=8, ca=2.5, glow_c="#ff7a7a", glow_r=8)


def brain(cv, x, y, s, glow_k=0.0, c="#ff9ad0", a=1.0):
    p = path_poly([(x - 150 * s, y + 20 * s), (x - 160 * s, y - 50 * s), (x - 110 * s, y - 110 * s), (x - 30 * s, y - 140 * s),
                   (x + 60 * s, y - 130 * s), (x + 140 * s, y - 80 * s), (x + 160 * s, y), (x + 120 * s, y + 60 * s),
                   (x + 40 * s, y + 70 * s), (x - 60 * s, y + 80 * s)], smooth=0.9)
    cv.drawPath(p, paint(mix("#3a2450", c, 0.3 * glow_k), 0.9 * a))
    for k in range(7):
        q = path_poly([(x - 130 * s + k * 40 * s, y - 100 * s + (k % 2) * 30 * s), (x - 110 * s + k * 40 * s, y - 40 * s),
                       (x - 130 * s + k * 40 * s, y + 20 * s)], close=False, smooth=1)
        cv.drawPath(q, paint(c, 0.4 * a, stroke=4 * s))
    if glow_k:
        cv.drawPath(p, paint(c, 0.6 * glow_k * a, stroke=20 * s, blur=12 * s, blend="screen"))
    cv.drawPath(p, paint(c, a, stroke=5 * s))


def tips_badge(cv, t, n, label, c, t0):
    badge(cv, n, label, 90, 120, c, t=t, t0=t0)
    for i in range(3):
        on = i < n
        cv.drawCircle(830 + i * 56, 120, 18 if i == n - 1 else 14, paint([RED, CYAN, GOLD][i] if on else "#3a4056", 1))
        if i == n - 1:
            cv.drawCircle(830 + i * 56, 120, 26, paint([RED, CYAN, GOLD][i], 0.5, stroke=3))


def ball_flight(t, t0, t1, p0, p1, h=220):
    k = clamp((t - t0) / (t1 - t0))
    x = p0[0] + (p1[0] - p0[0]) * k
    y = p0[1] + (p1[1] - p0[1]) * k - h * 4 * k * (1 - k)
    return x, y, k


# ============================================================================ планы
def s_hook(cv, t, lt, end_mode=False):
    """A: мяч летит — парень ловит раньше, чем подумал."""
    tc = w("ПОЙМАЛ")
    cv.save()
    cam(cv, 1.0 + 0.012 * lt)
    yard(cv, t)
    caught = (not end_mode) and t >= tc
    pose = "catch" if (caught or (not end_mode and t > tc - 0.25)) else "idle"
    C.guy(cv, 500, 640, 0.95, t, pose=pose, mouth="open" if caught else "flat", look=(0.8, -0.4), rim="#9fd3ff", rim_a=0.6)
    cv.restore()
    if end_mode:
        bx, by = 1060, 300
        ball(cv, bx, by, rot=t * 4)
        return
    bx, by, k = ball_flight(t, 0.0, tc, (1060, 300), CATCH, h=160)
    if not caught:
        for i in range(1, 6):   # шлейф
            px, py, _ = ball_flight(t - i * 0.03, 0.0, tc, (1060, 300), CATCH, h=160)
            cv.drawCircle(px, py, 34 - i * 4, paint("#ffffff", 0.12 * (6 - i)))
        ball(cv, bx, by, rot=t * 9)
    else:
        ball(cv, CATCH[0] - 10, CATCH[1] - 30, rot=0)
        G.speed_lines(cv, CATCH[0], CATCH[1], t, n=26, c="#ffffff", a=0.5 * (1 - lin(t, tc, tc + 0.4)), r0=80)
    comic(cv, "ХЛОП!", 820, 330, t, tc, size=96, c=WHITE, rot=0.12, dur=0.8)
    ring(cv, *CATCH, t, tc, dur=0.4, max_r=600, c=GOLD, width=5)


def s_think(cv, t, lt):
    """B: «даже подумать не успел» — пузырь мысли с загрузкой."""
    cv.save()
    cam(cv, 1.0 + 0.03 * lt, 540, 900)
    yard(cv, t)
    C.guy_head(cv, 520, 1500, 2.6, t, mouth="open", wide=1.0, look=(0, -0.6), rim="#9fd3ff")
    cv.restore()
    a = ease_out(lin(t, cap(3) + 0.1, cap(3) + 0.3))
    for i, (x, y, r) in enumerate(((640, 700, 14), (700, 640, 22))):
        cv.drawCircle(x, y, r, paint("#eef2f8", a))
    cv.drawOval(skia.Rect(600, 390, 980, 600), paint("#eef2f8", a))
    cv.drawOval(skia.Rect(600, 390, 980, 600), paint(C.OUT, a, stroke=5))
    for k in range(8):
        ang = k / 8 * 6.283 + t * 6
        cv.drawCircle(790 + math.cos(ang) * 40, 472 + math.sin(ang) * 40, 7, paint("#3a4256", a * (0.3 + 0.7 * (k / 8))))
    text(cv, "ДУМАЮ...", 790, 556, "osw", 30, "#3a4256", a, "c", shadow=0)
    for i, (qx, qy) in enumerate(((300, 520), (170, 660))):
        comic(cv, "?", qx, qy, t, w("УСПЕЛ") + i * 0.12, size=110, c=WHITE, rot=-0.15 * (1 - 2 * i))


def s_reveal(cv, t, lt):
    """C: «Это был Шаринган Итачи» — красная луна, вороны, кандзи."""
    cv.save()
    cam(cv, 1.0 + 0.015 * lt)
    red_night(cv, t, 640, 280)
    G.speed_lines(cv, 540, 820, t, n=60, c="#ffd0d0", a=0.2, r0=520)
    crows(cv, t, n=8, area=(0, 250, W, 760))
    spin = 40 + 360 * ease_in(lin(t, w("ШАРИНГАН"), w("ШАРИНГАН") + 0.8))
    C.itachi(cv, 540, 720, 0.98, t, spin=spin, eye_glow=0.8 + 0.6 * ease_out(lin(t, w("ИТАЧИ"), w("ИТАЧИ") + 0.2)))
    embers(cv, t, seed=4, n=26, c="#ff3a2a", area=(0, 500, W, H))
    cv.restore()
    rings(cv, 540, 600, t, w("ШАРИНГАН"), c="#ff4a4a", max_r=980, n=2, width=5)
    kanji_title(cv, t, w("ШАРИНГАН"))
    chip(cv, "NARUTO", 540, 1770, c="#ff6a6a", size=26, a=0.75 * ease_out(lin(t, cap(5) + 0.2, cap(5) + 0.5)))


def s_eyes(cv, t, lt):
    """D: крупно глаза Итачи, томоэ раскручиваются; «Я ПОКАЖУ КАК»."""
    cv.save()
    cam(cv, 1.0 + 0.03 * lt, 540, 900)
    bg_radial(cv, 540, 820, 1200, "#3a050b", "#020001", mid="#160204")
    spin = 90 * t + 400 * ease_in(lin(t, w("ПРОКАЧАТЬ"), w("ПРОКАЧАТЬ") + 0.6))
    C.itachi_head(cv, 540, 1560, 6.4, t, spin=spin, eye_glow=0.35, collar=True, rim_a=0.3)
    cv.restore()
    # лицо в тени: свет только на глазах
    cv.drawRect(skia.Rect(0, 0, W, H), paint(shader=linear(0, 0, 0, H, [col("#000000", 0.55), col("#000000", 0.0),
                                                                        col("#000000", 0.0), col("#120004", 0.78)],
                                                           [0.0, 0.3, 0.42, 0.62])))
    cv.drawRect(skia.Rect(0, 0, W, H), paint("#5a0010", 0.22, blend="mult"))
    for sx in (-1, 1):
        glow(cv, 540 + sx * 34 * 6.4, 1560 - 124 * 6.4, 150, "#ff2a2a", 0.35 + 0.25 * math.sin(t * 5))
    G.speed_lines(cv, 540, 770, t, n=40, c="#ff8a8a", a=0.25 * ease_out(lin(t, w("ПРОКАЧАТЬ"), w("ПРОКАЧАТЬ") + 0.2)),
                  r0=520)
    rings(cv, 540, 770, t, w("ПРОКАЧАТЬ"), c="#ff4a4a", max_r=900, n=2, width=4)


def enemy(cv, x, y, s, t, punch=0.0, a=1.0, c="#0b0d16", rim="#ff6a6a"):
    """силуэт противника сбоку (бьёт вправо)"""
    body = path_poly([(x - 70 * s, y), (x + 50 * s, y), (x + 70 * s, y + 380 * s), (x - 80 * s, y + 380 * s)], smooth=0.3)
    cv.drawPath(body, paint(c, a))
    cv.drawCircle(x, y - 80 * s, 70 * s, paint(c, a))
    for lx in (-40, 30):
        cv.drawPath(C.limb([(x + lx * s, y + 370 * s), (x + (lx + 20) * s, y + 560 * s), (x + (lx + 10) * s, y + 760 * s)],
                           [70 * s, 60 * s, 54 * s]), paint(c, a))
    reach = 120 + 330 * punch
    arm = C.limb([(x + 30 * s, y + 40 * s), (x + (40 + reach * 0.5) * s, y + 60 * s), (x + (40 + reach) * s, y + 40 * s)],
                 [60 * s, 54 * s, 50 * s])
    cv.drawPath(arm, paint(c, a))
    cv.drawCircle(x + (60 + reach) * s, y + 40 * s, 44 * s, paint(c, a))
    for p in (body, arm):
        cv.drawPath(p, paint(rim, 0.5 * a, stroke=4 * s))
    return (x + (60 + reach) * s, y + 40 * s)


def s_predict(cv, t, lt):
    """E: Итачи видит удар раньше — красный «призрак будущего» опережает кулак."""
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    red_night(cv, t, 560, 220)
    dark_overlay(cv, 0.25)
    t_pred = cap(9) + 0.15
    t_hit = w("НАНЁС")
    p_real = ease_in(lin(t, t_pred + 0.5, t_hit))
    p_ghost = ease_out(lin(t, t_pred, t_pred + 0.35))
    if p_ghost > 0:
        enemy(cv, 260, 760, 1.05, t, punch=p_ghost, a=0.35 * (1 - p_real), c="#ff2a3a", rim="#ffb0b0")
    fx, fy = enemy(cv, 260, 760, 1.05, t, punch=p_real)
    dodge = ease_out(lin(t, t_pred + 0.2, t_pred + 0.5))
    C.itachi(cv, 820 + 70 * dodge, 720, 0.86, t, spin=60 * t, eye_glow=1.2)
    cv.restore()
    chip(cv, "ПРЕДСКАЗАНИЕ", 300, 560, c=RED, size=40, a=p_ghost * (1 - lin(t, t_hit, t_hit + 0.3)))
    comic(cv, "МИМО!", 760, 520, t, t_hit, size=96, c=WHITE, rot=0.12, dur=0.9)
    ring(cv, 760, 800, t, t_pred, dur=0.4, max_r=500, c=RED, width=4)


def s_track(cv, t, lt):
    """F: глаз Шарингана ведёт сюрикен; пунктир — куда он полетит."""
    bg_radial(cv, 540, 900, 1200, "#2a0408", "#020001")
    spin = 120 * t
    C.sharingan_eye(cv, 540, 920, 280, rot=spin, glow_k=1.0)
    k = (lt * 0.7) % 1.0
    x0, y0, x1, y1 = 60, 520, 1020, 360
    sx, sy = x0 + (x1 - x0) * k * 0.55, y0 + (y1 - y0) * k * 0.55
    # предсказанная траектория
    for i in range(14):
        q = k * 0.55 + i * 0.035
        if q > 1:
            break
        cv.drawCircle(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, 6, paint(CYAN, 0.9 - i * 0.05))
    cv.save()
    cv.translate(sx, sy)
    cv.rotate(t * 900)
    star = path_poly([(math.cos(a_) * (46 if j % 2 == 0 else 14), math.sin(a_) * (46 if j % 2 == 0 else 14))
                      for j, a_ in enumerate([i * 6.283 / 8 for i in range(8)])])
    cv.drawPath(star, paint("#c8ced8"))
    cv.drawPath(star, paint(C.OUT, 1, stroke=4))
    cv.restore()
    cv.drawLine(540, 920, sx, sy, paint(RED, 0.5, stroke=3))
    title(cv, "НАПЕРЁД", t, w("НАПЕРЁД"), y=1560, size=150, tint=CYAN, glow_c=CYAN, grad=("#ffffff", "#b8e8ff"))


def s_you(cv, t, lt):
    """G: «и твой мозг делает то же самое»."""
    cv.save()
    cam(cv, 1.0 + 0.018 * lt)
    bg_radial(cv, 540, 820, 1200, "#2c3e6e", "#03050c", mid="#121c38")
    bokeh(cv, t, seed=5, n=16, colors=("#5ec8ff", "#9b7bff", "#ffffff"), a=0.18)
    C.guy(cv, 540, 800, 0.95, t, pose="idle", mouth="smile", rim="#9fd3ff", rim_a=0.75)
    cv.restore()
    k = ease_out(lin(t, w("МОЗГ"), w("МОЗГ") + 0.3))
    if k > 0:
        brain(cv, 540, 400, 0.55 * k, glow_k=1.0, c=CYAN)
        for i in range(5):
            q = (t * 1.5 + i / 5) % 1.0
            cv.drawCircle(540 + 30 * math.sin(i * 2.1), 470 + 60 * q, 5, paint(CYAN, 0.8 * (1 - q) * k))
    rings(cv, 540, 400, t, w("МОЗГ"), c=CYAN, max_r=600, n=2)
    title(cv, "У ТЕБЯ ТОЖЕ", t, w("ТВОЙ"), y=210, size=130, grad=("#ffffff", "#b8dcff"), tint=CYAN)


def s_signal(cv, t, lt):
    """H: сигнал от глаза до мозга — около 0,1 с."""
    bg_radial(cv, 540, 900, 1200, "#141e3a", "#020308")
    bokeh(cv, t, seed=11, n=12, colors=("#5ec8ff", "#ff6fae"), a=0.13)
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    # профиль головы
    head = path_poly([(260, 1300), (250, 1100), (220, 1040), (260, 980), (240, 900), (300, 700), (480, 600), (700, 620),
                      (860, 760), (880, 1000), (820, 1200), (760, 1320)], smooth=0.8)
    cv.drawPath(head, paint("#1a2440", 0.9))
    cv.drawPath(head, paint("#8fb3ff", 0.6, stroke=5))
    brain(cv, 620, 800, 1.0, glow_k=0.3, c="#c8b8ff")
    # глаз
    cv.drawOval(skia.Rect(270, 880, 350, 930), paint("#f8f2ec"))
    cv.drawCircle(300, 905, 16, paint("#3a2418"))
    # путь сигнала
    path = [(330, 905), (430, 880), (560, 860), (700, 820), (790, 800)]
    cv.drawPath(path_poly(path, close=False, smooth=1), paint(GOLD, 0.35, stroke=10))
    t0 = cap(16) + 0.1
    k = ((t - t0) / 0.9) % 1.0 if t > t0 else 0
    seg = min(3, int(k * 4))
    q = k * 4 - seg
    px = path[seg][0] + (path[seg + 1][0] - path[seg][0]) * q
    py = path[seg][1] + (path[seg + 1][1] - path[seg][1]) * q
    G.photon(cv, px, py, r=12, c="#ffd27a")
    cv.restore()
    v = 0.1 * ease_out(lin(t, w("ОКОЛО"), w("СЕКУНДЫ") + 0.2))
    a = ease_out(lin(t, w("ОКОЛО") - 0.1, w("ОКОЛО") + 0.1))
    text(cv, f"{v:.3f} С".replace(".", ","), 540, 330, "osw", 140, WHITE, a, "c", grad=("#ffffff", "#ffe3a0"), ca=3,
         glow_c=GOLD, glow_r=14)
    chip(cv, "ОТ ГЛАЗА ДО МОЗГА", 540, 470, c=GOLD, size=40, a=ease_out(lin(t, cap(16), cap(16) + 0.2)))
    rings(cv, 540, 330, t, w("СЕКУНДЫ") + 0.2, c=GOLD, max_r=600, n=1)


def s_past(cv, t, lt):
    """I: «ты всегда видишь прошлое» — мяч «сейчас» впереди, «что видишь» позади."""
    yard(cv, t, lit=0.85)
    dark_overlay(cv, 0.15)
    k = 0.25 + 0.5 * ease_io(lin(t, cap(20), cap(22)))
    x = 60 + 960 * k
    y = 1100 - 380 * math.sin(k * math.pi)
    lag = 0.17
    xg = 60 + 960 * max(0, k - lag)
    yg = 1100 - 380 * math.sin(max(0, k - lag) * math.pi)
    for i in range(1, 6):
        q = k - lag * i / 6
        cv.drawCircle(60 + 960 * q, 1100 - 380 * math.sin(q * math.pi), 8, paint("#ffffff", 0.25))
    ball(cv, xg, yg, r=62, ghost=True)
    glow(cv, x, y, 200, GREEN, 0.35)
    ball(cv, x, y, r=62, rot=t * 8)
    chip(cv, "НА САМОМ ДЕЛЕ", x + 40, y - 120, c=GREEN, size=36)
    chip(cv, "ТЫ ВИДИШЬ", xg - 40, yg + 120, c=RED, size=36)
    chip(cv, "ЗАДЕРЖКА 0,1 С", 540, 400, c=RED, size=40, a=ease_out(lin(t, cap(20) + 0.2, cap(20) + 0.4)))
    C.guy_head(cv, 170, 1900, 1.5, t, look=(0.7, -0.8), mouth="flat", rim="#9fd3ff")
    title(cv, "ПРОШЛОЕ", t, w("ПРОШЛОЕ"), y=230, size=160, c="#ffd6de", grad=("#ffffff", "#ff9ab0"), tint=RED,
          glow_c="#ff5a7a", shake=2.0)


def s_future(cv, t, lt):
    """J: «мозг дорисовывает будущее» — пунктир траектории вперёд."""
    yard(cv, t, lit=0.85)
    dark_overlay(cv, 0.15)
    k = 0.15 + 0.35 * ease_io(lin(t, cap(22), cap(25) + 0.6))
    x = 60 + 960 * k
    y = 1100 - 380 * math.sin(k * math.pi)
    pk = ease_out(lin(t, w("БУДУЩЕЕ") - 0.1, w("БУДУЩЕЕ") + 0.4))
    for i in range(int(20 * pk)):
        q = k + (i + 1) * 0.03
        if q > 1:
            break
        px, py = 60 + 960 * q, 1100 - 380 * math.sin(q * math.pi)
        cv.drawCircle(px, py, 9, paint(CYAN, 0.9 - i * 0.035))
    if pk > 0.5:
        q = min(1.0, k + 0.3)
        tx, ty = 60 + 960 * q, 1100 - 380 * math.sin(q * math.pi)
        cv.drawCircle(tx, ty, 74, paint(CYAN, 0.9, stroke=6))
        ball(cv, tx, ty, r=62, ghost=True)
        chip(cv, "ЧЕРЕЗ МИГ", tx, ty - 130, c=CYAN, size=34, scale=pop(t, w("БУДУЩЕЕ") + 0.2))
    ball(cv, x, y, r=62, rot=t * 8)
    C.guy_head(cv, 170, 1900, 1.5, t, look=(0.7, -0.8), mouth="smile", rim="#9fd3ff", eye_glow=pk, glow_c=CYAN)
    title(cv, "БУДУЩЕЕ", t, w("БУДУЩЕЕ"), y=230, size=160, tint=CYAN, glow_c=CYAN, grad=("#ffffff", "#b8e8ff"))
    rings(cv, 220, 1580, t, w("БУДУЩЕЕ"), c=CYAN, max_r=600, n=2)


def s_clock(cv, t, lt):
    """K: хроностазис — первая секунда на часах «замирает»."""
    bg_radial(cv, 540, 900, 1200, "#1a1030", "#04020a")
    bokeh(cv, t, seed=15, n=12, colors=("#9b7bff", "#5ec8ff"), a=0.13)
    cx, cy, R = 540, 880, 330
    cv.save()
    cam(cv, 1.0 + 0.02 * lt, cx, cy)
    cv.drawCircle(cx, cy, R + 24, paint("#2a2440"))
    cv.drawCircle(cx, cy, R, paint(shader=radial(cx, cy - 80, R * 1.3, [col("#c9c2b4"), col("#8f887c")])))
    cv.drawCircle(cx, cy, R, paint(C.OUT, 1, stroke=10))
    for k in range(60):
        ang = k / 60 * 6.283
        L = 40 if k % 5 == 0 else 16
        cv.drawLine(cx + math.cos(ang) * (R - 14), cy + math.sin(ang) * (R - 14), cx + math.cos(ang) * (R - 14 - L),
                    cy + math.sin(ang) * (R - 14 - L), paint("#20263a", 1, stroke=6 if k % 5 == 0 else 3))
    # секундная стрелка: первая секунда «длиннее» (стоит 1,4 с), дальше — по секунде
    t0 = cap(26) + 0.1
    el = max(0.0, t - t0)
    sec = 0 if el < 1.4 else 1 + int(el - 1.4)
    ang = math.radians(-90 + sec * 6)
    cv.drawLine(cx, cy, cx + math.cos(ang) * (R - 40), cy + math.sin(ang) * (R - 40), paint("#e01e2a", 1, stroke=14))
    cv.drawCircle(cx, cy, 24, paint("#e01e2a"))
    if el < 1.4 and t > t0:
        glow(cv, cx, cy - R * 0.6, 160, "#ff3a3a", 0.5)
    cv.restore()
    # шкала: первая секунда «растягивается», дальше обычные
    k = ease_out(lin(t, w("ДЛИННЕЕ"), w("ДЛИННЕЕ") + 0.4))
    x = 120
    for i in range(4):
        L = 160 + (180 * k if i == 0 else 0)
        c = GOLD if i == 0 else "#8fa0c8"
        cv.drawRoundRect(skia.Rect(x, 1420, x + L - 12, 1462), 21, 21, paint(c))
        text(cv, f"{i + 1} С", x + (L - 12) / 2, 1510, "osw", 34, c, 1, "c", shadow=0.4)
        x += L
    kb = ease_out(lin(t, w("ЗАДНИМ"), w("ЗАДНИМ") + 0.3))
    if kb > 0:
        cv.drawRoundRect(skia.Rect(120, 1420, 120 + 180 * kb, 1462), 21, 21, paint(CYAN))
        text(cv, "ДОРИСОВАНО", 210, 1580, "osw", 38, CYAN, kb, "c", shadow=0.4)
    chip(cv, "ХРОНОСТАЗИС", 540, 400, c="#c8b8ff", size=44, a=ease_out(lin(t, cap(27), cap(27) + 0.2)))
    title(cv, "ДЛИННЕЕ", t, w("ДЛИННЕЕ"), y=230, size=150, tint=CYAN, glow_c=CYAN, grad=("#ffffff", "#b8e8ff"))


def baseball_field(cv, t):
    bg_radial(cv, 540, 900, 1300, "#0e2a1a", "#020604", mid="#06140c")
    cv.drawRect(skia.Rect(0, 1080, W, H), paint(shader=linear(0, 1080, 0, H, [col("#1d4a2c"), col("#06140c")])))
    for i in range(6):
        cv.drawLine(0, 1080 + i * i * 14, W, 1080 + i * i * 14, paint("#2a6a3e", 0.4, stroke=3))
    glow(cv, 540, 60, 700, "#e8f4ff", 0.4)
    # питчер (слева) и отбивающий (справа) — силуэты
    for x, flip in ((120, 1), (930, -1)):
        cv.drawCircle(x, 860, 40, paint("#0a0d16"))
        body = path_poly([(x - 40, 900), (x + 40, 900), (x + 46, 1080), (x - 46, 1080)], smooth=0.3)
        cv.drawPath(body, paint("#0a0d16"))
        cv.drawPath(body, paint("#9fd3ff", 0.4, stroke=3))
    cv.drawLine(930, 900, 860, 760, paint("#c89a5a", 1, stroke=14))   # бита


def s_pitch(cv, t, lt):
    """L: 150 км/ч, дистанция 18,4 м."""
    baseball_field(cv, t)
    k = ((lt / 1.1) % 1.0)
    x = 170 + 700 * k
    ball(cv, x, 900 - 40 * math.sin(k * math.pi), r=22, rot=t * 20)
    for i in range(1, 6):
        cv.drawCircle(x - i * 26, 900 - 40 * math.sin(max(0, k - i * 0.03) * math.pi), 22 - i * 3,
                      paint("#ffffff", 0.12 * (6 - i)))
    cv.drawLine(170, 1150, 900, 1150, paint(GOLD, 0.8, stroke=4))
    for xx in (170, 900):
        cv.drawLine(xx, 1130, xx, 1170, paint(GOLD, 0.8, stroke=4))
    text(cv, "18,4 М", 535, 1200, "osw", 50, "#ffe3a0", 1, "c", shadow=0.6)
    v = 150 * ease_out(lin(t, w("СТА"), w("ЧАС") + 0.2))
    text(cv, f"{v:.0f} КМ/Ч", 540, 330, "osw", 140, WHITE, ease_out(lin(t, w("СТА") - 0.1, w("СТА") + 0.1)), "c",
         grad=("#ffffff", "#ffe3a0"), ca=3, glow_c=GOLD, glow_r=14)
    chip(cv, "БЕЙСБОЛ", 540, 470, c=GREEN, size=40)


def s_timeline(cv, t, lt):
    """M: 0,44 с полёта, на решение < 0,2 с."""
    baseball_field(cv, t)
    dark_overlay(cv, 0.4)
    t0 = cap(35) - 0.1
    k = ease_io(lin(t, t0, t0 + 1.2))
    v = 0.44 * k
    text(cv, f"{v:.2f} С".replace(".", ","), 540, 330, "osw", 160, WHITE, 1, "c", grad=("#ffffff", "#ffe3a0"), ca=4,
         glow_c=GOLD, glow_r=16)
    x0, x1, y = 120, 960, 760
    cv.drawRoundRect(skia.Rect(x0, y, x1, y + 50), 25, 25, paint("#1a2236"))
    cv.drawRoundRect(skia.Rect(x0, y, x0 + (x1 - x0) * k, y + 50), 25, 25, paint(GOLD))
    text(cv, "ПОЛЁТ МЯЧА", x0, y - 40, "osw", 36, "#ffe3a0", 1, "l", shadow=0.4)
    kd = ease_out(lin(t, w("РЕШЕНИЕ") - 0.1, w("РЕШЕНИЕ") + 0.3))
    if kd > 0:
        xd = x0 + (x1 - x0) * (0.24 / 0.44)
        cv.drawRoundRect(skia.Rect(x0, y + 120, x0 + (xd - x0) * kd, y + 170), 25, 25, paint(RED))
        cv.drawRoundRect(skia.Rect(x0, y + 120, x0 + (xd - x0) * kd, y + 170), 25, 25,
                         paint(RED, 0.5, stroke=16, blur=10, blend="screen"))
        text(cv, "НА РЕШЕНИЕ < 0,2 С", x0, y + 240, "osw", 44, "#ffc0c8", kd, "l", shadow=0.5)
    rings(cv, 540, 330, t, t0 + 1.2, c=GOLD, max_r=600, n=1)


def s_nopredict(cv, t, lt):
    """N: «без предсказания не успеть» — реакция длиннее остатка полёта."""
    bg_radial(cv, 540, 900, 1200, "#141e3a", "#020308")
    x0, x1 = 120, 960
    rows = [("РЕАКЦИЯ", 1.15, RED, cap(39)), ("С ПРЕДСКАЗАНИЕМ", 0.62, GREEN, cap(39) + 0.5)]
    cv.drawLine(x0 + (x1 - x0) * 0.75, 640, x0 + (x1 - x0) * 0.75, 1060, paint(WHITE, 0.8, stroke=4))
    text(cv, "МЯЧ У БИТЫ", x0 + (x1 - x0) * 0.75, 600, "osw", 36, WHITE, 1, "c", shadow=0.4)
    for i, (lab, L, c, ts) in enumerate(rows):
        y = 720 + i * 200
        k = ease_out(lin(t, ts, ts + 0.5))
        cv.drawRoundRect(skia.Rect(x0, y, x0 + (x1 - x0) * min(1.0, L * 0.75) * k, y + 56), 28, 28, paint(c))
        text(cv, lab, x0, y - 34, "osw", 38, c, 1, "l", shadow=0.4)
        if k >= 1:
            if L > 1:
                G.cross(cv, 1000, y + 28, 1.3, RED)
            else:
                G.check(cv, 1000, y + 28, 1.3, GREEN)
    title(cv, "НЕ УСПЕТЬ", t, w("УСПЕТЬ"), y=230, size=150, c="#ffd6de", grad=("#ffffff", "#ff9ab0"), tint=RED,
          glow_c="#ff5a7a", shake=3.0)


def s_sleepy(cv, t, lt):
    """O: «не поспи сутки — реакция как у пьяного»: двоится, тяжёлые веки."""
    k = ease_io(lin(t, cap(41) + 0.2, w("ПЬЯНОГО") + 0.3))
    off = 26 * k * (0.7 + 0.3 * math.sin(t * 3))
    for i, (dx, a) in enumerate(((-off, 0.45 * k), (off, 1.0))):
        cv.save()
        cv.translate(dx, 0)
        cam(cv, 1.04 + 0.02 * lt)
        bg_radial(cv, 540, 820, 1200, "#2a2a40", "#05050a", mid="#14141f")
        C.guy(cv, 540, 700, 0.95, t, pose="idle", sleepy=0.3 + 0.6 * k, mouth="flat", rim="#8f8fb0", rim_a=0.4)
        cv.restore()
        if i == 0:
            dark_overlay(cv, 0.55)
    hud_card(cv, 140, 230, 800, 200, c=RED if k > 0.5 else "#c8d6ff", title_s="БЕЗ СНА: 24 Ч")
    bar(cv, 190, 330, 700, 24, 0.3 + 0.7 * k, RED)
    text(cv, "ВРЕМЯ РЕАКЦИИ", 190, 390, "osw", 30, "#ffc0c8", 1, "l", shadow=0)
    title(cv, "КАК ПЬЯНЫЙ", t, w("ПЬЯНОГО"), y=1560, size=140, c="#ffd6de", grad=("#ffffff", "#ff9ab0"), tint=RED,
          glow_c="#ff5a7a", shake=4.0, extrude=6, ex_col="#5a0a1a")


def s_howto(cv, t, lt):
    """P: «Как прокачать Шаринган?» — Итачи, вороны, красная луна."""
    cv.save()
    cam(cv, 1.0 + 0.015 * lt)
    red_night(cv, t, 760, 320)
    G.speed_lines(cv, 540, 900, t, n=70, c="#ffd0d0", a=0.2, r0=560)
    crows(cv, t, seed=23, n=10, area=(0, 420, W, 980))
    C.itachi(cv, 540, 820, 0.92, t, spin=200 * t, eye_glow=1.3, hand_up=1.0)
    embers(cv, t, seed=9, n=40, c="#ff3a2a", area=(0, 500, W, H))
    cv.restore()
    a1 = ease_out(lin(t, cap(44) + 0.05, cap(44) + 0.2))
    text(cv, "КАК ПРОКАЧАТЬ", 540, 120, "osw", 50, "#e8d0d0", a1, "c", tracking=6, shadow=0.7)
    title(cv, "ШАРИНГАН", t, w("ШАРИНГАН", 2), y=230, size=150, tint=RED, glow_c="#ff6a6a", grad=("#ffffff", "#ffc8c8"))
    rings(cv, 540, 690, t, w("ШАРИНГАН", 2), c="#ff4a4a", max_r=950, n=2)


def s_tip1(cv, t, lt):
    """Q: совет 1 — смотри на корпус: плечи и бёдра подсвечены, руки серые."""
    s = 0.95
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    yard(cv, t, lit=0.7)
    C.guy(cv, 540, 640, s, t, pose="guard", mouth="flat", rim="#ff8a8a", rim_a=0.4)
    cv.restore()
    k = ease_out(lin(t, w("КОРПУС") - 0.1, w("КОРПУС") + 0.3))
    Z = 1.04 + 0.02 * lt

    def P_(px, py):
        return (540 + (540 + px * s - 540) * Z, 960 + (640 + py * s - 960) * Z)
    for (px, py) in ((-150, 40), (150, 40), (-140, 470), (140, 470)):
        x, y = P_(px, py)
        glow(cv, x, y, 140, GOLD, 0.6 * k)
        cv.drawCircle(x, y, 46 * k, paint(GOLD, 1, stroke=5))
    for (px, py) in ((-110, 40), (110, 40)):
        x, y = P_(px, py - 20)
        cv.drawCircle(x, y, 60, paint("#8a90a0", 0.5 * k, stroke=4))
    chip(cv, "ПЛЕЧИ", P_(-150, 40)[0] - 40, P_(-150, 40)[1] - 90, c=GOLD, size=32, a=k)
    chip(cv, "БЁДРА", P_(150, 470)[0] + 40, P_(150, 470)[1] + 80, c=GOLD, size=32, a=k)
    tips_badge(cv, t, 1, "СМОТРИ НА КОРПУС", RED, cap(46))


def s_tip1b(cv, t, lt):
    """R: плечи и бёдра стартуют раньше рук — две полосы времени."""
    bg_radial(cv, 540, 900, 1200, "#2a0a14", "#030104")
    x0 = 120
    rows = [("ПЛЕЧИ И БЁДРА", 0.0, GOLD, cap(48)), ("РУКИ", 0.32, "#8a90a0", cap(48) + 0.35)]
    for i, (lab, st, c, ts) in enumerate(rows):
        y = 760 + i * 220
        k = ease_out(lin(t, ts, ts + 0.5))
        xs = x0 + 840 * st
        cv.drawRoundRect(skia.Rect(xs, y, xs + (840 - 840 * st) * k * 0.7 + 40, y + 60), 30, 30, paint(c))
        text(cv, lab, x0, y - 36, "osw", 40, c, 1, "l", shadow=0.4)
    cv.drawLine(x0, 1120, x0 + 840, 1120, paint(WHITE, 0.6, stroke=3))
    text(cv, "ВРЕМЯ", x0 + 790, 1160, "osw", 32, WHITE, 0.7, "r", shadow=0)
    cv.drawPath(path_poly([(x0 + 840, 1120), (x0 + 816, 1108), (x0 + 816, 1132)]), paint(WHITE, 0.6))
    title(cv, "РАНЬШЕ", t, w("РАНЬШЕ"), y=300, size=170, tint=GOLD, glow_c=GOLD, grad=("#ffffff", "#ffe3a0"))
    tips_badge(cv, t, 1, "СМОТРИ НА КОРПУС", RED, -10)


def hoop(cv, x, y, s=1.0):
    cv.drawRect(skia.Rect(x - 120 * s, y - 200 * s, x + 120 * s, y - 20 * s), paint("#e8eef8", 0.9))
    cv.drawRect(skia.Rect(x - 120 * s, y - 200 * s, x + 120 * s, y - 20 * s), paint(C.OUT, 1, stroke=6))
    cv.drawRect(skia.Rect(x - 50 * s, y - 120 * s, x + 50 * s, y - 40 * s), paint("#d62828", 1, stroke=5))
    cv.drawOval(skia.Rect(x - 70 * s, y - 20 * s, x + 70 * s, y + 10 * s), paint("#ff6a1a", 1, stroke=8))
    for i in range(7):
        xx = x - 60 * s + i * 20 * s
        cv.drawLine(xx, y, xx + 8 * s, y + 90 * s, paint("#f4f0ea", 0.8, stroke=3))


def s_tip2(cv, t, lt):
    """S: совет 2 — тихий взгляд: взгляд задержан на кольце, таймер фиксации."""
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    yard(cv, t, lit=0.8)
    hoop(cv, 700, 480)
    C.guy_back(cv, 400, 1200, 0.72, t, rim="#8fb3ff", rim_a=0.55)
    cv.restore()
    a = ease_out(lin(t, cap(51) + 0.2, cap(51) + 0.4))
    cv.drawLine(400, 1080, 700, 480, paint(CYAN, 0.8 * a, stroke=4))
    for r_, al in ((70, 0.9), (110, 0.5)):
        cv.drawCircle(700, 480, r_, paint(CYAN, al * a, stroke=4))
    hold = max(0.0, t - (cap(51) + 0.3))
    chip(cv, f"ВЗГЛЯД: {min(hold, 2.0):.1f} С".replace(".", ","), 760, 700, c=CYAN, size=40, a=a)
    tips_badge(cv, t, 2, "ТИХИЙ ВЗГЛЯД", CYAN, cap(51))


def s_tip2b(cv, t, lt):
    """T: бросок после фиксации — мяч в кольце."""
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    yard(cv, t, lit=0.8)
    hoop(cv, 700, 480)
    C.guy_back(cv, 400, 1200, 0.72, t, rim="#8fb3ff", rim_a=0.55)
    cv.restore()
    t0, t1 = cap(53) + 0.1, w("БРОСКОМ") + 0.2
    if t < t1 + 0.6:
        bx, by, k = ball_flight(t, t0, t1, (420, 900), (700, 470), h=330)
        if k < 1 or t < t1 + 0.6:
            yy = by if t < t1 else 470 + 260 * ease_in(lin(t, t1, t1 + 0.6))
            ball(cv, bx if t < t1 else 700, yy, r=34, rot=t * 8)
    if t > t1:
        G.check(cv, 880, 400, 1.5 * pop(t, t1), GREEN)
        comic(cv, "ЧИСТО!", 380, 420, t, t1, size=90, c=WHITE, rot=-0.12, dur=1.0)
    ring(cv, 700, 480, t, t1, dur=0.45, max_r=600, c=GREEN, width=5)
    tips_badge(cv, t, 2, "ТИХИЙ ВЗГЛЯД", CYAN, -10)


def s_tip3(cv, t, lt):
    """U: совет 3 — высыпайся: спит, над головой мозг «прокручивает» траектории."""
    bg_radial(cv, 540, 900, 1300, "#101a34", "#020308")
    # окно с луной
    cv.drawRect(skia.Rect(720, 250, 1000, 540), paint("#0a1430"))
    G.moon(cv, 880, 360, 46, a=0.8)
    cv.drawRect(skia.Rect(720, 250, 1000, 540), paint("#2a3a60", 1, stroke=12))
    cv.drawLine(860, 250, 860, 540, paint("#2a3a60", 1, stroke=8))
    # кровать сверху: подушка, голова, одеяло до подбородка
    cv.drawRoundRect(skia.Rect(180, 600, 900, 1230), 40, 40, paint("#1c2648"))
    cv.drawRoundRect(skia.Rect(180, 600, 900, 1230), 40, 40, paint(C.OUT, 1, stroke=6))
    cv.drawRoundRect(skia.Rect(300, 630, 780, 800), 60, 60, paint("#dfe6f2"))
    cv.drawRoundRect(skia.Rect(300, 630, 780, 800), 60, 60, paint(C.OUT, 1, stroke=5))
    C.guy_head(cv, 540, 930, 0.95, t, eyes_closed=(True, True), mouth="flat", rim="#7fb8ff", blink=False)
    blanket = path_poly([(190, 900), (540, 870), (890, 900), (890, 1220), (190, 1220)], smooth=0.3)
    cv.drawPath(blanket, paint("#3a5a9a"))
    cv.drawPath(blanket, paint(C.OUT, 1, stroke=6))
    for i in range(4):
        cv.drawLine(230 + i * 180, 960, 300 + i * 180, 1200, paint("#2c477e", 1, stroke=5))
    for i in range(3):
        ph = (t * 0.6 + i * 0.33) % 1.0
        text(cv, "Z", 660 + i * 40 + ph * 60, 680 - ph * 180, "monti", 50 + i * 16, "#c8d6ff", 1 - ph, "c", shadow=0)
    k = ease_out(lin(t, cap(55), cap(55) + 0.3))
    brain(cv, 330, 400, 0.6, glow_k=k, c=GREEN, a=max(0.35, k))
    if k > 0:
        for i in range(3):
            q = (t * 0.8 + i / 3) % 1.0
            x = 180 + 300 * q
            y = 400 - 100 * math.sin(q * math.pi)
            ball(cv, x, y - 40, r=16, a=k * (1 - abs(q - 0.5)))
    tips_badge(cv, t, 3, "ВЫСЫПАЙСЯ", GOLD, cap(54))


def s_tip3b(cv, t, lt):
    """V: «мозг учится предсказывать во сне» — связи крепнут."""
    bg_radial(cv, 540, 900, 1200, "#0e1a2a", "#010206")
    bokeh(cv, t, seed=19, n=14, colors=("#7cffb0", "#5ec8ff"), a=0.14)
    k = ease_io(lin(t, cap(56), cap(56) + 1.2))
    r_ = G.rnd(31)
    nodes = [(170 + (i % 4) * 247 + r_.uniform(-70, 70), 560 + (i // 4) * 190 + r_.uniform(-50, 50)) for i in range(16)]
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            d = math.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1])
            if d < 330:
                cv.drawLine(*nodes[i], *nodes[j], paint(mix("#3a4a6a", GREEN, k), 0.4 + 0.5 * k, stroke=2 + 6 * k))
    for x, y in nodes:
        glow(cv, x, y, 60, GREEN, 0.4 * k)
        cv.drawCircle(x, y, 12, paint(mix("#8fa0c8", GREEN, k)))
    chip(cv, "СОН = ТРЕНИРОВКА", 540, 1380, c=GREEN, size=44, a=ease_out(lin(t, w("СНЕ"), w("СНЕ") + 0.2)))
    title(cv, "ПРЕДСКАЗЫВАТЬ", t, w("ПРЕДСКАЗЫВАТЬ"), y=260, size=120, tint=GREEN, glow_c=GREEN,
          grad=("#ffffff", "#c8ffe0"))
    tips_badge(cv, t, 3, "ВЫСЫПАЙСЯ", GOLD, -10)


# ============================================================================ таймлайн
SHOTS = [
    (0.0, lambda cv, t, lt: s_hook(cv, t, lt), "none"),
    (cap(3), s_think, "flash"),
    (cap(5), s_reveal, "impact"),
    (cap(7), s_eyes, "flash"),
    (cap(9), s_predict, "whip"),
    (cap(12), s_track, "flash"),
    (cap(14), s_you, "white"),
    (cap(16), s_signal, "dissolve"),
    (cap(20), s_past, "flash"),
    (cap(22), s_future, "flash"),
    (cap(26), s_clock, "whip"),
    (cap(32), s_pitch, "white"),
    (cap(35), s_timeline, "flash"),
    (cap(39), s_nopredict, "flash"),
    (cap(41), s_sleepy, "whip"),
    (cap(44), s_howto, "white"),
    (cap(46), s_tip1, "whip"),
    (cap(48), s_tip1b, "flash"),
    (cap(51), s_tip2, "whip"),
    (cap(53), s_tip2b, "flash"),
    (cap(54), s_tip3, "whip"),
    (cap(56), s_tip3b, "dissolve"),
    (cap(57), lambda cv, t, lt: s_hook(cv, t, lt, end_mode=True), "whip"),
]

EXTRA_WHITE = []
INVERT = [cap(5), w("СУТКИ")]


def shot_at(t):
    idx = 0
    for i, (st, _, _) in enumerate(SHOTS):
        if t >= st:
            idx = i
    return idx


def overlays(cv, t):
    hook = t < cap(5) or t >= w("КОГДА") - 0.25
    if hook:
        if t < cap(5):
            a, k = 1.0 - lin(t, cap(5) - 0.08, cap(5)), 1.0
        else:
            a, k = 1.0, ease_out(lin(t, w("КОГДА") - 0.25, w("КОГДА")))
        text(cv, "ШАРИНГАН", 540, 170, "osw", 132, WHITE, a * k, "c", tracking=4, ca=4, glow_c="#ff7a7a",
             glow_r=14, grad=("#ffffff", "#ffd0d0"), scale=1.15 - 0.15 * k, blur=(1 - k) * 8)
        w_ = G.text_w("УЖЕ В ТВОЁМ МОЗГЕ", "osw", 44, 2) + 50
        r = skia.RRect.MakeRectXY(skia.Rect(540 - w_ / 2, 258, 540 + w_ / 2, 322), 12, 12)
        cv.drawRRect(r, paint("#070a14", 0.6 * a * k))
        cv.drawRRect(r, paint("#dfe8f5", 0.9 * a * k, stroke=2.4))
        text(cv, "УЖЕ В ТВОЁМ МОЗГЕ", 540, 290, "osw", 44, "#eef4ff", a * k, "c", tracking=2, shadow=0)
    age = t - LOOP_EV if t >= LOOP_EV - 0.001 else t + (T_END - LOOP_EV)
    if 0 <= age < 0.5:
        ring(cv, 1060, 300, age, 0.0, dur=0.5, max_r=760, c=WHITE, width=5)
    text(cv, "Igor", 540, 1640, "cav", 64, WHITE, 0.15, "c", shadow=0)


def captions(cv, t):
    ci = None
    for i, c in enumerate(CAPS):
        if c["t0"] - 0.02 <= t < c["t1"] - 0.02:
            ci = i
    if ci is None:
        return
    ws = [x for x in WORDS if x["cap"] == ci]
    size = 62
    gap = 18
    widths = [G.text_w(x["text"], "mont", size) for x in ws]
    total = sum(widths) + gap * (len(ws) - 1)
    sc = min(1.0, 980 / total) if total else 1.0
    x = 540 - total * sc / 2
    y = 1300
    for wd, wi in zip(ws, widths):
        if t >= wd["t"] - 0.02:
            k = lin(t, wd["t"] - 0.02, wd["t"] + 0.05)
            a = 0.35 + 0.65 * k
            c = G.KEY.get(wd["color"], WHITE)
            text(cv, wd["text"], x, y, "mont", size * sc * (1.08 - 0.08 * ease_out(k)), c, a, "l", shadow=0.85,
                 outline=size * 0.06 * sc, ocol="#05060a")
        elif wd["t"] - t < 0.35:
            text(cv, wd["text"], x, y, "mont", size * sc, "#9aa3b8", 0.22, "l", shadow=0.0)
        x += (wi + gap) * sc


# ============================================================================ звук
SFX = [
    (0.0, "whoosh", 0.4),
    (w("ПОЙМАЛ"), "hit", 0.6, 0.8),
    (w("ПОЙМАЛ"), "pop", 0.5),
    (w("УСПЕЛ"), "pop", 0.35),
    (w("УСПЕЛ") + 0.12, "pop", 0.35),
    (w("НАНЁС"), "whoosh", 0.7),
    (cap(9) + 0.15, "shimmer", 0.8, 2349),
    (w("БРОСКОМ") + 0.2, "hit", 0.4, 0.6),
    (w("ПЬЯНОГО"), "boom", 0.4),
]
for _t, _f in ((w("ШАРИНГАН"), 1760), (w("ИТАЧИ"), 2093), (w("МОЗГ"), 1568), (w("СЕКУНДЫ") + 0.2, 1760),
               (w("БУДУЩЕЕ"), 2093), (w("ДЛИННЕЕ"), 1318), (w("ШАРИНГАН", 2), 1760), (w("РАНЬШЕ", 2), 2093),
               (w("ПРЕДСКАЗЫВАТЬ"), 1568)):
    SFX += [(_t, "shimmer", 1.0, _f), (_t, "hit", 0.25, 0.5)]
_t0 = cap(26) + 0.1
SFX += [(_t0 + 1.4 + k, "tick", 3.0) for k in range(3)]
TICKS = [(w("ОКОЛО"), w("СЕКУНДЫ") + 0.2), (w("СТА"), w("ЧАС") + 0.2), (cap(35) - 0.1, cap(35) + 1.1)]
