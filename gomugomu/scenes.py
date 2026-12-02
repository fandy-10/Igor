"""26 планов ролика «Гому-гому Луффи». Каждый план: функция draw(cv, t, lt).

Время ключевых событий — из build/words.json: w("СЛОВО", n) — старт n-го слова, cap(i) — старт экрана субтитров.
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


# ============================================================================ фоны и общие элементы
def gym(cv, t, scale_on=True, lit=1.0):
    """Зал: стена, ростомер справа, мат, конус света сверху."""
    bg_radial(cv, 540, 760, 1300, mix("#0b0f1c", "#283a62", lit), "#03050a", mid=mix("#06080f", "#121b33", lit))
    cv.drawRect(skia.Rect(0, 1470, W, H), paint(shader=linear(0, 1470, 0, H, [col("#1a2036"), col("#05060c")])))
    cv.drawLine(0, 1470, W, 1470, paint("#3a4a72", 0.8, stroke=4))
    mat = path_poly([(120, 1520), (960, 1520), (1040, 1720), (40, 1720)], smooth=0.1)
    cv.drawPath(mat, paint("#1c3a66", 0.9))
    cv.drawPath(mat, paint("#5a86c8", 0.6, stroke=4))
    beam = path_poly([(380, 0), (700, 0), (980, 1620), (100, 1620)])
    cv.drawPath(beam, paint(shader=linear(0, 0, 0, 1600, [col("#cfe0ff", 0.16 * lit), col("#cfe0ff", 0.0)]), blend="screen"))
    glow(cv, 540, 40, 420, "#e8f0ff", 0.5 * lit)
    if scale_on:
        x0 = 860
        cv.drawRect(skia.Rect(x0, 240, x0 + 90, 1470), paint("#e9e4d6", 0.9))
        cv.drawRect(skia.Rect(x0, 240, x0 + 90, 1470), paint("#0c0812", 1, stroke=4))
        for k in range(0, 61):
            y = 1470 - k * 20
            L = 60 if k % 5 == 0 else 28
            cv.drawLine(x0, y, x0 + L, y, paint("#20263a", 1, stroke=3 if k % 5 == 0 else 2))
            if k % 5 == 0 and k:
                text(cv, str(k), x0 + 84, y - 2, "osw", 26, "#20263a", 1, "r", shadow=0)
    bokeh(cv, t, seed=4, n=14, colors=("#5ec8ff", "#9b7bff", "#ffd27a"), a=0.15)


def jump_y(t, t0, dur=0.5, height=200):
    if t < t0 or t > t0 + dur:
        return 0.0
    u = (t - t0) / dur
    return -height * 4 * u * (1 - u)


def guy_jump(cv, t, x, y, s, t_jump=None, height=150, squat=0.0, pose="idle", **kw):
    """парень: присед (сжатие по Y от стоп), прыжок (смещение вверх)"""
    dy = jump_y(t, t_jump, 0.55, height) if t_jump is not None else 0.0
    feet = y + 1045 * s
    cv.save()
    cv.translate(0, dy)
    cv.translate(x, feet)
    cv.scale(1 + 0.07 * squat, 1 - 0.2 * squat)
    cv.translate(-x, -feet)
    C.guy(cv, x, y, s, t, pose=pose, **kw)
    cv.restore()
    # тень на полу
    sh = 1 - min(1, -dy / 400)
    cv.drawOval(skia.Rect(x - 170 * s * sh, feet - 18, x + 170 * s * sh, feet + 22), paint("#000000", 0.45 * sh))
    return dy


def sunset(cv, t, sun_y=760, sun_r=300, cx=540, width=W):
    """закат над морем (палитра Луффи)"""
    cv.drawRect(skia.Rect(0, 0, width, H), paint(shader=radial(cx, sun_y, 1300, [col("#ff8a3a"), col("#9a2a10"), col("#140402")], [0, 0.45, 1])))
    glow(cv, cx, sun_y, sun_r * 3, "#ffb36a", 0.5)
    cv.drawCircle(cx, sun_y, sun_r, paint(shader=radial(cx, sun_y - sun_r * 0.3, sun_r * 1.2,
                                                       [col("#fff4c8"), col("#ffd27a"), col("#ff9a4a")])))
    hy = sun_y + sun_r * 0.55
    cv.drawRect(skia.Rect(0, hy, width, H), paint(shader=linear(0, hy, 0, H, [col("#a83a1a"), col("#2a0a08"), col("#0a0204")])))
    for i in range(14):
        yy = hy + 20 + i * i * 6
        xs = (t * (40 + i * 8) + i * 97) % 300
        for k in range(-1, int(width / 300) + 2):
            x = k * 300 + xs
            cv.drawLine(x, yy, x + 120 + i * 6, yy, paint("#ffd29a", 0.25 * (1 - i / 14), stroke=3))
    # отражение солнца
    for i in range(10):
        yy = hy + 14 + i * 26
        ww = 200 - i * 12 + 30 * math.sin(t * 3 + i)
        cv.drawLine(cx - ww / 2, yy, cx + ww / 2, yy, paint("#ffe9b0", 0.55 * (1 - i / 10), stroke=6))
    # чайки
    r_ = G.rnd(9)
    for i in range(6):
        x = (r_.uniform(0, width) + t * r_.uniform(30, 70)) % (width + 100) - 50
        y = r_.uniform(250, 600) + 10 * math.sin(t * 2 + i)
        s = r_.uniform(0.6, 1.2)
        fl = math.sin(t * 6 + i) * 8 * s
        p = path_poly([(x - 30 * s, y - fl), (x - 12 * s, y - 6 * s), (x, y), (x + 12 * s, y - 6 * s), (x + 30 * s, y - fl)],
                      close=False, smooth=0.8)
        cv.drawPath(p, paint("#2a0a08", 0.9, stroke=5 * s))


def steam(cv, t, cx, cy, rx=300, ry=520, n=22, a=0.6, seed=3, c="#ffd0e0"):
    """пар как у Гир 2: клубы поднимаются вокруг тела"""
    r_ = G.rnd(seed)
    for i in range(n):
        ang = r_.uniform(0, 6.283)
        ph = (t * r_.uniform(0.4, 0.8) + r_.uniform(0, 1)) % 1.0
        x = cx + math.cos(ang) * rx * r_.uniform(0.7, 1.1)
        y = cy + math.sin(ang) * ry * 0.8 - ph * 260
        rr = 30 + 60 * ph
        aa = a * math.sin(ph * math.pi)
        glow(cv, x, y, rr * 1.6, c, 0.35 * aa, blend="screen")
        cv.drawCircle(x, y, rr * 0.7, paint(c, 0.25 * aa, blur=rr * 0.3, blend="screen"))


def stretch_lines(cv, x0, y0, x1, y1, t, n=7, c="#fff1c8", a=0.8):
    for i in range(n):
        off = (i - n / 2) * 26
        ph = (t * 6 + i * 0.37) % 1.0
        xa = x0 + (x1 - x0) * ph
        cv.drawLine(xa, y0 + off, xa + (x1 - x0) * 0.18, y1 + off, paint(c, a * (1 - ph), stroke=4))


def gum_title(cv, t, t0, y=170):
    """«ゴムゴム» + «ГОМУ-ГОМУ» (как кандзи + подпись в референсах)"""
    if t < t0:
        return
    k = ease_out(lin(t, t0, t0 + 0.14))
    text(cv, "ゴムゴム", 540, y, "jpg", 150 * (1.2 - 0.2 * k), "#fff1d6", k, "c", ca=4, glow_c="#ffb36a", glow_r=18,
         blur=(1 - k) * 8)
    text(cv, "ГОМУ-ГОМУ", 540, y + 120, "osw", 56, WHITE, k, "c", tracking=8, ca=2.5, glow_c="#ffb36a", glow_r=8)


def tendon_leg(cv, x, y, s, stretch=0.0, glow_k=0.0, t=0.0):
    """Голень сбоку: икроножная мышца, ахиллово сухожилие, пятка, стопа."""
    heel_y = y + (520 + 90 * stretch) * s
    # кость
    cv.drawLine(x + 40 * s, y - 40 * s, x + 30 * s, heel_y - 60 * s, paint("#e8e0d0", 0.9, stroke=34 * s))
    # икроножная мышца
    calf = path_poly([(x - 20 * s, y - 60 * s), (x - 120 * s, y + 80 * s), (x - 110 * s, y + 260 * s),
                      (x - 40 * s, y + 330 * s + 30 * stretch * s), (x + 10 * s, y + 200 * s), (x + 20 * s, y)], smooth=0.8)
    G.shaded(cv, calf, "#d8454f", "#8a1a24", sdx=14 * s, ow=6 * s ** 0.5)
    cv.save()
    cv.clipPath(calf, doAntiAlias=True)
    for k in range(9):
        cv.drawLine(x - 130 * s + k * 18 * s, y - 60 * s, x - 70 * s + k * 14 * s, y + 340 * s,
                    paint("#ff8a8a", 0.25, stroke=3 * s))
    cv.restore()
    # сухожилие
    top = (x - 40 * s, y + 320 * s + 30 * stretch * s)
    bot = (x - 46 * s, heel_y)
    tend = C.limb([top, ((top[0] + bot[0]) / 2 - 6 * s, (top[1] + bot[1]) / 2), bot], [34 * s, 26 * s - 6 * stretch * s,
                                                                                      30 * s])
    cv.drawPath(tend, paint(mix("#f1e8d8", CYAN, glow_k * 0.6)))
    cv.drawPath(tend, paint(C.OUT, 1, stroke=4 * s ** 0.5))
    if glow_k > 0:
        cv.drawPath(tend, paint(CYAN, 0.6 * glow_k, stroke=24 * s, blur=14 * s, blend="screen"))
        cv.drawPath(tend, paint("#dff8ff", 0.9 * glow_k, stroke=4 * s))
    # пятка и стопа
    foot = path_poly([(x - 80 * s, heel_y - 30 * s), (x - 20 * s, heel_y - 50 * s), (x + 220 * s, heel_y + 10 * s),
                      (x + 240 * s, heel_y + 60 * s), (x - 70 * s, heel_y + 60 * s)], smooth=0.6)
    G.shaded(cv, foot, "#f1c3a0", "#d29277", sdy=-10 * s, ow=6 * s ** 0.5)
    return top, bot


def spring(cv, x0, y0, x1, y1, coils=9, amp=40, c=CYAN, width=8, a=1.0, glow_on=True):
    pts = [(x0, y0)]
    n = coils * 2
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    for i in range(1, n):
        k = i / n
        side = amp if i % 2 else -amp
        pts.append((x0 + dx * k + nx * side, y0 + dy * k + ny * side))
    pts.append((x1, y1))
    p = path_poly(pts, close=False, smooth=0.3)
    if glow_on:
        cv.drawPath(p, paint(c, 0.5 * a, stroke=width * 3, blur=width * 1.5, blend="screen"))
    cv.drawPath(p, paint(c, a, stroke=width))


def slingshot(cv, x, y, s, pull=0.0, shot=None, t=0.0):
    """рогатка: Y-рама, резинка, камень"""
    wood, wood_sh = "#9a5a2a", "#5a3418"
    for pts in ([(x, y + 300 * s), (x, y + 60 * s)], [(x, y + 60 * s), (x - 120 * s, y - 120 * s)],
                [(x, y + 60 * s), (x + 120 * s, y - 120 * s)]):
        G.shaded(cv, C.limb(pts, [40 * s, 34 * s]), wood, wood_sh, sdx=-6 * s, ow=6 * s ** 0.5)
    py = y - 120 * s + pull * 360 * s
    for sx in (-1, 1):
        cv.drawLine(x + sx * 120 * s, y - 120 * s, x + sx * 26 * s, py, paint("#e8456a", 1, stroke=10 * s))
    cv.drawOval(skia.Rect(x - 36 * s, py - 16 * s, x + 36 * s, py + 18 * s), paint("#5a2a1a"))
    if shot is None:
        cv.drawCircle(x, py - 6 * s, 22 * s, paint("#bfb6a8"))
        cv.drawCircle(x, py - 6 * s, 22 * s, paint(C.OUT, 1, stroke=4 * s))
    else:
        sy = y - 120 * s - shot * 1400 * s
        cv.drawLine(x, sy + 160 * s, x, sy + 20 * s, paint("#fff1c8", 0.8, stroke=10 * s))
        G.photon(cv, x, sy, r=20 * s, c="#ffd27a")


def eye_front(cv, cx, cy, s, pupil, lid=0.0, iris_c="#5b3b28"):
    eye = path_poly([(cx - 420 * s, cy), (cx - 200 * s, cy - 190 * s), (cx + 200 * s, cy - 190 * s), (cx + 420 * s, cy),
                     (cx + 200 * s, cy + 170 * s), (cx - 200 * s, cy + 170 * s)], smooth=0.9)
    cv.drawPath(eye, paint(shader=radial(cx, cy, 460 * s, [col("#fbf6f0"), col("#e8d8d2"), col("#b89a98")], [0, 0.7, 1])))
    cv.save()
    cv.clipPath(eye, doAntiAlias=True)
    R = 165 * s
    cv.drawCircle(cx, cy, R, paint(shader=radial(cx, cy, R, [col("#1c120c"), col(iris_c), col("#a87a52")])))
    cv.drawCircle(cx, cy, pupil * s, paint("#020304"))
    cv.drawCircle(cx + 55 * s, cy - 60 * s, 26 * s, paint("#ffffff", 0.9))
    if lid > 0:
        cv.drawRect(skia.Rect(cx - 440 * s, cy - 220 * s, cx + 440 * s, cy - 220 * s + 420 * s * lid), paint("#e9b892"))
        cv.drawLine(cx - 440 * s, cy - 220 * s + 420 * s * lid, cx + 440 * s, cy - 220 * s + 420 * s * lid,
                    paint("#1a0c10", 1, stroke=16 * s))
    cv.restore()
    cv.drawPath(eye, paint("#1a0c10", 1, stroke=10 * s))


def donut(cv, cx, cy, R, frac, c, width=46, a=1.0, bgc="#1a2236"):
    rect = skia.Rect(cx - R, cy - R, cx + R, cy + R)
    cv.drawArc(rect, 0, 360, False, paint(bgc, a, stroke=width, cap_round=False))
    if frac > 0:
        cv.drawArc(rect, -90, 360 * frac, False, paint(c, 0.5 * a, stroke=width * 1.6, blur=14, blend="screen", cap_round=False))
        cv.drawArc(rect, -90, 360 * frac, False, paint(c, a, stroke=width, cap_round=False))


def tips_badge(cv, t, n, label, c, t0):
    badge(cv, n, label, 90, 120, c, t=t, t0=t0)
    for i in range(3):
        on = i < n
        cv.drawCircle(830 + i * 56, 120, 18 if i == n - 1 else 14, paint([RED, CYAN, GOLD][i] if on else "#3a4056", 1))
        if i == n - 1:
            cv.drawCircle(830 + i * 56, 120, 26, paint([RED, CYAN, GOLD][i], 0.5, stroke=3))


# ============================================================================ планы
def jump_readout(cv, t, val, t_show, good=False, hi_y=None):
    a = ease_out(lin(t, t_show, t_show + 0.15))
    if a <= 0:
        return
    if hi_y is not None:
        cv.drawLine(560, hi_y, 860, hi_y, paint(GOLD if good else RED, 0.9 * a, stroke=5))
        cv.drawLine(560, hi_y, 860, hi_y, paint(GOLD if good else RED, 0.4 * a, stroke=16, blur=8, blend="screen"))
    text(cv, f"{val} СМ", 700, 440, "osw", 110, WHITE, a, "c", grad=("#ffffff", "#ffe3a0" if good else "#ffc0c8"), ca=3,
         glow_c=GOLD if good else RED, glow_r=12, scale=pop(t, t_show))


def s_hook(cv, t, lt, end_mode=False):
    """A: прыжок без замаха — так себе (35 см)."""
    cv.save()
    cam(cv, 1.0 + 0.012 * lt)
    gym(cv, t)
    tj = None if end_mode else w("ПРЫГАЕШЬ") + 0.25
    dy = guy_jump(cv, t, 400, 560, 0.86, t_jump=tj, height=130, pose="idle", mouth="flat")
    cv.restore()
    if not end_mode:
        jump_readout(cv, t, 35, tj + 0.25, good=False, hi_y=1470 - 35 * 20)
        if t > w("ТАК") - 0.05:
            G.cross(cv, 860, 440, 1.5, RED, ease_out(lin(t, w("ТАК"), w("ТАК") + 0.1)))
            comic(cv, "ХМ...", 300, 380, t, w("ТАК"), size=90, c=WHITE, rot=-0.12, dur=0.9)


def s_hook2(cv, t, lt):
    """B: резко присел и сразу вверх — выше."""
    t_sq = w("ПРИСЕЛ") - 0.1
    t_up = w("ВВЕРХ") - 0.05
    sq = ease_out(lin(t, t_sq, t_sq + 0.12)) * (1 - ease_in(lin(t, t_up - 0.06, t_up)))
    cv.save()
    cam(cv, 1.06 + 0.02 * lt)
    gym(cv, t)
    dy = guy_jump(cv, t, 400, 560, 0.86, t_jump=t_up, height=210, squat=sq, pose="squat" if sq > 0.3 else "idle",
                  mouth="open" if t > t_up else "flat")
    if t_up <= t <= t_up + 0.3:
        G.speed_lines(cv, 400, 1500, t, n=30, c="#ffffff", a=0.35, r0=200)
    cv.restore()
    ring(cv, 400, 1450, t, t_up, dur=0.4, max_r=500, c=GOLD, width=5)
    if t_sq <= t < t_up + 0.1:
        for i, yy in enumerate((700, 820)):
            text(cv, "↓" if t < t_up else "↑", 640, yy, "mont", 90, CYAN, 0.8, "c", shadow=0.5)


def s_result(cv, t, lt):
    """C: ростомер крупно: 35 -> 39 см, «+4 СМ»."""
    Z = 1.7 + 0.03 * lt
    cx, cy = 760, 487       # отметки 35–39 см попадают на y≈850–950

    def sy(yw):
        return cy + (yw - cy) * Z

    def sx(xw):
        return cx + (xw - cx) * Z
    cv.save()
    cam(cv, Z, cx, cy)
    gym(cv, t)
    cv.restore()
    k = ease_out(lin(t, w("НЕСКОЛЬКО"), w("САНТИМЕТРОВ") + 0.3))
    v = 35 + 4 * k
    y35 = sy(1470 - 35 * 20)
    yv = sy(1470 - v * 20)
    x0, x1 = 60, sx(860)
    cv.drawLine(x0, y35, x1, y35, paint(RED, 0.9, stroke=6))
    cv.drawLine(x0, yv, x1, yv, paint(GOLD, 1, stroke=8))
    cv.drawLine(x0, yv, x1, yv, paint(GOLD, 0.5, stroke=24, blur=12, blend="screen"))
    text(cv, "БЕЗ ЗАМАХА", x0 + 10, y35 + 44, "osw", 44, "#ffc0c8", 1, "l", shadow=0.8)
    if k > 0:
        text(cv, "С ЗАМАХОМ", x0 + 10, yv - 44, "osw", 44, "#ffe3a0", k, "l", shadow=0.8)
    text(cv, f"{v:.0f} СМ", 540, 560, "osw", 170, WHITE, 1, "c", grad=("#ffffff", "#ffe3a0"), ca=4, glow_c=GOLD, glow_r=16)
    if t > w("ВЫШЕ"):
        chip(cv, "+4 СМ", 540, 1120, c=GOLD, size=64, scale=pop(t, w("ВЫШЕ")))
    rings(cv, 540, 560, t, w("ВЫШЕ"), c=GOLD, max_r=700, n=2)


def s_reveal(cv, t, lt):
    """D: «Это был Гому-гому Луффи» — закат, пар, кольца."""
    cv.save()
    cam(cv, 1.0 + 0.015 * lt)
    sunset(cv, t, sun_y=700, sun_r=290)
    G.speed_lines(cv, 540, 820, t, n=60, c="#fff1d6", a=0.2, r0=520)
    steam(cv, t, 540, 1050, rx=330, ry=560, a=0.7)
    C.luffy(cv, 540, 700, 0.95, t, pose="idle", grin=1.0, laugh=0.0)
    embers(cv, t, seed=4, n=30, c="#ffb36a", area=(0, 500, W, H))
    cv.restore()
    rings(cv, 540, 560, t, w("ГОМУ-ГОМУ"), c=GOLD, max_r=980, n=2, width=5)
    rings(cv, 540, 470, t, w("ЛУФФИ"), c="#ff4a4a", max_r=700, n=1)
    gum_title(cv, t, w("ГОМУ-ГОМУ"))
    chip(cv, "ONE PIECE", 540, 1770, c="#ffd27a", size=26, a=0.75 * ease_out(lin(t, cap(6) + 0.2, cap(6) + 0.5)))


def s_laugh(cv, t, lt):
    """E: крупный план, «ШИ-ШИ-ШИ!», призрачный «Я ПОКАЖУ КАК»."""
    cv.save()
    cam(cv, 1.0 + 0.03 * lt, 540, 900)
    sunset(cv, t, sun_y=900, sun_r=380)
    G.speed_lines(cv, 540, 820, t, n=80, c="#fff1d6", a=0.18, r0=560)
    shake = math.sin(t * 40) * 4 * lin(t, cap(8) + 0.1, cap(8) + 0.2) * (1 - lin(t, cap(8) + 0.9, cap(8) + 1.1))
    C.luffy_head(cv, 540 + shake, 1290, 2.8, t, laugh=0.5 + 0.5 * math.sin(t * 20) ** 2)
    cv.restore()
    comic(cv, "ШИ-ШИ-ШИ!", 760, 330, t, cap(8) + 0.06, size=84, c=WHITE, rot=-0.16, dur=1.4)
    a = 0.32 * ease_out(lin(t, cap(8) + 0.3, cap(8) + 0.6))
    text(cv, "Я ПОКАЖУ КАК", 540, 1470, "osw", 120, "#fff1d6", a, "c", tracking=6, shadow=0.0, ca=3)


def s_stretch(cv, t, lt):
    """F: Луффи оттягивает руку назад (растяжение) и отпускает."""
    t_rel = w("ОТПУСКАЕТ")
    st = ease_io(lin(t, cap(10) + 0.1, t_rel - 0.05))
    if t > t_rel:
        st = 1 - ease_in(lin(t, t_rel, t_rel + 0.16))
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    sunset(cv, t, sun_y=640, sun_r=240)
    C.luffy(cv, 720, 760, 0.9, t, pose="stretch", stretch=st, determined=1.0, grin=0.0 if t < t_rel else 1.0)
    if 0.2 < st and t < t_rel:
        stretch_lines(cv, 600, 820, 0, 820, t, n=5, a=0.6)
    if t_rel <= t < t_rel + 0.35:
        G.speed_lines(cv, 720, 820, t, n=70, c="#fff1d6", a=0.45, r0=260)
    cv.restore()
    chip(cv, "РАСТЯЖЕНИЕ", 300, 560, c=GOLD, size=40, a=clamp(st * 2) if t < t_rel else 0)
    bar(cv, 140, 610, 320, 18, st, GOLD)
    comic(cv, "ВЖУХ!", 760, 520, t, t_rel, size=96, c=WHITE, rot=0.14, dur=0.7)
    ring(cv, 620, 830, t, t_rel, dur=0.4, max_r=700, c=WHITE, width=5)


def s_sling(cv, t, lt):
    """G: «как рогатку» — резинка тянется, камень улетает."""
    bg_radial(cv, 540, 900, 1200, "#5a2a14", "#0a0302", mid="#2a0e06")
    bokeh(cv, t, seed=8, n=12, colors=("#ffd27a", "#ff8a3d"), a=0.15)
    t_go = cap(12) + 0.55
    pull = ease_out(lin(t, cap(12), t_go - 0.05))
    shot = None
    if t > t_go:
        pull = 1 - ease_in(lin(t, t_go, t_go + 0.08))
        shot = ease_in(lin(t, t_go, t_go + 0.35))
    cv.save()
    cam(cv, 1.05 + 0.03 * lt)
    slingshot(cv, 540, 900, 1.6, pull=pull, shot=shot, t=t)
    cv.restore()
    bar(cv, 240, 1560, 600, 20, pull, GOLD)
    text(cv, "ЭНЕРГИЯ РЕЗИНКИ", 540, 1520, "osw", 34, "#ffe3a0", 1, "c", tracking=3, shadow=0)
    rings(cv, 540, 600, t, t_go, c=GOLD, max_r=600, n=1)


def s_punch(cv, t, lt):
    """H: кулак летит в камеру — «БАМ!»."""
    t0 = cap(13)
    k = ease_in(lin(t, t0, t0 + 0.32))
    sunset(cv, t, sun_y=900, sun_r=260)
    dark_overlay(cv, 0.25)
    G.speed_lines(cv, 540, 900, t, n=110, c="#fff1d6", a=0.25 + 0.4 * k, r0=180 + 200 * (1 - k))
    if k < 1:
        cv.save()
        cv.translate(540, 900)
        cv.scale(0.35 + 0.65 * k, 0.35 + 0.65 * k)
        cv.translate(-540, -900)
        # рука-шланг из глубины
        C.rubber_arm(cv, [(540, 1900), (540, 1300), (540, 980)], 60, 160, 1.0)
        cv.restore()
    R = 80 + 520 * k
    C.big_fist(cv, 540, 880, R)
    ring(cv, 540, 880, t, t0 + 0.32, dur=0.45, max_r=1000, c=WHITE, width=6)
    comic(cv, "БАМ!", 760, 420, t, t0 + 0.32, size=150, c=WHITE, rot=-0.18, dur=0.8)


def s_blink(cv, t, lt):
    """I: «быстрее, чем ты успеешь моргнуть» — глаз моргает, кулак уже здесь."""
    bg_radial(cv, 540, 900, 1200, "#1a2440", "#020308")
    tb = w("МОРГНУТЬ")
    lid = math.sin(clamp((t - tb) / 0.3) * math.pi)
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    eye_front(cv, 540, 820, 1.0, 60, lid=lid)
    cv.restore()
    if t > cap(14) + 0.2:
        a = ease_out(lin(t, cap(14) + 0.2, cap(14) + 0.35))
        C.big_fist(cv, 540, 1600 - 60 * a, 150)
        G.speed_lines(cv, 540, 1600, t, n=30, c="#ffffff", a=0.3 * a, r0=160)
    chip(cv, "МОРГАНИЕ", 540, 360, c=CYAN, size=42, a=ease_out(lin(t, tb - 0.1, tb + 0.05)))
    title(cv, "БЫСТРЕЕ", t, cap(14), y=220, size=140, tint=GOLD, glow_c=GOLD, grad=("#ffffff", "#ffe3a0"))


def s_you(cv, t, lt):
    """J: «и в твоём теле есть такая же резина» — сухожилия светятся."""
    cv.save()
    cam(cv, 1.0 + 0.018 * lt)
    bg_radial(cv, 540, 820, 1200, "#2c3e6e", "#03050c", mid="#121c38")
    bokeh(cv, t, seed=5, n=16, colors=("#5ec8ff", "#9b7bff", "#ffffff"), a=0.18)
    C.guy(cv, 540, 700, 0.98, t, pose="idle", mouth="smile", rim="#9fd3ff", rim_a=0.75)
    cv.restore()
    k = ease_out(lin(t, w("РЕЗИНА"), w("РЕЗИНА") + 0.3))
    s = 0.98 * (1.0 + 0.018 * lt)
    # ахилловы сухожилия и сухожилия локтей — неоновые линии
    for sx in (-1, 1):
        for (x0, y0, x1, y1) in ((sx * 90, 900, sx * 90, 1030), (sx * 180, 260, sx * 186, 400)):
            p0 = (540 + x0 * s, 960 + (700 + y0 * 0.98 - 960) * s)
            p1 = (540 + x1 * s, 960 + (700 + y1 * 0.98 - 960) * s)
            if k > 0:
                cv.drawLine(*p0, *p1, paint(CYAN, 0.55 * k, stroke=26, blur=12, blend="screen"))
                cv.drawLine(*p0, *p1, paint("#dff8ff", k, stroke=6))
    rings(cv, 540, 1720, t, w("РЕЗИНА"), c=CYAN, max_r=600, n=2)
    title(cv, "У ТЕБЯ ТОЖЕ", t, w("ТВОЁМ"), y=210, size=130, grad=("#ffffff", "#b8dcff"), tint=CYAN)


def s_tendon(cv, t, lt):
    """K: «Это сухожилия» — голень в разрезе."""
    bg_radial(cv, 540, 900, 1200, "#1a1030", "#04020a")
    bokeh(cv, t, seed=12, n=12, colors=("#5ec8ff", "#ff6fae"), a=0.13)
    gk = ease_out(lin(t, w("СУХОЖИЛИЯ"), w("СУХОЖИЛИЯ") + 0.3))
    cv.save()
    cam(cv, 1.04 + 0.025 * lt)
    top, bot = tendon_leg(cv, 560, 600, 1.4, stretch=0.0, glow_k=gk, t=t)
    cv.restore()
    title(cv, "СУХОЖИЛИЯ", t, w("СУХОЖИЛИЯ"), y=210, size=140, tint=CYAN)
    ka = gk
    chip(cv, "АХИЛЛОВО СУХОЖИЛИЕ", 320, 1560, c=CYAN, size=34, a=ka)
    if ka > 0:
        cv.drawLine(360, 1530, 500, 1420, paint(CYAN, 0.8 * ka, stroke=3))
    ring(cv, 500, 1300, t, w("СУХОЖИЛИЯ"), dur=0.45, max_r=600, c=CYAN, width=4)


def s_muscle(cv, t, lt):
    """L: «мышца тянет медленно» — медленная полоса."""
    bg_radial(cv, 540, 900, 1200, "#2a0a14", "#030104")
    k = lin(t, cap(20) + 0.1, cap(21) + 0.2)
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    mx, my = 540, 900
    L = 520 - 90 * ease_io(k)
    mus = path_poly([(mx - L / 2, my), (mx - L / 4, my - 120), (mx + L / 4, my - 120), (mx + L / 2, my),
                     (mx + L / 4, my + 120), (mx - L / 4, my + 120)], smooth=0.9)
    G.shaded(cv, mus, "#d8454f", "#8a1a24", sdy=18, ow=7)
    cv.save()
    cv.clipPath(mus, doAntiAlias=True)
    for i in range(12):
        x = mx - L / 2 + i * L / 11
        cv.drawLine(x, my - 140, x + 20, my + 140, paint("#ff8a8a", 0.3, stroke=4))
    cv.restore()
    for sx in (-1, 1):
        cv.drawLine(mx + sx * L / 2, my, mx + sx * (L / 2 + 160), my, paint("#f1e8d8", 1, stroke=26))
    cv.restore()
    chip(cv, "МЫШЦА", 540, 620, c=RED, size=44)
    text(cv, "МЕДЛЕННО", 540, 1180, "osw", 80, "#ffc0c8", 1, "c", ca=2, glow_c=RED, glow_r=8)
    bar(cv, 240, 1240, 600, 20, k * 0.35, RED)


def s_spring(cv, t, lt):
    """M: «а сухожилие пружинит, как резинка» — пружина."""
    bg_radial(cv, 540, 900, 1200, "#0e1a34", "#010206")
    bokeh(cv, t, seed=14, n=12, colors=("#5ec8ff", "#9b7bff"), a=0.15)
    t0 = w("ПРУЖИНИТ")
    osc = math.exp(-max(0, t - t0) * 3.2) * math.sin(max(0, t - t0) * 22) if t > t0 else 0
    ext = 0.25 + 0.35 * osc
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    spring(cv, 540, 380, 540, 980 + 380 * ext, coils=10, amp=70, c=CYAN, width=12)
    cv.drawCircle(540, 380, 26, paint("#c8d6ff"))
    cv.drawCircle(540, 1000 + 380 * ext, 60, paint("#e8e2dc"))
    cv.drawCircle(540, 1000 + 380 * ext, 60, paint(C.OUT, 1, stroke=6))
    cv.restore()
    chip(cv, "СУХОЖИЛИЕ", 540, 260, c=CYAN, size=44, a=ease_out(lin(t, cap(21), cap(21) + 0.2)))
    title(cv, "РЕЗИНКА", t, w("РЕЗИНКА"), y=1560, size=140, tint=ORANGE, glow_c=ORANGE, grad=("#ffffff", "#ffd0a0"),
          extrude=6, ex_col="#5a2a04")
    ring(cv, 540, 1000, t, t0, dur=0.45, max_r=700, c=CYAN, width=4)


def s_load(cv, t, lt):
    """N: замах — сухожилие растягивается и запасает энергию."""
    t_sq = cap(23) + 0.05
    sq = ease_io(lin(t, t_sq, w("РАСТЯГИВАЕТСЯ") + 0.4))
    en = ease_out(lin(t, w("ЗАПАСАЕТ") - 0.1, w("ЭНЕРГИЮ") + 0.4))
    bg_radial(cv, 540, 900, 1200, "#141e3a", "#020308")
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    tendon_leg(cv, 560, 520, 1.45, stretch=sq, glow_k=0.3 + 0.7 * sq, t=t)
    cv.restore()
    if en > 0:
        r_ = G.rnd(3)
        for i in range(int(18 * en)):
            ph = (t * 1.5 + r_.uniform(0, 1)) % 1.0
            x = 490 + r_.normal(0, 30)
            y = 1500 - ph * 600
            G.photon(cv, x, y, r=7, c="#ffd27a", a=1 - ph)
    hud_card(cv, 140, 230, 800, 190, c=GOLD, title_s="УПРУГАЯ ЭНЕРГИЯ")
    bar(cv, 190, 330, 560, 26, en, GOLD)
    text(cv, f"{int(en * 100)}%", 860, 343, "osw", 54, WHITE, 1, "c", shadow=0.3)
    chip(cv, "РАСТЯЖЕНИЕ", 300, 1650, c=CYAN, size=36, a=ease_out(lin(t, w("РАСТЯГИВАЕТСЯ"), w("РАСТЯГИВАЕТСЯ") + 0.2)))
    rings(cv, 540, 330, t, w("ЭНЕРГИЮ"), c=GOLD, max_r=700, n=1)


def s_return(cv, t, lt):
    """O: «отдаёт обратно почти девяносто процентов» — кольцевая диаграмма."""
    bg_radial(cv, 540, 900, 1300, "#2a1a08", "#030201")
    bokeh(cv, t, seed=17, n=12, colors=("#ffd27a", "#ff8a3d"), a=0.15)
    k = ease_out(lin(t, w("ОБРАТНО"), w("ДЕВЯНОСТО") + 0.35))
    v = 90 * k
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    donut(cv, 540, 860, 300, v / 100, GOLD, width=70)
    if k >= 1:
        cv.drawArc(skia.Rect(240, 560, 840, 1160), -90 + 324, 36, False, paint(RED, 0.9, stroke=70, cap_round=False))
    text(cv, f"{v:.0f}%", 540, 860, "osw", 170, WHITE, 1, "c", grad=("#ffffff", "#ffe3a0"), ca=4, glow_c=GOLD, glow_r=16,
         scale=1 + 0.1 * (1 - lin(t, w("ДЕВЯНОСТО") + 0.35, w("ДЕВЯНОСТО") + 0.55)) * (k >= 1))
    cv.restore()
    chip(cv, "ВОЗВРАТ ЭНЕРГИИ", 540, 360, c=GOLD, size=44)
    if k >= 1:
        chip(cv, "~10% — В ТЕПЛО", 800, 470, c=RED, size=32, scale=pop(t, w("ДЕВЯНОСТО") + 0.35))
    rings(cv, 540, 860, t, w("ДЕВЯНОСТО") + 0.35, c=GOLD, max_r=800, n=2)


def s_throw(cv, t, lt):
    """P: «так работает бросок» — замах для броска."""
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    gym(cv, t, scale_on=False)
    C.guy(cv, 470, 640, 0.92, t, pose="throw", mouth="flat", rim="#9fd3ff", rim_a=0.6)
    cv.restore()
    a = ease_out(lin(t, cap(29) + 0.2, cap(29) + 0.5))
    for i in range(4):
        r = 260 + i * 40
        cv.drawArc(skia.Rect(700 - r, 470 - r, 700 + r, 470 + r), 200, 70, False, paint(GOLD, a * (0.8 - i * 0.15), stroke=6))
    title(cv, "БРОСОК", t, cap(29) + 0.05, y=220, size=150, tint=GOLD, glow_c=GOLD, grad=("#ffffff", "#ffe3a0"))


def s_shoulder(cv, t, lt):
    """Q: плечо закручивается, как пружина — до 9 000 °/с."""
    bg_radial(cv, 540, 900, 1200, "#141e3a", "#020308")
    bokeh(cv, t, seed=21, n=12, colors=("#5ec8ff", "#ffd27a"), a=0.13)
    t0, t1 = w("ДЕВЯТИ") - 0.1, w("СЕКУНДУ") + 0.2
    k = lin(t, t0, t1)
    v = 0 if k <= 0 else 9000 * (10 ** (3 * (k - 1)) if k < 1 else 1)
    wind = ease_io(lin(t, cap(30), cap(31) + 0.4))
    ang = -40 - 130 * wind + (k ** 2) * 2200
    cx, cy = 540, 980
    # корпус сверху
    G.shaded(cv, ellipse_path(cx, cy, 300, 150), "#2c3b5e", "#1a2440", sdy=-16, ow=7)
    G.shaded(cv, ellipse_path(cx, cy, 90, 90), "#f1c3a0", "#d29277", sdx=-10, ow=6)
    sx_, sy_ = cx + 260, cy
    # пружина в плече при замахе
    spring(cv, cx + 120, cy, sx_, sy_, coils=6, amp=26 + 20 * wind, c=CYAN, width=7, a=0.4 + 0.6 * wind)
    # следы вращения
    if k > 0:
        for i in range(6):
            cv.drawArc(skia.Rect(sx_ - 380, sy_ - 380, sx_ + 380, sy_ + 380), ang - 40 - i * 22, 22, False,
                       paint(GOLD, 0.6 * (1 - i / 6) * min(1, k * 3), stroke=30 - i * 4))
    ex, ey = sx_ + math.cos(math.radians(ang)) * 380, sy_ + math.sin(math.radians(ang)) * 380
    G.shaded(cv, C.limb([(sx_, sy_), ((sx_ + ex) / 2, (sy_ + ey) / 2), (ex, ey)], [90, 80, 70]), "#2c3b5e", "#1a2440",
             sdy=-10, ow=6)
    cv.drawCircle(ex, ey, 46, paint("#f1c3a0"))
    cv.drawCircle(ex, ey, 46, paint(C.OUT, 1, stroke=5))
    cv.drawCircle(sx_, sy_, 34, paint(GOLD, 0.9, stroke=6))
    a = ease_out(lin(t, t0 - 0.1, t0 + 0.1))
    text(cv, counter_str(v, "°/С"), 540, 330, "osw", 130, WHITE, a, "c", grad=("#ffffff", "#ffe3a0"), ca=3, glow_c=GOLD,
         glow_r=14, scale=1 + 0.1 * (k >= 1) * (1 - lin(t, t1, t1 + 0.2)))
    chip(cv, "ПЛЕЧО", 860, 1180, c=CYAN, size=40, a=ease_out(lin(t, cap(30), cap(30) + 0.2)))
    rings(cv, 540, 330, t, t1, c=GOLD, max_r=700, n=2)


def s_fastest(cv, t, lt):
    """R: «самое быстрое движение человека» — №1."""
    cv.save()
    cam(cv, 1.0 + 0.025 * lt)
    bg_radial(cv, 540, 880, 1250, "#3a2a08", "#050301", mid="#1a1004")
    G.speed_lines(cv, 540, 900, t, n=70, c="#ffe3a0", a=0.25, r0=420)
    C.guy(cv, 470, 680, 0.92, t, pose="punch", mouth="open", rim="#ffd27a", rim_a=0.7)
    for i in range(5):
        cv.drawLine(980 - i * 60, 700 + i * 8, 1060, 700 + i * 8, paint(GOLD, 0.7 - i * 0.12, stroke=8))
    cv.restore()
    title(cv, "№1", t, w("САМОЕ"), y=260, size=230, tint=GOLD, glow_c=GOLD, grad=("#ffffff", "#ffd36a"), extrude=8,
          ex_col="#6a4a08")
    chip(cv, "САМОЕ БЫСТРОЕ ДВИЖЕНИЕ ТЕЛА", 540, 440, c=GOLD, size=34, a=ease_out(lin(t, w("ДВИЖЕНИЕ"), w("ДВИЖЕНИЕ") + 0.2)))
    rings(cv, 540, 260, t, w("САМОЕ"), c=GOLD, max_r=800, n=2)


def s_stuck(cv, t, lt):
    """S: «застрянь в замахе на пару секунд — энергия уйдёт в тепло»."""
    t0 = cap(36)
    secs = clamp((t - (t0 + 0.3)) / 1.6) * 2
    drain = clamp((t - w("ЭНЕРГИЯ") + 0.4) / 1.0)
    cv.save()
    cam(cv, 1.06 + 0.02 * lt)
    gym(cv, t, scale_on=False, lit=0.8)
    guy_jump(cv, t, 470, 560, 0.86, squat=1.0, pose="squat", mouth="open", sweat=True)
    G.heat_waves(cv, 470, 1240, t, n=5, c="#ff8a3d", a=0.3 + 0.6 * drain, h=260, sp=70)
    glow(cv, 470, 1300, 420, "#ff5a1a", 0.35 * drain)
    cv.restore()
    hud_card(cv, 140, 230, 800, 210, c=RED if drain > 0.3 else GOLD, title_s="УПРУГАЯ ЭНЕРГИЯ",
             title_c=RED if drain > 0.3 else GOLD)
    bar(cv, 190, 330, 560, 26, 1 - drain * 0.85, GOLD if drain < 0.4 else RED)
    text(cv, f"{secs:.1f} С", 860, 343, "osw", 50, WHITE, 1, "c", shadow=0.3)
    title(cv, "В ТЕПЛО", t, w("ТЕПЛО"), y=1560, size=150, c="#ffd6c8", grad=("#ffffff", "#ffb08a"), tint=RED,
          glow_c="#ff5a3a", shake=4.0, extrude=6, ex_col="#5a1a0a")
    comic(cv, "ПФФ...", 760, 620, t, w("ТЕПЛО") - 0.1, size=90, c=WHITE, rot=0.14, dur=0.9)


def s_howto(cv, t, lt):
    """T: «Как прокачать Гому-гому?» — Луффи раскинул руки, пар."""
    cv.save()
    cam(cv, 1.0 + 0.015 * lt)
    sunset(cv, t, sun_y=760, sun_r=300)
    G.speed_lines(cv, 540, 900, t, n=70, c="#fff1d6", a=0.2, r0=560)
    steam(cv, t, 540, 1150, rx=420, ry=600, a=0.85, c="#ffc8dc")
    C.luffy(cv, 540, 800, 0.92, t, pose="open", laugh=0.3)
    embers(cv, t, seed=9, n=40, c="#ffb36a", area=(0, 500, W, H))
    cv.restore()
    a1 = ease_out(lin(t, cap(40) + 0.05, cap(40) + 0.2))
    text(cv, "КАК ПРОКАЧАТЬ", 540, 120, "osw", 50, "#fff1d6", a1, "c", tracking=6, shadow=0.7)
    title(cv, "ГОМУ-ГОМУ", t, w("ГОМУ-ГОМУ", 2), y=230, size=150, tint=ORANGE, glow_c="#ffb36a",
          grad=("#ffffff", "#ffe0b0"))
    rings(cv, 540, 640, t, w("ГОМУ-ГОМУ", 2), c=GOLD, max_r=950, n=2)


def s_tip1(cv, t, lt):
    """U: совет 1 — замах без паузы: вниз и сразу вверх."""
    t_dn = w("ВНИЗ") - 0.05
    t_up = w("ВВЕРХ", 2) - 0.05
    sq = ease_out(lin(t, t_dn, t_dn + 0.12)) * (1 - ease_in(lin(t, t_up - 0.06, t_up)))
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    gym(cv, t)
    guy_jump(cv, t, 400, 560, 0.86, t_jump=t_up, height=220, squat=sq, pose="squat" if sq > 0.3 else "idle",
             mouth="open" if t > t_up else "flat")
    cv.restore()
    ring(cv, 400, 1450, t, t_up, dur=0.4, max_r=500, c=GOLD, width=5)
    if t > t_dn - 0.05:
        text(cv, "↓", 650, 760, "mont", 110, CYAN, ease_out(lin(t, t_dn - 0.05, t_dn + 0.05)), "c", shadow=0.5)
    if t > t_up - 0.05:
        text(cv, "↑", 650, 620, "mont", 110, GOLD, ease_out(lin(t, t_up - 0.05, t_up + 0.05)), "c", shadow=0.5)
    chip(cv, "ПАУЗА: 0 С", 640, 1000, c=RED, size=40, a=ease_out(lin(t, w("ПАУЗЫ"), w("ПАУЗЫ") + 0.2)))
    tips_badge(cv, t, 1, "ЗАМАХ БЕЗ ПАУЗЫ", RED, cap(42))


def s_tip2(cv, t, lt):
    """V: совет 2 — скакалка: короткие прыжки, ахилл светится."""
    period = 0.42
    ph = ((t - cap(45)) / period) % 1.0
    hop = -60 * math.sin(ph * math.pi)
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    gym(cv, t, scale_on=False)
    cx, s = 540, 0.86
    cv.save()
    cv.translate(0, hop)
    C.guy(cv, cx, 560, s, t, pose="rope", mouth="flat", rim="#9fd3ff", rim_a=0.6)
    cv.restore()
    # скакалка: эллипс, вращается (верх/низ)
    hx = 280 * s
    hy = 560 + 410 * s + hop
    ang = ph * 6.283
    yy = hy + math.cos(ang) * 520 - 40
    rope = path_poly([(cx - hx - 30, hy), (cx - hx * 0.6, (hy + yy) / 2 + 10), (cx, yy), (cx + hx * 0.6, (hy + yy) / 2 + 10),
                      (cx + hx + 30, hy)], close=False, smooth=1.0)
    cv.drawPath(rope, paint("#f2e8d8", 1, stroke=7))
    # вспышка ахилла при приземлении
    land = math.exp(-((ph - 0.0) % 1.0) * 8)
    for sx in (-1, 1):
        x0 = cx + sx * 80 * s
        cv.drawLine(x0, 560 + 910 * s + hop, x0, 560 + 1010 * s + hop, paint(CYAN, 0.5 + 0.5 * land, stroke=14,
                                                                             blur=8, blend="screen"))
    cv.drawOval(skia.Rect(cx - 150, 560 + 1045 * s - 14, cx + 150, 560 + 1045 * s + 18), paint("#000000", 0.4))
    cv.restore()
    n = max(0, int((t - cap(45)) / period))
    chip(cv, f"ПРЫЖКОВ: {n}", 760, 330, c=CYAN, size=40)
    tips_badge(cv, t, 2, "СКАКАЛКА", CYAN, cap(45))


def s_tip2b(cv, t, lt):
    """W: «делают сухожилия упругими» — пружина становится толще, полоса упругости."""
    bg_radial(cv, 540, 900, 1200, "#0e1a34", "#010206")
    k = ease_io(lin(t, cap(47), w("УПРУГИМИ") + 0.3))
    osc = math.sin(t * 9) * 0.12
    cv.save()
    cam(cv, 1.0 + 0.02 * lt)
    spring(cv, 540, 420, 540, 1180 + 120 * osc, coils=9, amp=60 + 30 * k, c=mix(CYAN, GREEN, k), width=8 + 14 * k)
    cv.restore()
    hud_card(cv, 140, 1380, 800, 190, c=GREEN, title_s="УПРУГОСТЬ СУХОЖИЛИЯ")
    bar(cv, 190, 1480, 700, 26, 0.35 + 0.6 * k, GREEN)
    if t > w("УПРУГИМИ"):
        G.check(cv, 900, 1420, 1.2 * pop(t, w("УПРУГИМИ")), GREEN)
    tips_badge(cv, t, 2, "СКАКАЛКА", CYAN, -10)
    rings(cv, 540, 800, t, w("УПРУГИМИ"), c=GREEN, max_r=700, n=2)


def s_tip3(cv, t, lt):
    """X: совет 3 — бей всем телом."""
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    gym(cv, t, scale_on=False)
    C.guy(cv, 440, 640, 0.92, t, pose="punch", mouth="open", rim="#ffd27a", rim_a=0.6)
    cv.restore()
    comic(cv, "БАМ!", 860, 520, t, w("ТЕЛОМ"), size=120, c=WHITE, rot=-0.16, dur=1.0)
    ring(cv, 920, 720, t, w("ТЕЛОМ"), dur=0.45, max_r=600, c=GOLD, width=5)
    tips_badge(cv, t, 3, "БЕЙ ВСЕМ ТЕЛОМ", GOLD, cap(49))


def s_chain(cv, t, lt):
    """Y: «сила идёт от ног через корпус в руку» — кинетическая цепь."""
    s = 0.92 * (1.04 + 0.02 * lt)
    cv.save()
    cam(cv, 1.04 + 0.02 * lt)
    gym(cv, t, scale_on=False, lit=0.6)
    C.guy(cv, 440, 640, 0.92, t, pose="punch", mouth="flat", rim="#ffd27a", rim_a=0.4)
    cv.restore()
    dark_overlay(cv, 0.35)

    def P_(px, py):
        return (540 + (440 + px * 0.92 - 540) * (1.04 + 0.02 * lt), 960 + (640 + py * 0.92 - 960) * (1.04 + 0.02 * lt))
    nodes = [(P_(-90, 1030), w("НОГ")), (P_(0, 520), w("НОГ") + 0.3), (P_(0, 220), w("КОРПУС")),
             (P_(160, 70), w("КОРПУС") + 0.25), (P_(520, 60), w("РУКУ"))]
    for i, ((x, y), tn) in enumerate(nodes):
        k = ease_out(lin(t, tn, tn + 0.15))
        if i > 0 and k > 0:
            (x0, y0), _ = nodes[i - 1]
            xm, ym = x0 + (x - x0) * k, y0 + (y - y0) * k
            cv.drawLine(x0, y0, xm, ym, paint(GOLD, 0.5, stroke=26, blur=12, blend="screen"))
            cv.drawLine(x0, y0, xm, ym, paint("#fff1c8", 1, stroke=7))
        if k > 0:
            cv.drawCircle(x, y, 22 * k, paint(GOLD, 1))
            glow(cv, x, y, 90, GOLD, 0.6 * k)
    labels = [("НОГИ", 0, w("НОГ")), ("КОРПУС", 2, w("КОРПУС")), ("РУКА", 4, w("РУКУ"))]
    for lab, i, tn in labels:
        (x, y), _ = nodes[i]
        chip(cv, lab, min(900, x + (140 if i < 4 else -40)), y - 70, c=GOLD, size=34, a=ease_out(lin(t, tn, tn + 0.15)))
    ring(cv, *nodes[4][0], t, w("РУКУ"), dur=0.45, max_r=700, c=GOLD, width=5)
    tips_badge(cv, t, 3, "БЕЙ ВСЕМ ТЕЛОМ", GOLD, -10)


# ============================================================================ таймлайн
SHOTS = [
    (0.0, lambda cv, t, lt: s_hook(cv, t, lt), "none"),
    (cap(2), s_hook2, "flash"),
    (cap(4), s_result, "flash"),
    (cap(6), s_reveal, "impact"),
    (cap(8), s_laugh, "flash"),
    (cap(10), s_stretch, "whip"),
    (cap(12), s_sling, "flash"),
    (cap(13), s_punch, "flash"),
    (cap(14), s_blink, "flash"),
    (cap(16), s_you, "white"),
    (cap(19), s_tendon, "dissolve"),
    (cap(20), s_muscle, "flash"),
    (cap(21), s_spring, "flash"),
    (cap(23), s_load, "flash"),
    (cap(26), s_return, "dissolve"),
    (cap(29), s_throw, "white"),
    (cap(30), s_shoulder, "flash"),
    (cap(34), s_fastest, "flash"),
    (cap(36), s_stuck, "whip"),
    (cap(40), s_howto, "white"),
    (cap(42), s_tip1, "whip"),
    (cap(45), s_tip2, "whip"),
    (cap(47), s_tip2b, "dissolve"),
    (cap(49), s_tip3, "flash"),
    (cap(50), s_chain, "flash"),
    (cap(53), lambda cv, t, lt: s_hook(cv, t, lt, end_mode=True), "whip"),
]

EXTRA_WHITE = []
INVERT = [cap(6), w("ЗАСТРЯНЬ")]


def shot_at(t):
    idx = 0
    for i, (st, _, _) in enumerate(SHOTS):
        if t >= st:
            idx = i
    return idx


def overlays(cv, t):
    """Тайтл хука, водяной знак, шов петли (кольцо у ростомера)."""
    hook = t < cap(6) or t >= w("КОГДА") - 0.25
    if hook:
        if t < cap(6):
            a = 1.0 - lin(t, cap(6) - 0.08, cap(6))
            k = 1.0
        else:
            k = ease_out(lin(t, w("КОГДА") - 0.25, w("КОГДА")))
            a = 1.0
        text(cv, "РЕЗИНОВАЯ СИЛА", 540, 170, "osw", 122, WHITE, a * k, "c", tracking=3, ca=4, glow_c="#ffd27a",
             glow_r=14, grad=("#ffffff", "#ffe0b0"), scale=1.15 - 0.15 * k, blur=(1 - k) * 8)
        w_ = G.text_w("УЖЕ В ТВОИХ НОГАХ", "osw", 44, 2) + 50
        r = skia.RRect.MakeRectXY(skia.Rect(540 - w_ / 2, 258, 540 + w_ / 2, 322), 12, 12)
        cv.drawRRect(r, paint("#070a14", 0.6 * a * k))
        cv.drawRRect(r, paint("#dfe8f5", 0.9 * a * k, stroke=2.4))
        text(cv, "УЖЕ В ТВОИХ НОГАХ", 540, 290, "osw", 44, "#eef4ff", a * k, "c", tracking=2, shadow=0)
    age = t - LOOP_EV if t >= LOOP_EV - 0.001 else t + (T_END - LOOP_EV)
    if 0 <= age < 0.5:
        ring(cv, 400, 1480, age, 0.0, dur=0.5, max_r=760, c=WHITE, width=5)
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
    (w("ПРЫГАЕШЬ") + 0.25, "whoosh", 0.4),
    (w("ТАК"), "pop", 0.4),
    (w("ВВЕРХ") - 0.05, "whoosh", 0.6),
    (w("ВВЕРХ") - 0.05, "hit", 0.35, 0.6),
    (cap(8) + 0.06, "pop", 0.5),
    (w("ОТПУСКАЕТ"), "whoosh", 0.8),
    (w("ОТПУСКАЕТ"), "hit", 0.5, 0.9),
    (cap(12) + 0.55, "whoosh", 0.6),
    (cap(13) + 0.32, "boom", 0.7),
    (w("ПРУЖИНИТ"), "shimmer", 0.9, 1320),
    (w("ТЕПЛО") - 0.1, "pop", 0.4),
    (w("ВВЕРХ", 2) - 0.05, "whoosh", 0.6),
    (w("ТЕЛОМ"), "hit", 0.6, 1.0),
    (w("РУКУ"), "hit", 0.5, 0.8),
]
for _t, _f in ((w("ВЫШЕ"), 1760), (w("ГОМУ-ГОМУ"), 1760), (w("ЛУФФИ"), 2093), (w("РЕЗИНА"), 1568),
               (w("СУХОЖИЛИЯ"), 1318), (w("ЭНЕРГИЮ"), 1760), (w("ДЕВЯНОСТО") + 0.35, 2093), (w("СЕКУНДУ") + 0.2, 1760),
               (w("САМОЕ"), 2093), (w("ГОМУ-ГОМУ", 2), 1760), (w("УПРУГИМИ"), 1568)):
    SFX += [(_t, "shimmer", 1.0, _f), (_t, "hit", 0.25, 0.5)]
for _k in range(9):
    SFX.append((cap(45) + _k * 0.42, "tick", 2.0))
TICKS = [(w("НЕСКОЛЬКО"), w("САНТИМЕТРОВ") + 0.3), (w("ОБРАТНО"), w("ДЕВЯНОСТО") + 0.35),
         (w("ДЕВЯТИ") - 0.1, w("СЕКУНДУ") + 0.2), (w("ЗАПАСАЕТ") - 0.1, w("ЭНЕРГИЮ") + 0.4)]
