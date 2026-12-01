"""26 планов ролика. Каждый план: функция draw(cv, t, lt), t — общее время, lt — от начала плана.

Время ключевых событий берётся из build/words.json (старт слова в озвучке): w("СЛОВО").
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
                 linear, bg_radial, vignette, comic, hud_card, bar, badge, photon, counter_str)

HERE = Path(__file__).resolve().parent
DATA = json.load(open(HERE / "build" / "words.json", encoding="utf-8"))
WORDS = DATA["words"]
CAPS = DATA["captions"]
T_END = round(DATA["duration"] + 0.33, 2)
LOOP_EV = T_END - 0.10          # вспышка-шов петли


def w(word, n=1):
    """время начала n-го слова, начинающегося с word"""
    k = 0
    for x in WORDS:
        if x["text"].upper().startswith(word.upper()):
            k += 1
            if k == n:
                return x["t"]
    raise KeyError(word)


def cap(i):
    return CAPS[i]["t0"]


# ============================================================================ общие фоны
def room(cv, t, lit=1.0, adapt=0.0, edges=0.0, red=0.0, cam=(0, 0, 1.0)):
    """Комната: lit — свет лампы, adapt — темновая адаптация (сине-серая видимость), edges — неоновые контуры."""
    dark = "#020306"
    nite = "#1a2740"
    wall = mix(mix(dark, nite, adapt), "#4b3a4a", lit)
    wall2 = mix(mix(dark, "#101a2e", adapt), "#2c2030", lit)
    floor = mix(mix(dark, "#121c30", adapt), "#3a2a2c", lit)
    bg_radial(cv, 540, 760, 1300, wall, wall2)
    cv.drawRect(skia.Rect(0, 1420, W, H), paint(shader=linear(0, 1420, 0, H, [col(floor), col(mix(floor, "#000000", 0.6))])))
    cv.drawLine(0, 1420, W, 1420, paint(mix(dark, "#2a3a58", adapt * 0.8 + lit * 0.4), 1, stroke=4))
    # окно с луной
    wx, wy, ww, wh = 70, 360, 300, 420
    sky = mix(mix("#05070e", "#16264a", adapt), "#1a2a50", lit)
    cv.drawRect(skia.Rect(wx, wy, wx + ww, wy + wh), paint(shader=linear(0, wy, 0, wy + wh, [col(sky), col(mix(sky, "#000000", 0.4))])))
    G.moon(cv, wx + 210, wy + 110, 34, a=0.35 + 0.65 * max(adapt, lit * 0.6))
    r_ = G.rnd(7)
    for i in range(18):
        sx, sy = wx + r_.uniform(10, ww - 10), wy + r_.uniform(10, wh - 10)
        cv.drawCircle(sx, sy, r_.uniform(1, 2.6), paint("#ffffff", (0.2 + 0.8 * adapt) * r_.uniform(0.3, 1)))
    frame = mix(mix("#0a0a10", "#2d3e60", adapt), "#6b5a5a", lit)
    cv.drawRect(skia.Rect(wx, wy, wx + ww, wy + wh), paint(frame, 1, stroke=14))
    cv.drawLine(wx + ww / 2, wy, wx + ww / 2, wy + wh, paint(frame, 1, stroke=9))
    cv.drawLine(wx, wy + wh / 2, wx + ww, wy + wh / 2, paint(frame, 1, stroke=9))
    # лунный луч на пол
    beam = path_poly([(wx, wy + wh), (wx + ww, wy + wh), (wx + ww + 420, 1900), (wx - 60, 1900)])
    cv.drawPath(beam, paint("#9fc4ff", 0.05 + 0.10 * adapt, blend="screen"))
    # кровать
    bed_c = mix(mix(dark, "#24304e", adapt), "#6a3a44", lit)
    bed = path_poly([(-40, 1330), (420, 1330), (450, 1560), (-40, 1560)], smooth=0.2)
    cv.drawPath(bed, paint(bed_c))
    cv.drawPath(bed, paint(mix("#000000", "#08101e", adapt), 1, stroke=5))
    pil = path_poly([(30, 1290), (230, 1280), (240, 1340), (20, 1350)], smooth=0.6)
    cv.drawPath(pil, paint(mix(mix(dark, "#3a4a6a", adapt), "#e8d8cc", lit)))
    # полка с книгами
    sh_c = mix(mix(dark, "#1d2a44", adapt), "#5a4038", lit)
    cv.drawRect(skia.Rect(640, 540, 1000, 556), paint(sh_c))
    for i in range(8):
        bx = 650 + i * 40
        hh = 90 + (i * 37 % 40)
        bc = mix(mix(dark, "#22314f", adapt), ["#a33a3a", "#3a6aa3", "#d1a14a", "#4a8a5a"][i % 4], lit)
        cv.drawRect(skia.Rect(bx, 540 - hh, bx + 30, 540), paint(bc))
    # лампа под потолком
    lx, ly = 540, 120
    cv.drawLine(lx, 0, lx, ly, paint(mix("#05050a", "#2a2a36", lit + adapt * 0.5), 1, stroke=5))
    shade = path_poly([(lx - 90, ly + 70), (lx - 40, ly), (lx + 40, ly), (lx + 90, ly + 70)], smooth=0.2)
    cv.drawPath(shade, paint(mix(mix(dark, "#24314c", adapt), "#e8c9a0", lit)))
    if lit > 0:
        glow(cv, lx, ly + 90, 900, "#ffd29a", 0.55 * lit)
        glow(cv, lx, ly + 80, 160, "#fff4dc", 0.9 * lit)
    # выключатель
    C.light_switch(cv, 880, 760, 1.0, on=lit > 0.5)
    # неоновые контуры «каждую тень»
    if edges > 0:
        pe = paint(CYAN, 0.9 * edges, stroke=3.5)
        pg = paint(CYAN, 0.5 * edges, stroke=12, blur=8, blend="screen")
        for p in (bed, pil, beam):
            cv.drawPath(p, pg)
            cv.drawPath(p, pe)
        cv.drawRect(skia.Rect(wx, wy, wx + ww, wy + wh), pg)
        cv.drawRect(skia.Rect(wx, wy, wx + ww, wy + wh), pe)
        for i in range(8):
            bx = 650 + i * 40
            hh = 90 + (i * 37 % 40)
            cv.drawRect(skia.Rect(bx, 540 - hh, bx + 30, 540), pe)
    if red > 0:
        glow(cv, 760, 1200, 900, "#ff1a2a", 0.45 * red)


def dark_overlay(cv, a):
    if a > 0:
        cv.drawRect(skia.Rect(0, 0, W, H), paint("#000000", a))


# ============================================================================ планы
def s_room(cv, t, lt, end_mode=False):
    """A: свет -> щёлк -> тьма. U: финальный кадр петли (свет, рука на выключателе)."""
    ts = cap(1) - 0.16
    lit = 1.0 if (end_mode or t < ts) else 0.0
    sc = 1.0 + 0.012 * lt
    cv.save()
    cv.translate(540, 960)
    cv.scale(sc, sc)
    cv.translate(-540, -960)
    room(cv, t, lit=lit, adapt=0.0)
    C.guy(cv, 520, 700, 1.0, t, pose="switch", mouth="flat" if lit else "open", wide=0 if lit else 1.0,
          rim="#ffd7a8" if lit else "#3a4a6a", rim_a=0.5 if lit else 0.2)
    if not lit:
        dark_overlay(cv, 0.86)
        # «глаза в темноте»
        for sx in (-1, 1):
            ex, ey = 520 + sx * 37, 580
            cv.drawOval(skia.Rect(ex - 20, ey - 15, ex + 20, ey + 15), paint("#ffffff", 0.95))
            cv.drawCircle(ex, ey + 2, 5, paint("#000000"))
        if t > w("СЛЕПОЙ") - 0.05:
            for i, (qx, qy) in enumerate(((700, 430), (360, 470))):
                comic(cv, "?", qx, qy, t, w("СЛЕПОЙ") + i * 0.12, size=110, c=WHITE, rot=0.15 * (1 - 2 * i))
    cv.restore()
    if not end_mode:
        if ts <= t < ts + 0.5:
            comic(cv, "ЩЁЛК!", 860, 600, t, ts, size=92, c=WHITE, dur=0.5)
        ring(cv, 880, 760, t, ts, dur=0.4, max_r=500, c=WHITE, width=4)


def s_adapt(cv, t, lt):
    """B: через полчаса глаза видят комнату в сине-серых тонах; контуры теней."""
    t0 = cap(2)
    adapt = 0.15 + 0.85 * ease_io(lin(t, t0, t0 + 1.4))
    edges = ease_out(lin(t, w("КАЖДУЮ"), w("КАЖДУЮ") + 0.5))
    sc = 1.06 + 0.02 * lt
    cv.save()
    cv.translate(540, 900)
    cv.scale(sc, sc)
    cv.translate(-540, -900)
    room(cv, t, lit=0.0, adapt=adapt, edges=edges)
    C.guy(cv, 520, 700, 1.0, t, pose="idle", look=(math.sin(t * 1.7) * 0.9, 0), rim="#7fb8ff", rim_a=0.5 * adapt,
          eye_glow=0.35 * adapt, mouth="flat")
    dark_overlay(cv, 0.45 * (1 - adapt) + 0.12)
    cv.restore()
    # таймер 00:00 -> 30:00
    k = ease_out(lin(t, t0 + 0.05, t0 + 0.85))
    mins = int(30 * k)
    a = ease_out(lin(t, t0, t0 + 0.15))
    cx, cy = 300, 430
    cv.drawCircle(cx - 115, cy, 28, paint("#0b1224", 0.8 * a))
    cv.drawArc(skia.Rect(cx - 143, cy - 28, cx - 87, cy + 28), -90, 360 * k, False, paint(CYAN, a, stroke=6))
    text(cv, f"{mins:02d}:00", cx + 10, cy, "osw", 64, WHITE, a, "c", ca=2, glow_c=CYAN, glow_r=8)
    text(cv, "МИНУТ В ТЕМНОТЕ", cx + 10, cy + 54, "osw", 26, "#9fb6d8", a, "c", tracking=2, shadow=0)


def aura_red(cv, cx, cy, t, rx=330, ry=620, a=1.0, c1="#ff2a3a", c2="#ff8a8a"):
    """рваная аура-пламя вокруг тела (аддитивно)"""
    for layer, (rr, al, cc) in enumerate(((1.0, 0.55, c1), (0.86, 0.6, c2), (0.7, 0.5, "#ffffff"))):
        pts = []
        n = 44
        for i in range(n):
            ang = i / n * 6.283
            fl = 1 + 0.10 * math.sin(ang * 7 + t * 9 + layer) + 0.07 * math.sin(ang * 13 - t * 12)
            up = 1 + 0.25 * max(0, -math.sin(ang)) * (0.6 + 0.4 * math.sin(t * 6 + i))
            spike = 1.18 if (i % 4 == 0 and math.sin(ang) < 0.2) else 1.0
            pts.append((cx + math.cos(ang) * rx * rr * fl, cy + math.sin(ang) * ry * rr * fl * up * spike))
        cv.drawPath(path_poly(pts, smooth=0.5), paint(cc, al * a * (0.5 if layer == 2 else 1), blur=14 - layer * 3,
                                                       blend="add"))


def bats(cv, t, seed=11, n=9, area=(0, 300, W, 900), a=1.0, c="#120306"):
    r_ = G.rnd(seed)
    for i in range(n):
        x0 = r_.uniform(-200, W + 200)
        y0 = r_.uniform(area[1], area[3])
        sp = r_.uniform(120, 260) * (1 if i % 2 else -1)
        s = r_.uniform(0.8, 1.7)
        x = (x0 + sp * t) % (W + 400) - 200
        y = y0 + 30 * math.sin(t * 2 + i)
        G.bat(cv, x, y, s, t * 3.3 + i * 0.37, c=c, a=a)


def s_reveal(cv, t, lt):
    """C: «Это было ночное зрение Алукарда» — герой, луна, аура, кольца."""
    t0 = cap(4)
    sc = 1.0 + 0.015 * lt
    cv.save()
    cv.translate(540, 960)
    cv.scale(sc, sc)
    cv.translate(-540, -960)
    bg_radial(cv, 540, 700, 1250, "#9a0f1c", "#030102", mid="#3a050b")
    G.moon(cv, 540, 600, 260, c="#ffe9d6", halo="#ff6a5a", a=0.95)
    G.speed_lines(cv, 540, 820, t, n=60, c="#ffd0d0", a=0.22, r0=520)
    bats(cv, t, n=8, area=(0, 260, W, 760))
    aura_red(cv, 540, 1060, t, a=0.75)
    flare = 0.25 + 0.25 * math.sin(t * 3)
    eg = 0.8 + 0.6 * ease_out(lin(t, w("АЛУКАРДА"), w("АЛУКАРДА") + 0.2))
    C.alucard(cv, 540, 720, 0.98, t, eye_glow=eg, flare=flare, glint=lin(t, w("АЛУКАРДА"), w("АЛУКАРДА") + 0.4))
    embers(cv, t, seed=4, n=36, c="#ff3a2a", area=(0, 500, W, H))
    cv.restore()
    rings(cv, 540, 590, t, w("НОЧНОЕ"), c="#ff4a4a", max_r=980, n=2, width=5)
    rings(cv, 540, 590, t, w("АЛУКАРДА"), c=GOLD, max_r=700, n=1, width=4)
    # кандзи + подпись
    if t >= w("НОЧНОЕ"):
        k = ease_out(lin(t, w("НОЧНОЕ"), w("НОЧНОЕ") + 0.14))
        text(cv, "夜目", 540, 168, "jp", 150 * (1.2 - 0.2 * k), "#ffe6e6", k, "c", ca=4, glow_c="#ff5a5a", glow_r=18,
             blur=(1 - k) * 8)
        text(cv, "НОЧНОЕ ЗРЕНИЕ", 540, 290, "osw", 54, WHITE, k, "c", tracking=6, ca=2.5, glow_c="#ff7a7a", glow_r=8)
    chip(cv, "HELLSING", 540, 1650 - 0, c="#ff6a6a", size=26, a=0.75 * ease_out(lin(t, t0 + 0.2, t0 + 0.5)))


def s_face(cv, t, lt):
    """D: крупный план, «ХА-ХА-ХА!», призрачный «Я ПОКАЖУ КАК»."""
    sc = 1.0 + 0.03 * lt
    cv.save()
    cv.translate(540, 900)
    cv.scale(sc, sc)
    cv.translate(-540, -900)
    bg_radial(cv, 540, 820, 1200, "#7a0a14", "#020001", mid="#2a0408")
    G.speed_lines(cv, 540, 820, t, n=80, c="#ffb0b0", a=0.18, r0=560)
    aura_red(cv, 540, 820, t, rx=520, ry=700, a=0.5)
    shake = math.sin(t * 40) * 4 * lin(t, cap(6) + 0.1, cap(6) + 0.2) * (1 - lin(t, cap(6) + 0.9, cap(6) + 1.1))
    C.alucard_head(cv, 540 + shake, 1440, 3.0, t, eye_glow=1.0 + 0.4 * math.sin(t * 6) ** 2,
                   glint=lin(t, w("ПРОКАЧАТЬ"), w("ПРОКАЧАТЬ") + 0.45), laugh=0.5 + 0.5 * math.sin(t * 22) ** 2)
    embers(cv, t, seed=8, n=30, c="#ff3a2a", area=(0, 200, W, H))
    cv.restore()
    comic(cv, "ХА-ХА-ХА!", 760, 360, t, cap(6) + 0.08, size=84, c=WHITE, rot=-0.16, dur=1.3)
    # призрачный нижний тайтл
    a = 0.32 * ease_out(lin(t, cap(6) + 0.3, cap(6) + 0.6))
    text(cv, "Я ПОКАЖУ КАК", 540, 1470, "osw", 120, "#ffd6d6", a, "c", tracking=6, shadow=0.0, ca=3)


def s_hunt(cv, t, lt):
    """E: Алукард в тёмном коридоре, видны только глаза."""
    deep = ease_out(lin(t, w("ТЕМНОТЕ"), w("ТЕМНОТЕ") + 0.5))
    sc = 1.05 + 0.025 * lt
    cv.save()
    cv.translate(540, 900)
    cv.scale(sc, sc)
    cv.translate(-540, -900)
    bg_radial(cv, 540, 700, 1300, "#101626", "#000000")
    # готические арки
    for i, x in enumerate((90, 330, 750, 990)):
        arch = skia.Path()
        arch.moveTo(x - 90, 1500)
        arch.lineTo(x - 90, 620)
        arch.quadTo(x, 380, x + 90, 620)
        arch.lineTo(x + 90, 1500)
        cv.drawPath(arch, paint("#0b1222", 1))
        cv.drawPath(arch, paint("#2a3a5a", 0.5, stroke=6))
    for i in range(3):
        bx = 200 + i * 330
        beam = path_poly([(bx, 0), (bx + 120, 0), (bx + 420, 1600), (bx + 180, 1600)])
        cv.drawPath(beam, paint("#9fb8ff", 0.06, blend="screen"))
    C.alucard(cv, 540, 820, 1.25, t, eye_glow=0.0, rim="#7f9cff", rim_a=0.55, flare=0.2)
    dark_overlay(cv, 0.55 + 0.3 * deep)
    # только глаза
    for sx in (-1, 1):
        ex, ey = 540 + sx * 34 * 1.25, 820 - 128 * 1.25
        glow(cv, ex, ey, 150, "#ff2a2a", 0.9)
        cv.drawOval(skia.Rect(ex - 26, ey - 8, ex + 26, ey + 8), paint("#ff3a3a"))
        cv.drawOval(skia.Rect(ex - 10, ey - 5, ex + 10, ey + 5), paint("#ffe6e6"))
    cv.restore()
    vignette(cv, 0.5 + 0.4 * deep)
    k = ease_out(lin(t, cap(8) + 0.15, cap(8) + 0.35))
    chip(cv, "ОСВЕЩЁННОСТЬ: 0,001 ЛК", 60, 420, c="#8fb3ff", size=30, a=k, align="l")
    bats(cv, t, seed=19, n=5, area=(0, 300, W, 800), c="#000000", a=0.9)


def s_eyes(cv, t, lt):
    """F: глаза ловят каждую каплю света — фотоны летят в зрачки."""
    sc = 1.0 + 0.02 * lt
    cv.save()
    cv.translate(540, 900)
    cv.scale(sc, sc)
    cv.translate(-540, -900)
    bg_radial(cv, 540, 900, 1100, "#2a0408", "#000000")
    C.alucard_head(cv, 540, 1530, 4.6, t, eye_glow=0.9 + 0.5 * ease_out(lin(t, w("КАПЛЮ"), w("КАПЛЮ") + 0.3)),
                   glint=lin(t, cap(10), cap(10) + 0.5), grin=1.0)
    cv.restore()
    eyes = [(540 - 34 * 4.6 * sc, 900 + (1530 - 128 * 4.6 - 900) * sc), (540 + 34 * 4.6 * sc, 900 + (1530 - 128 * 4.6 - 900) * sc)]
    dens = 1 + 2 * ease_out(lin(t, w("КАЖДУЮ", 2), w("КАЖДУЮ", 2) + 0.4))
    r_ = G.rnd(21)
    for i in range(int(26 * dens)):
        st = r_.uniform(0, 1.2)
        per = r_.uniform(0.7, 1.2)
        ph = ((lt - st) / per) % 1.0 if lt > st else -1
        if ph < 0:
            continue
        ex, ey = eyes[i % 2]
        ang = r_.uniform(0, 6.283)
        R = r_.uniform(500, 900)
        sx, sy = ex + math.cos(ang) * R, ey + math.sin(ang) * R
        k = ease_in(ph)
        px, py = sx + (ex - sx) * k, sy + (ey - sy) * k
        k2 = ease_in(max(0, ph - 0.08))
        G.photon(cv, px, py, r=6, c="#ffe39a", a=1 - ph * 0.3, trail=(sx + (ex - sx) * k2, sy + (ey - sy) * k2))
    for e in eyes:
        ring(cv, e[0], e[1], t, w("КАЖДУЮ", 2), dur=0.45, max_r=420, c=GOLD, width=4)


def s_you(cv, t, lt):
    """G: «и твои глаза умеют то же самое» — ты на синем фоне, кольца у глаз."""
    sc = 1.0 + 0.018 * lt
    cv.save()
    cv.translate(540, 960)
    cv.scale(sc, sc)
    cv.translate(-540, -960)
    bg_radial(cv, 540, 820, 1200, "#2c3e6e", "#03050c", mid="#121c38")
    bokeh(cv, t, seed=5, n=16, colors=("#5ec8ff", "#9b7bff", "#ffffff"), a=0.18)
    eg = ease_out(lin(t, w("УМЕЮТ"), w("УМЕЮТ") + 0.4))
    C.guy(cv, 540, 760, 0.98, t, pose="idle", eye_glow=0.6 * eg, mouth="smile", rim="#9fd3ff", rim_a=0.75)
    cv.restore()
    for sx in (-1, 1):
        ex, ey = 540 + sx * 36, 760 - 120
        k = ease_out(lin(t, w("ГЛАЗА", 2), w("ГЛАЗА", 2) + 0.25))
        if k > 0:
            cv.drawCircle(ex, ey, 46 * (0.6 + 0.4 * k), paint(CYAN, 0.9 * k, stroke=4))
            cv.drawCircle(ex, ey, 46 * (0.6 + 0.4 * k), paint(CYAN, 0.5 * k, stroke=12, blur=8, blend="screen"))
        ring(cv, ex, ey, t, w("ГЛАЗА", 2), dur=0.4, max_r=300, c=CYAN, width=3)
    title(cv, "У ТЕБЯ ТОЖЕ", t, w("ТВОИ"), y=210, size=130, grad=("#ffffff", "#b8dcff"), tint=CYAN)


def eye_front(cv, cx, cy, s, pupil, t, iris_c="#3a8a8a", glow_k=0.0):
    """Глаз анфас: склера, радужка с волокнами, зрачок радиуса pupil (в ед. s)."""
    eye = path_poly([(cx - 420 * s, cy), (cx - 200 * s, cy - 190 * s), (cx + 200 * s, cy - 190 * s), (cx + 420 * s, cy),
                     (cx + 200 * s, cy + 170 * s), (cx - 200 * s, cy + 170 * s)], smooth=0.9)
    cv.drawPath(eye, paint(shader=radial(cx, cy, 460 * s, [col("#fbf6f0"), col("#e8d8d2"), col("#b89a98")], [0, 0.7, 1])))
    cv.save()
    cv.clipPath(eye, doAntiAlias=True)
    R = 165 * s
    cv.drawCircle(cx, cy, R, paint(shader=radial(cx, cy, R, [col("#0d2a2e"), col(iris_c), col("#7ad0c0"), col("#123a40")],
                                                    [0, 0.45, 0.82, 1])))
    for i in range(72):
        ang = i / 72 * 6.283
        r0 = pupil * s + 6 * s
        cv.drawLine(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0, cx + math.cos(ang) * R * 0.96,
                    cy + math.sin(ang) * R * 0.96, paint("#0a2024" if i % 2 else "#9ff0dc", 0.35, stroke=2.2 * s))
    cv.drawCircle(cx, cy, R, paint("#081418", 1, stroke=8 * s))
    cv.drawCircle(cx, cy, pupil * s, paint("#020304"))
    if glow_k:
        cv.drawCircle(cx, cy, pupil * s, paint(CYAN, 0.25 * glow_k, blend="screen"))
    cv.drawCircle(cx + 55 * s, cy - 60 * s, 26 * s, paint("#ffffff", 0.9))
    cv.drawCircle(cx - 40 * s, cy + 50 * s, 10 * s, paint("#ffffff", 0.6))
    cv.restore()
    cv.drawPath(eye, paint("#1a0c10", 1, stroke=10 * s))
    lash = path_poly([(cx - 430 * s, cy + 6 * s), (cx - 200 * s, cy - 200 * s), (cx + 200 * s, cy - 200 * s),
                      (cx + 430 * s, cy + 6 * s)], close=False, smooth=1)
    cv.drawPath(lash, paint("#0c0608", 1, stroke=22 * s))


def s_pupil(cv, t, lt):
    """H: зрачок раскрывается 2 -> 8 мм (счётчик, размерная линия)."""
    k = ease_io(lin(t, w("РАСКРЫВАЕТСЯ"), w("МИЛЛИМЕТРОВ") + 0.2))
    mm = 2 + 6 * k
    bg_radial(cv, 540, 900, 1200, mix("#2a3a5a", "#0c1428", k), "#020308")
    bokeh(cv, t, seed=12, n=14, colors=("#5ec8ff", "#3a6aff"), a=0.15)
    s = 1.12 + 0.03 * lt
    pr = 24 + 128 * k  # радиус зрачка
    eye_front(cv, 540, 900, s, pr, t)
    # размерная линия
    a = ease_out(lin(t, w("ДВУХ"), w("ДВУХ") + 0.2))
    y = 900 + 215 * s
    x0, x1 = 540 - pr * s, 540 + pr * s
    if a > 0:
        cv.drawLine(x0, y, x1, y, paint(GOLD, a, stroke=4))
        for xx in (x0, x1):
            cv.drawLine(xx, y - 18, xx, y + 18, paint(GOLD, a, stroke=4))
            cv.drawLine(xx, 900, xx, y, paint(GOLD, a * 0.4, stroke=2))
        text(cv, counter_str(mm, " ММ", dec=0 if k in (0, 1) else 1), 540, 1530, "osw", 120, WHITE, a, "c",
             grad=("#ffffff", "#ffe3a0"), ca=3, glow_c=GOLD, glow_r=12)
    ka = ease_out(lin(t, w("ЗРАЧОК"), w("ЗРАЧОК") + 0.2))
    chip(cv, "ЗРАЧОК", 800, 560, c=CYAN, size=40, a=ka, scale=pop(t, w("ЗРАЧОК")))
    if ka > 0:
        cv.drawLine(740, 590, 540 + pr * s * 0.5, 900 - pr * s * 0.6, paint(CYAN, ka * 0.8, stroke=3))
    title(cv, "ЗРАЧОК", t, cap(14) + 0.05, y=200, size=130, tint=CYAN)


def s_x16(cv, t, lt):
    """I: площадь 2 мм против 8 мм: в большой круг помещается 16 маленьких."""
    bg_radial(cv, 540, 900, 1200, "#141e3a", "#020308")
    bokeh(cv, t, seed=13, n=12, colors=("#ffc83a", "#5ec8ff"), a=0.12)
    sc = 1.0 + 0.02 * lt
    cv.save()
    cv.translate(540, 960)
    cv.scale(sc, sc)
    cv.translate(-540, -960)
    # маленький круг
    cv.drawCircle(220, 900, 60, paint("#05070c"))
    cv.drawCircle(220, 900, 60, paint(CYAN, 1, stroke=5))
    text(cv, "2 ММ", 220, 1010, "osw", 56, WHITE, 1, "c", shadow=0.6)
    # большой
    cx, cy, R = 680, 900, 240
    cv.drawCircle(cx, cy, R, paint("#05070c"))
    rays = ease_out(lin(t, w("СВЕТА", 2) - 0.1, w("СВЕТА", 2) + 0.4))
    if rays:
        for i in range(9):
            xx = cx - 200 + i * 50
            beam = path_poly([(xx - 14, 0), (xx + 14, 0), (xx + 8, cy), (xx - 8, cy)])
            cv.drawPath(beam, paint("#ffe39a", 0.22 * rays, blend="add"))
        glow(cv, cx, cy, 420, "#ffd27a", 0.5 * rays)
    n = int(16 * ease_out(lin(t, cap(18) + 0.05, w("ШЕСТНАДЦАТЬ") + 0.45)))
    for i in range(n):
        gx, gy = i % 4, i // 4
        x = cx - 180 + gx * 120
        y = cy - 180 + gy * 120
        if (x - cx) ** 2 + (y - cy) ** 2 > (R - 40) ** 2 + 2000:
            pass
        sc2 = pop(t, cap(18) + 0.05 + i * 0.045, 0.12)
        cv.drawCircle(x, y, 56 * sc2, paint(GOLD, 0.25 + 0.6 * rays))
        cv.drawCircle(x, y, 56 * sc2, paint(GOLD, 1, stroke=4))
    cv.drawCircle(cx, cy, R, paint(CYAN, 1, stroke=6))
    text(cv, "8 ММ", cx, cy + R + 60, "osw", 56, WHITE, 1, "c", shadow=0.6)
    cv.restore()
    v = max(1, n)
    text(cv, f"×{v}", 540, 330, "osw", 200, WHITE, 1, "c", grad=("#ffffff", "#ffd36a"), ca=4, glow_c=GOLD, glow_r=20,
         scale=1 + 0.12 * (1 - lin(t, w("ШЕСТНАДЦАТЬ"), w("ШЕСТНАДЦАТЬ") + 0.2)) * (t > w("ШЕСТНАДЦАТЬ")))
    chip(cv, "СВЕТА", 540, 470, c=GOLD, size=40, a=ease_out(lin(t, w("СВЕТА", 2), w("СВЕТА", 2) + 0.2)))
    rings(cv, 680, 900, t, w("ШЕСТНАДЦАТЬ"), c=GOLD, max_r=800, n=2)


def eyeball(cv, cx, cy, R, t, retina_k=1.0, rays_k=1.0):
    """Глаз в разрезе: склера, роговица, хрусталик, сетчатка (розовая дуга)."""
    cv.drawCircle(cx, cy, R, paint(shader=radial(cx - R * 0.2, cy, R, [col("#1a2440"), col("#0b1022")])))
    cv.drawCircle(cx, cy, R, paint("#e8e2dc", 1, stroke=14))
    # сетчатка
    ret = skia.Path()
    ret.addArc(skia.Rect(cx - R + 16, cy - R + 16, cx + R - 16, cy + R - 16), -70, 140)
    cv.drawPath(ret, paint(PINK, 0.6 * retina_k, stroke=46, blur=16, blend="screen"))
    cv.drawPath(ret, paint("#ff8ac0", retina_k, stroke=18))
    # роговица и хрусталик
    cor = skia.Path()
    cor.addArc(skia.Rect(cx - R - 60, cy - R * 0.45, cx - R + 120, cy + R * 0.45), 100, 160)
    cv.drawPath(cor, paint("#bfe6ff", 0.9, stroke=8))
    lens = ellipse_path(cx - R * 0.62, cy, R * 0.13, R * 0.3)
    cv.drawPath(lens, paint("#cfe8ff", 0.55))
    cv.drawPath(lens, paint("#ffffff", 0.9, stroke=4))
    # лучи света
    if rays_k:
        fx = cx + R - 22
        for dy in (-0.32, -0.16, 0, 0.16, 0.32):
            y0 = cy + dy * R
            cv.drawLine(cx - R - 400, y0, cx - R * 0.62, y0, paint("#ffe39a", 0.7 * rays_k, stroke=5))
            cv.drawLine(cx - R * 0.62, y0, fx, cy, paint("#ffe39a", 0.7 * rays_k, stroke=5))
        glow(cv, fx, cy, 90, "#ffe39a", 0.8 * rays_k)


def s_retina(cv, t, lt):
    """J: «но главное — сетчатка», затем наезд внутрь сетчатки."""
    bg_radial(cv, 540, 900, 1200, "#141c34", "#020308")
    z0 = w("СЕТЧАТКА") + 0.35
    zk = ease_in(lin(t, z0, cap(22)))
    sc = 1.0 + 0.02 * lt + 5.0 * zk
    cx, cy, R = 480, 950, 380
    fx = cx + R - 22
    cv.save()
    cv.translate(fx, cy)
    cv.scale(sc, sc)
    cv.translate(-fx, -cy)
    eyeball(cv, cx, cy, R, t, retina_k=0.6 + 0.4 * ease_out(lin(t, w("СЕТЧАТКА"), w("СЕТЧАТКА") + 0.2)))
    cv.restore()
    ka = ease_out(lin(t, w("СЕТЧАТКА"), w("СЕТЧАТКА") + 0.15)) * (1 - zk)
    chip(cv, "СЕТЧАТКА", 860, 620, c=PINK, size=40, a=ka)
    title(cv, "СЕТЧАТКА", t, w("СЕТЧАТКА"), y=230, size=140, tint=PINK, glow_c="#ff9ad0", grad=("#ffffff", "#ffc6e0"),
          t1=cap(22) + 0.05)
    ring(cv, fx, cy, t, w("СЕТЧАТКА"), dur=0.45, max_r=700, c=PINK, width=5)
    chip(cv, f"×{int(1 + 999 * zk ** 2):,}".replace(",", " "), 540, 100, c="#c8d6ff", size=34, a=0.9 * lin(t, z0, z0 + 0.1))


def rod(cv, x, y, h, w_, t, discs=12, bleach=0.0, lit=0.0, k_disc=None, a=1.0):
    """Палочка: наружный сегмент с дисками родопсина (розовые), внутренний сегмент, ядро."""
    top = y - h
    os_h = h * 0.48
    outer = skia.RRect.MakeRectXY(skia.Rect(x - w_ / 2, top, x + w_ / 2, top + os_h), w_ / 2, w_ / 2)
    cv.drawRRect(outer, paint("#3a2a5a", a))
    for i in range(discs):
        yy = top + 10 + i * (os_h - 20) / discs
        bl = bleach if k_disc is None else k_disc(i)
        c = mix("#ff5fa8", "#b8b0c4", clamp(bl))
        cv.drawRoundRect(skia.Rect(x - w_ / 2 + 5, yy, x + w_ / 2 - 5, yy + (os_h - 20) / discs - 3), 4, 4, paint(c, a))
    inner = skia.RRect.MakeRectXY(skia.Rect(x - w_ * 0.42, top + os_h - 4, x + w_ * 0.42, y), w_ * 0.3, w_ * 0.3)
    cv.drawRRect(inner, paint("#5a4a8a", a))
    cv.drawCircle(x, y - h * 0.18, w_ * 0.3, paint("#2a1a4a", a))
    cv.drawRRect(outer, paint("#e8d8ff", 0.7 * a, stroke=2.5))
    cv.drawRRect(inner, paint("#e8d8ff", 0.5 * a, stroke=2.5))
    if lit > 0:
        lk = clamp(lit)
        rr = skia.RRect.MakeRectXY(skia.Rect(x - w_ / 2 - 4, top - 4, x + w_ / 2 + 4, top + (h + 8) * lk), w_ / 2, w_ / 2)
        cv.drawRRect(rr, paint(CYAN, 0.55, stroke=14, blur=10, blend="screen"))
        cv.drawRRect(rr, paint("#c8f4ff", 0.95, stroke=4))


def cone(cv, x, y, h, w_, c="#ffd27a", a=1.0):
    p = path_poly([(x - w_ / 2, y), (x - w_ / 2, y - h * 0.45), (x, y - h * 0.72), (x + w_ / 2, y - h * 0.45), (x + w_ / 2, y)],
                  smooth=0.4)
    cv.drawPath(p, paint(c, 0.85 * a))
    cv.drawPath(p, paint("#fff3c8", 0.8 * a, stroke=2.5))


def s_rods(cv, t, lt):
    """K: поле палочек; счётчик 0 -> 120 000 000."""
    bg_radial(cv, 540, 800, 1300, "#1a1030", "#04020a")
    zin = 1.0 + 0.3 * (1 - ease_out(lin(t, cap(22), cap(22) + 0.5))) + 0.02 * lt
    cv.save()
    cv.translate(540, 1100)
    cv.scale(zin, zin)
    cv.translate(-540, -1100)
    for row in range(5):
        yb = 760 + row * 230
        sc = 0.6 + row * 0.16
        n = int(11 - row)
        for i in range(n + 2):
            x = (i - 0.5) * W / n + (row % 2) * W / n / 2
            if (i * 7 + row * 3) % 9 == 4:
                cone(cv, x, yb, 300 * sc, 60 * sc, a=0.95)
            else:
                rod(cv, x, yb, 420 * sc, 46 * sc, t, discs=9, a=0.95)
        cv.drawRect(skia.Rect(0, yb - 20, W, yb + 230), paint("#04020a", 0.25))
    cv.restore()
    vignette(cv, 0.7)
    k = lin(t, w("СТО"), w("ПАЛОЧЕК") + 0.1)
    v = 0 if k <= 0 else 120_000_000 * (10 ** (8 * (k - 1)) if k < 1 else 1)
    a = ease_out(lin(t, w("СТО") - 0.1, w("СТО") + 0.1))
    text(cv, counter_str(v), 540, 300, "osw", 128, WHITE, a, "c", grad=("#ffffff", "#ffe3a0"), ca=3, glow_c=GOLD,
         glow_r=14, scale=1 + 0.08 * (k >= 1) * (1 - lin(t, w("ПАЛОЧЕК") + 0.1, w("ПАЛОЧЕК") + 0.3)))
    chip(cv, "ПАЛОЧЕК В КАЖДОМ ГЛАЗУ", 540, 420, c=CYAN, size=34, a=ease_out(lin(t, w("ПАЛОЧЕК"), w("ПАЛОЧЕК") + 0.2)))
    chip(cv, "КОЛБОЧЕК: ~6 000 000", 540, 1600, c="#ffd27a", size=30, a=0.9 * ease_out(lin(t, cap(22) + 0.3, cap(22) + 0.6)))
    chip(cv, "×1 000", 540, 100, c="#c8d6ff", size=34, a=0.9)
    rings(cv, 540, 300, t, w("ПАЛОЧЕК"), c=GOLD, max_r=700, n=1)


def s_photon(cv, t, lt):
    """L: одна палочка ловит один фотон."""
    bg_radial(cv, 640, 900, 1200, "#141a34", "#020308")
    bokeh(cv, t, seed=31, n=10, colors=("#9b7bff", "#5ec8ff"), a=0.12)
    hit = w("ФОТОН") - 0.05
    lit = ease_out(lin(t, hit, hit + 0.35))
    sc = 1.0 + 0.025 * lt
    cv.save()
    cv.translate(700, 1000)
    cv.scale(sc, sc)
    cv.translate(-700, -1000)
    rod(cv, 700, 1560, 1000, 150, t, discs=14, lit=lit)
    for dx in (-330, 330):
        rod(cv, 700 + dx, 1560, 900, 120, t, discs=12, a=0.35)
    cv.restore()
    # фотон: волна-хвост и точка
    st = w("ОДНА")
    k = ease_io(lin(t, st, hit))
    if st <= t <= hit + 0.05:
        x0, y0, x1, y1 = 60, 260, 700, 600
        px, py = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        pts = []
        for i in range(30):
            q = max(0, k - i * 0.012)
            qx, qy = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            nx, ny = -(y1 - y0), (x1 - x0)
            d = math.hypot(nx, ny)
            amp = 18 * math.sin(i * 0.9 - t * 30)
            pts.append((qx + nx / d * amp, qy + ny / d * amp))
        cv.drawPath(path_poly(pts, close=False, smooth=1), paint("#ffe39a", 0.8, stroke=4, blend="add"))
        G.photon(cv, px, py, r=12)
    rings(cv, 700, 600, t, hit, c=CYAN, max_r=800, n=2)
    chip(cv, "ПАЛОЧКА", 300, 1180, c="#c8b8ff", size=36, a=ease_out(lin(t, cap(25), cap(25) + 0.2)))
    title(cv, "1 ФОТОН", t, w("ОДИН", 2) if False else hit, y=230, size=170, c=WHITE, grad=("#ffffff", "#ffd36a"),
          tint=GOLD, glow_c=GOLD, extrude=8, ex_col="#7a4a08")


def s_bleach(cv, t, lt):
    """M: яркий свет выжигает родопсин."""
    bg_radial(cv, 540, 700, 1300, "#3a2a3a", "#05030a")
    glow(cv, 540, -100, 1100, "#fff2d0", 0.8)
    for i in range(9):
        xx = 60 + i * 120
        beam = path_poly([(xx - 30, 0), (xx + 30, 0), (xx + 14, 1700), (xx - 14, 1700)])
        cv.drawPath(beam, paint("#fff2d0", 0.08, blend="add"))
    t0 = w("ВЫЖИГАЕТ")
    sc = 1.0 + 0.02 * lt
    cv.save()
    cv.translate(540, 1100)
    cv.scale(sc, sc)
    cv.translate(-540, -1100)
    for i, x in enumerate((180, 400, 620, 840)):
        def kd(j, x=x, i=i):
            return lin(t, t0 + j * 0.05 + i * 0.04, t0 + j * 0.05 + i * 0.04 + 0.25)
        rod(cv, x, 1650, 1100, 150, t, discs=12, k_disc=kd)
    cv.restore()
    # искры распада
    r_ = G.rnd(41)
    if t > t0:
        for i in range(40):
            st = t0 + r_.uniform(0, 0.8)
            ph = (t - st) / 0.6
            if 0 < ph < 1:
                x = r_.choice([180, 400, 620, 840]) + r_.normal(0, 40)
                y = 600 + r_.uniform(0, 520) - ph * 120
                cv.drawCircle(x, y, 5 * (1 - ph), paint("#ffd0ec", 1 - ph, blend="add"))
    ka = ease_out(lin(t, w("РОДОПСИН"), w("РОДОПСИН") + 0.15))
    chip(cv, "РОДОПСИН", 540, 420, c=PINK, size=44, a=ka, scale=pop(t, w("РОДОПСИН")))
    title(cv, "ВЫЖИГАЕТ", t, t0, y=220, size=150, c="#ffe0e8", grad=("#ffffff", "#ffb0c0"), tint=RED, glow_c="#ff6a8a",
          shake=3.0)


def s_regen(cv, t, lt):
    """N: в темноте родопсин восстанавливается ~30 минут."""
    bg_radial(cv, 540, 900, 1300, "#0e1530", "#010206")
    bokeh(cv, t, seed=51, n=12, colors=("#ff6fae", "#9b7bff"), a=0.13)
    t0 = cap(31) + 0.1
    t1 = w("ТРИДЦАТЬ") + 0.1
    k = lin(t, t0, t1)
    sc = 1.0 + 0.02 * lt
    cv.save()
    cv.translate(540, 1100)
    cv.scale(sc, sc)
    cv.translate(-540, -1100)
    for i, x in enumerate((180, 400, 620, 840)):
        def kd(j, i=i):
            jj = 11 - j
            return 1 - lin(k, (jj * 4 + i) / 52, (jj * 4 + i) / 52 + 0.1)
        rod(cv, x, 1650, 1100, 150, t, discs=12, k_disc=kd)
    cv.restore()
    # кольцо-таймер
    cx, cy, R = 540, 330, 130
    a = ease_out(lin(t, cap(31), cap(31) + 0.2))
    cv.drawCircle(cx, cy, R, paint("#060a16", 0.85 * a))
    cv.drawCircle(cx, cy, R, paint("#2a3456", a, stroke=14))
    cv.drawArc(skia.Rect(cx - R, cy - R, cx + R, cy + R), -90, 360 * ease_io(k), False, paint(GREEN, a, stroke=14))
    cv.drawArc(skia.Rect(cx - R, cy - R, cx + R, cy + R), -90, 360 * ease_io(k), False,
               paint(GREEN, 0.5 * a, stroke=30, blur=12, blend="screen"))
    mins = int(round(30 * ease_io(k)))
    pulse = 1 + 0.15 * (1 - lin(t, w("ТРИДЦАТЬ"), w("ТРИДЦАТЬ") + 0.25)) * (t > w("ТРИДЦАТЬ"))
    text(cv, str(mins), cx, cy - 10, "osw", 110, WHITE, a, "c", grad=("#ffffff", "#c8ffe0"), scale=pulse, ca=2)
    text(cv, "МИН", cx, cy + 66, "osw", 34, "#9fd8b8", a, "c", tracking=3, shadow=0)
    rings(cv, cx, cy, t, w("ТРИДЦАТЬ"), c=GREEN, max_r=600, n=2)
    chip(cv, "РОДОПСИН ВОССТАНАВЛИВАЕТСЯ", 540, 560, c=PINK, size=30, a=ease_out(lin(t, w("ВОССТАНАВЛИВАЕТСЯ"),
                                                                                       w("ВОССТАНАВЛИВАЕТСЯ") + 0.2)))


def sens_value(k):
    return 10 ** (6 * clamp(k))


def s_sens(cv, t, lt):
    """O: чувствительность ×1 -> ×1 000 000, комната проявляется."""
    t0, t1 = w("СТАНОВИТСЯ") - 0.1, w("МИЛЛИОН") + 0.15
    k = lin(t, t0, t1)
    v = sens_value(k)
    step = int(math.log10(max(1, v)))
    # пульс масштаба на каждом порядке
    tstep = t0 + (step / 6) * (t1 - t0)
    pul = 1 + 0.035 * (1 - lin(t, tstep, tstep + 0.12)) if step > 0 else 1
    cv.save()
    cv.translate(540, 960)
    cv.scale(1.08 * pul, 1.08 * pul)
    cv.translate(-540, -960)
    room(cv, t, lit=0.0, adapt=0.05 + 0.95 * ease_io(k), edges=0.6 * lin(t, t1 - 0.1, t1 + 0.2))
    C.guy(cv, 520, 760, 0.95, t, pose="idle", eye_glow=0.2 + 0.8 * k, look=(math.sin(t * 1.4), 0), rim="#7fb8ff",
          rim_a=0.5 * k)
    dark_overlay(cv, 0.55 * (1 - k))
    cv.restore()
    hud_card(cv, 140, 210, 800, 250, a=1.0, c="#8fb3ff", title_s="ЧУВСТВИТЕЛЬНОСТЬ ГЛАЗА")
    text(cv, "×" + counter_str(v), 540, 345, "osw", 120, WHITE, 1, "c", grad=("#ffffff", "#ffe3a0"), ca=3,
         glow_c=GOLD, glow_r=12, scale=pul)
    bar(cv, 190, 420, 700, 16, k, GOLD)
    rings(cv, 540, 345, t, w("МИЛЛИОН"), c=GOLD, max_r=900, n=2)


def s_phone(cv, t, lt):
    """P: одна вспышка — и всё сначала."""
    tf = w("ВСПЫШКА") + 0.05
    after = t > tf + 0.12
    on = ease_out(lin(t, tf - 0.25, tf))
    cv.save()
    cv.translate(540, 960)
    cv.scale(1.1 + 0.02 * lt, 1.1 + 0.02 * lt)
    cv.translate(-540, -960)
    room(cv, t, lit=0.0, adapt=0.0 if after else 1.0)

    def prop(cv_, hands):
        cx = (hands[0][0] + hands[1][0]) / 2
        C.phone(cv_, cx, hands[0][1] - 40, 1.1, on=0 if after else on)
    C.guy(cv, 520, 760, 0.95, t, pose="phone", prop_fn=prop, eyes_closed=(after, after), mouth="open" if after else "flat",
          rim="#7fb8ff", rim_a=0.4, eye_glow=0 if after else 0.3)
    if after:
        dark_overlay(cv, 0.8)
    cv.restore()
    comic(cv, "ВСПЫХ!", 790, 620, t, tf, size=100, c=WHITE, dur=0.6, rot=0.14)
    hud_card(cv, 140, 210, 800, 210, a=1.0, c="#8fb3ff" if not after else RED, title_s="ЧУВСТВИТЕЛЬНОСТЬ ГЛАЗА",
             title_c="#8fb3ff" if not after else RED)
    k = 1 - ease_out(lin(t, tf, tf + 0.35))
    v = sens_value(k)
    text(cv, "×" + counter_str(v), 540, 320, "osw", 100, WHITE if not after else "#ffd0d8", 1, "c", ca=3,
         glow_c=GOLD if not after else RED, glow_r=12)
    bar(cv, 190, 385, 700, 14, k, GOLD if k > 0.5 else RED)
    title(cv, "ВСЁ СНАЧАЛА", t, w("ВСЁ"), y=1560, size=130, c="#ffd6de", grad=("#ffffff", "#ff9ab0"), tint=RED,
          glow_c="#ff5a7a", shake=4.0, extrude=6, ex_col="#5a0a1a")


def s_howto(cv, t, lt):
    """Q: «Как прокачать ночное зрение?» — Алукард с разведёнными руками."""
    sc = 1.0 + 0.015 * lt
    cv.save()
    cv.translate(540, 960)
    cv.scale(sc, sc)
    cv.translate(-540, -960)
    bg_radial(cv, 540, 820, 1250, "#8a0d18", "#030102", mid="#300408")
    G.moon(cv, 540, 760, 300, c="#ffe9d6", halo="#ff6a5a", a=0.9)
    G.speed_lines(cv, 540, 900, t, n=70, c="#ffd0d0", a=0.2, r0=560)
    bats(cv, t, seed=23, n=10, area=(0, 420, W, 980))
    aura_red(cv, 540, 1150, t, rx=420, ry=640, a=0.85)
    C.alucard(cv, 540, 820, 0.95, t, eye_glow=1.3, arms="open", flare=0.6, glint=lin(t, cap(39) + 0.4, cap(39) + 0.9))
    embers(cv, t, seed=9, n=50, c="#ff3a2a", area=(0, 500, W, H))
    cv.restore()
    a1 = ease_out(lin(t, cap(39) + 0.05, cap(39) + 0.2))
    text(cv, "КАК ПРОКАЧАТЬ", 540, 120, "osw", 50, "#e8d0d0", a1, "c", tracking=6, shadow=0.7)
    title(cv, "НОЧНОЕ ЗРЕНИЕ", t, w("НОЧНОЕ", 2), y=220, size=130, tint=RED, glow_c="#ff6a6a",
          grad=("#ffffff", "#ffc8c8"))
    rings(cv, 540, 690, t, w("НОЧНОЕ", 2), c="#ff4a4a", max_r=950, n=2)


def tips_badge(cv, t, n, label, c, t0):
    badge(cv, n, label, 90, 120, c, t=t, t0=t0)
    for i in range(3):
        on = i < n
        cv.drawCircle(830 + i * 56, 120, 18 if i == n - 1 else 14, paint([RED, CYAN, GOLD][i] if on else "#3a4056", 1))
        if i == n - 1:
            cv.drawCircle(830 + i * 56, 120, 26, paint([RED, CYAN, GOLD][i], 0.5, stroke=3))


def s_tip1(cv, t, lt):
    """R1: совет 1 — красный фонарик."""
    on = ease_out(lin(t, w("КРАСНЫЙ") - 0.1, w("КРАСНЫЙ") + 0.1))
    cv.save()
    cv.translate(540, 960)
    cv.scale(1.04 + 0.02 * lt, 1.04 + 0.02 * lt)
    cv.translate(-540, -960)
    room(cv, t, lit=0.0, adapt=0.85)
    dark_overlay(cv, 0.35)
    hand_pos = []

    def prop(cv_, hands):
        hand_pos.append(hands[1])
        C.torch(cv_, hands[1][0] - 10, hands[1][1], 1.2, ang=0.35, on=on)
    C.guy(cv, 470, 760, 0.95, t, pose="torch", prop_fn=prop, eye_glow=0.4, rim="#ff5a5a", rim_a=0.6 * on)
    if hand_pos:
        hx, hy = hand_pos[0]
        bx, by = hx + 130, hy + 50
        beam = path_poly([(bx, by - 20), (bx + 700, by + 260), (bx + 560, by + 640), (bx, by + 20)], smooth=0.2)
        cv.drawPath(beam, paint(shader=linear(bx, by, bx + 650, by + 450, [col("#ff2a2a", 0.55 * on), col("#ff2a2a", 0)]),
                                blend="add"))
        glow(cv, bx, by, 120, "#ff3a3a", 0.9 * on)
        glow(cv, bx + 560, by + 520, 380, "#ff1a2a", 0.35 * on)
    cv.restore()
    glow(cv, 700, 1100, 1100, "#ff1a2a", 0.18 * on)
    tips_badge(cv, t, 1, "КРАСНЫЙ СВЕТ", RED, cap(41))


def s_tip1b(cv, t, lt):
    """R2: красные фотоны отскакивают от палочек, родопсин цел."""
    bg_radial(cv, 540, 900, 1300, "#2a0a14", "#030104")
    sc = 1.0 + 0.02 * lt
    cv.save()
    cv.translate(540, 1100)
    cv.scale(sc, sc)
    cv.translate(-540, -1100)
    xs = (200, 420, 640, 860)
    for x in xs:
        rod(cv, x, 1600, 1000, 140, t, discs=12)
    r_ = G.rnd(61)
    for i in range(14):
        st = cap(42) + r_.uniform(0, 2.2)
        ph = (t - st) / 0.7
        if 0 < ph < 1:
            x = r_.choice(xs) + r_.uniform(-40, 40)
            yt = 600
            if ph < 0.5:
                y = -60 + (yt + 60) * (ph / 0.5)
                xx = x - 120 * (1 - ph / 0.5)
            else:
                q = (ph - 0.5) / 0.5
                y = yt - 380 * q
                xx = x + 160 * q
            G.photon(cv, xx, y, r=9, c="#ff3a3a", a=1 - max(0, ph - 0.7) / 0.3)
            if 0.45 < ph < 0.7:
                G.cross(cv, x, yt - 30, 1.1, RED, clamp(1 - abs(ph - 0.55) * 6))
    cv.restore()
    hud_card(cv, 160, 300, 760, 170, c=PINK, title_s="РОДОПСИН")
    bar(cv, 200, 395, 580, 22, 1.0, PINK)
    text(cv, "100%", 860, 405, "osw", 46, WHITE, 1, "c", shadow=0.3)
    if t > w("РОДОПСИН", 2):
        k = pop(t, w("РОДОПСИН", 2), 0.14)
        G.check(cv, 860, 300, 1.4 * k, GREEN)
    chip(cv, "ПАЛОЧКИ НЕ ВИДЯТ КРАСНЫЙ", 540, 1560, c=RED, size=32, a=ease_out(lin(t, w("ВИДЯТ"), w("ВИДЯТ") + 0.2)))
    tips_badge(cv, t, 1, "КРАСНЫЙ СВЕТ", RED, -10)


def night_sky(cv, t, star_k=0.15, seed=71):
    bg_radial(cv, 540, 1500, 1700, "#1a2a52", "#02030a", mid="#0a1430")
    r_ = G.rnd(seed)
    for i in range(160):
        x, y = r_.uniform(0, W), r_.uniform(0, 1250)
        s = r_.uniform(0.8, 2.6)
        tw = 0.5 + 0.5 * math.sin(t * r_.uniform(1, 4) + i)
        cv.drawCircle(x, y, s, paint("#ffffff", r_.uniform(0.2, 0.9) * tw))
    # горизонт: лес
    p = skia.Path()
    p.moveTo(0, H)
    x = 0
    while x <= W + 40:
        hh = 1350 + 60 * math.sin(x * 0.02) + (40 if (x // 40) % 2 else -30)
        p.lineTo(x, hh)
        p.lineTo(x + 20, hh - 70)
        x += 40
    p.lineTo(W, H)
    p.close()
    cv.drawPath(p, paint("#03050c"))
    # слабая звезда
    sx, sy = 700, 430
    glow(cv, sx, sy, 60 * (0.5 + star_k), "#e8f0ff", 0.8 * star_k)
    cv.drawCircle(sx, sy, 3 + 4 * star_k, paint("#ffffff", 0.2 + 0.8 * star_k))
    return sx, sy


def s_tip2(cv, t, lt):
    """S1: совет 2 — слабая звезда, взгляд прямо — не видно."""
    sc = 1.0 + 0.015 * lt
    cv.save()
    cv.translate(540, 960)
    cv.scale(sc, sc)
    cv.translate(-540, -960)
    sx, sy = night_sky(cv, t, star_k=0.12)
    C.guy_back(cv, 540, 1380, 0.78, t, rim="#8fb3ff", rim_a=0.55)
    cv.restore()
    a = ease_out(lin(t, cap(46) + 0.1, cap(46) + 0.3))
    # прямой взгляд
    cv.drawLine(540, 1220, sx, sy + 30, paint(CYAN, 0.7 * a, stroke=4))
    for k in range(0, 360, 24):
        cv.drawArc(skia.Rect(sx - 60, sy - 60, sx + 60, sy + 60), k, 12, False, paint("#ffffff", 0.7 * a, stroke=3))
    text(cv, "?", sx + 90, sy - 50, "monti", 80, WHITE, a, "c", outline=12, ocol="#1a0c22")
    tips_badge(cv, t, 2, "СМОТРИ МИМО", CYAN, cap(46))


def s_tip2b(cv, t, lt):
    """S2: карта сетчатки: в центре палочек нет, пик плотности около 20°."""
    bg_radial(cv, 540, 800, 1300, "#101a34", "#020308")
    cx, cy, R = 540, 720, 330
    a = ease_out(lin(t, cap(47), cap(47) + 0.25))
    cv.drawCircle(cx, cy, R, paint("#0a0e1e", a))
    r_ = G.rnd(81)
    for i in range(900):
        rr = math.sqrt(r_.uniform(0, 1)) * R
        dens = clamp(rr / (R * 0.36)) * (1.0 if rr < R * 0.36 else 1.0 - 0.45 * (rr - R * 0.36) / (R * 0.64))
        if r_.uniform() > dens:
            continue
        ang = r_.uniform(0, 6.283)
        cv.drawCircle(cx + math.cos(ang) * rr, cy + math.sin(ang) * rr, 4, paint("#c8b8ff", 0.85 * a))
    cv.drawCircle(cx, cy, R, paint(CYAN, a, stroke=4))
    kf = ease_out(lin(t, w("ПАЛОЧЕК", 2), w("ПАЛОЧЕК", 2) + 0.2))
    cv.drawCircle(cx, cy, 70, paint(RED, 0.25 * kf, blend="screen"))
    cv.drawCircle(cx, cy, 70, paint(RED, kf, stroke=5))
    text(cv, "0", cx, cy, "osw", 70, RED, kf, "c", glow_c=RED, glow_r=8)
    chip(cv, "ЦЕНТР: 0 ПАЛОЧЕК", cx, cy - R - 60, c=RED, size=34, a=kf)
    # график плотности
    gx0, gx1, gy = 120, 960, 1430
    ka = ease_out(lin(t, w("ПОЭТОМУ"), w("ПОЭТОМУ") + 0.3))
    cv.drawLine(gx0, gy, gx1, gy, paint("#8fa0c8", a, stroke=3))
    pts = []
    for i in range(61):
        deg = -60 + i * 2
        d = abs(deg)
        v = (d / 20) if d < 20 else max(0.25, 1 - (d - 20) / 55)
        v = 0 if d < 1.5 else v
        pts.append((gx0 + (gx1 - gx0) * i / 60, gy - 260 * v))
    path = path_poly(pts, close=False, smooth=0.8)
    cv.drawPath(path, paint(CYAN, 0.5 * a, stroke=14, blur=8, blend="screen"))
    cv.drawPath(path, paint(CYAN, a, stroke=5))
    for deg, lab in ((-20, "20°"), (0, "0°"), (20, "20°")):
        x = gx0 + (gx1 - gx0) * (deg + 60) / 120
        text(cv, lab, x, gy + 44, "osw", 36, WHITE if deg else RED, a, "c", shadow=0)
    if ka > 0:
        for deg in (-20, 20):
            x = gx0 + (gx1 - gx0) * (deg + 60) / 120
            cv.drawCircle(x, gy - 260, 16, paint(GOLD, ka))
            ring(cv, x, gy - 260, t, w("ПОЭТОМУ"), dur=0.4, max_r=200, c=GOLD, width=3)
    text(cv, "ПЛОТНОСТЬ ПАЛОЧЕК", 540, 1120, "osw", 34, "#9fb6d8", a, "c", tracking=3, shadow=0)
    tips_badge(cv, t, 2, "СМОТРИ МИМО", CYAN, -10)


def s_tip2c(cv, t, lt):
    """S3: взгляд на 20° в сторону — звезда видна краем глаза."""
    k = ease_io(lin(t, cap(50), cap(50) + 0.5))
    sc = 1.0 + 0.02 * lt
    cv.save()
    cv.translate(540, 960)
    cv.scale(sc, sc)
    cv.translate(-540, -960)
    sx, sy = night_sky(cv, t, star_k=0.12 + 0.88 * k)
    C.guy_back(cv, 540, 1380, 0.78, t, rim="#8fb3ff", rim_a=0.55, look_x=-k)
    cv.restore()
    gx, gy = sx - 330 * k, sy + 120 * k
    cv.drawLine(540, 1220, gx, gy, paint(CYAN, 0.8, stroke=4))
    if k > 0.05:
        a1 = math.degrees(math.atan2(sy + 30 - 1220, sx - 540))
        a2 = math.degrees(math.atan2(gy - 1220, gx - 540))
        cv.drawLine(540, 1220, sx, sy + 30, paint("#ffffff", 0.35 * k, stroke=3))
        cv.drawArc(skia.Rect(540 - 300, 1220 - 300, 540 + 300, 1220 + 300), a2, a1 - a2, False, paint(GOLD, k, stroke=6))
        mid = math.radians((a1 + a2) / 2)
        chip(cv, "20°", 540 + math.cos(mid) * 380, 1220 + math.sin(mid) * 380, c=GOLD, size=40, a=k)
    ring(cv, sx, sy, t, cap(50) + 0.45, dur=0.45, max_r=300, c=CYAN, width=4)
    if t > cap(50) + 0.45:
        cv.drawCircle(sx, sy, 70, paint(CYAN, 0.9, stroke=4))
        G.check(cv, sx + 100, sy - 60, 1.3 * pop(t, cap(50) + 0.45), GREEN)
    tips_badge(cv, t, 2, "СМОТРИ МИМО", CYAN, -10)


def s_tip3(cv, t, lt, phase=0):
    """T1–T3: совет 3 — закрой один глаз перед светом.
    phase 0: закрыл глаз ладонью; 1: свет включён; 2: свет выключен, открыл сохранённый глаз."""
    lit = 1.0 if phase == 1 else 0.0
    sc = 1.0 + 0.02 * lt
    cv.save()
    cv.translate(540, 1000)
    cv.scale(sc, sc)
    cv.translate(-540, -1000)
    if lit:
        bg_radial(cv, 540, 600, 1400, "#6a5060", "#1a1018", mid="#3a2a34")
        glow(cv, 540, 0, 900, "#ffd29a", 0.6)
    else:
        bg_radial(cv, 540, 900, 1300, "#1a2848", "#02040a", mid="#0a1226")
    s = 2.7
    hx, hy = 540, 1500
    eyes_closed = (phase < 2, False) if phase < 2 else (False, False)
    glow_k = 0.22 if phase == 2 else (0.12 if phase == 0 else 0.0)
    C.guy_head(cv, hx, hy, s, t, eyes_closed=eyes_closed, eye_glow=glow_k, mouth="flat" if phase != 1 else "open",
               rim="#ffd7a8" if lit else "#7fb8ff", rim_a=0.6, blink=False)
    if phase == 2:
        dark_overlay(cv, 0.3)
        # «сохранённый» глаз (левый на экране) светится
        ex, ey = hx - 37 * s, hy - 122 * s
        glow(cv, ex, ey, 130, CYAN, 0.35)
        cv.drawCircle(ex, ey + 8, 26, paint(CYAN, 0.35, blend="screen"))
    if phase < 2:
        # ладонь закрывает левый (на экране) глаз: рукав, ладонь, четыре пальца, большой палец
        def Q(px, py):
            return (hx + px * s, hy + py * s)
        sleeve = C.limb([Q(-200, 120), Q(-150, 10), Q(-112, -52)], [86 * s, 80 * s, 70 * s])
        G.shaded(cv, sleeve, C.GUY["hood"], C.GUY["hood_sh"], sdx=-10 * s, ow=6 * s ** 0.5)
        palm = path_poly([Q(-128, -58), Q(-126, -150), Q(-96, -176), Q(-30, -178), Q(-8, -150), Q(-14, -96), Q(-60, -48)],
                         smooth=0.7)
        G.shaded(cv, palm, "#f1c3a0", "#d29277", sdx=-9 * s, sdy=4 * s, ow=5.5 * s ** 0.5)
        for (bx, by), (tx, ty) in (((-108, -160), (-120, -236)), ((-82, -168), (-84, -262)), ((-56, -170), (-50, -266)),
                                   ((-30, -164), (-16, -246))):
            f = C.limb([Q(bx, by), Q((bx + tx) / 2, (by + ty) / 2), Q(tx, ty)], [27 * s, 25 * s, 22 * s])
            G.shaded(cv, f, "#f1c3a0", "#d29277", sdx=-5 * s, ow=5 * s ** 0.5)
            cv.drawLine(*Q(bx + (tx - bx) * 0.55 - 9, by + (ty - by) * 0.55), *Q(bx + (tx - bx) * 0.55 + 9,
                        by + (ty - by) * 0.55 + 2), paint(C.OUT, 0.5, stroke=2.2 * s))
        thumb = C.limb([Q(-30, -84), Q(-8, -104), Q(6, -132)], [30 * s, 26 * s, 22 * s])
        G.shaded(cv, thumb, "#f1c3a0", "#d29277", sdx=-5 * s, ow=5 * s ** 0.5)
    if lit == 0 and phase == 0:
        dark_overlay(cv, 0.15)
    cv.restore()
    if phase == 1:
        comic(cv, "ЩЁЛК!", 820, 620, t, cap(53) + 0.05, size=96, c=WHITE, dur=0.6)
        hud_card(cv, 90, 230, 900, 260, c="#c8d6ff", title_s="ЧУВСТВИТЕЛЬНОСТЬ")
        k = 1 - ease_out(lin(t, cap(53) + 0.08, cap(53) + 0.45))
        text(cv, "ОТКРЫТЫЙ", 130, 324, "osw", 36, "#ffd0d8", 1, "l", shadow=0)
        bar(cv, 360, 311, 420, 20, k, RED)
        text(cv, "×" + counter_str(sens_value(k)), 950, 324, "osw", 36, WHITE, 1, "r", shadow=0)
        text(cv, "ЗАКРЫТЫЙ", 130, 419, "osw", 36, "#c8ffe0", 1, "l", shadow=0)
        bar(cv, 360, 406, 420, 20, 1.0, GREEN)
        text(cv, "×1 000 000", 950, 419, "osw", 36, WHITE, 1, "r", shadow=0)
    if phase == 2:
        ka = ease_out(lin(t, w("НОЧНУЮ"), w("НОЧНУЮ") + 0.2))
        bw = chip(cv, "НОЧНАЯ НАСТРОЙКА", 500, 420, c=GREEN, size=44, a=ka, scale=pop(t, w("НОЧНУЮ"))) or 0
        if ka > 0:
            G.check(cv, 500 + bw / 2 + 50, 420, 1.2 * pop(t, w("НОЧНУЮ") + 0.08), GREEN, ka)
        rings(cv, 540 - 37 * 2.7, 1500 - 122 * 2.7, t, cap(54) + 0.1, c=CYAN, max_r=700, n=2)
    tips_badge(cv, t, 3, "ЗАКРОЙ ОДИН ГЛАЗ", GOLD, cap(51) if phase == 0 else -10)


# ============================================================================ таймлайн
# (start, функция, тип перехода на входе)
SHOTS = [
    (0.0, lambda cv, t, lt: s_room(cv, t, lt), "none"),
    (cap(2), s_adapt, "flash"),
    (cap(4), s_reveal, "impact"),
    (cap(6), s_face, "flash"),
    (cap(8), s_hunt, "whip"),
    (cap(10), s_eyes, "flash"),
    (cap(12), s_you, "white"),
    (cap(14), s_pupil, "dissolve"),
    (cap(18), s_x16, "flash"),
    (cap(20), s_retina, "flash"),
    (cap(22), s_rods, "zoomfade"),
    (cap(25), s_photon, "flash"),
    (cap(28), s_bleach, "white"),
    (cap(31), s_regen, "dissolve"),
    (cap(34), s_sens, "flash"),
    (cap(37), s_phone, "whip"),
    (cap(39), s_howto, "white"),
    (cap(41), s_tip1, "whip"),
    (cap(42), s_tip1b, "flash"),
    (cap(46), s_tip2, "whip"),
    (cap(47), s_tip2b, "dissolve"),
    (cap(50), s_tip2c, "flash"),
    (cap(51), lambda cv, t, lt: s_tip3(cv, t, lt, 0), "whip"),
    (cap(53), lambda cv, t, lt: s_tip3(cv, t, lt, 1), "flash"),
    (cap(54), lambda cv, t, lt: s_tip3(cv, t, lt, 2), "flash"),
    (cap(56), lambda cv, t, lt: s_room(cv, t, lt, end_mode=True), "whip"),
]

# доп. события: вспышки без склейки (белые, длинные) внутри планов
EXTRA_WHITE = [w("ВСПЫШКА") + 0.05]
INVERT = [cap(4), w("ВСПЫШКА") + 0.15]


def shot_at(t):
    idx = 0
    for i, (st, _, _) in enumerate(SHOTS):
        if t >= st:
            idx = i
    return idx


def overlays(cv, t):
    """Тайтл хука, водяной знак, шов петли (кольцо)."""
    hook = t < cap(4) or t >= w("КОГДА") - 0.25
    if hook:
        if t < cap(4):
            a = 1.0 - lin(t, cap(4) - 0.08, cap(4))
            k = 1.0
        else:
            k = ease_out(lin(t, w("КОГДА") - 0.25, w("КОГДА") + 0.0))
            a = 1.0
        text(cv, "НОЧНОЕ ЗРЕНИЕ", 540, 170, "osw", 128, WHITE, a * k, "c", tracking=3, ca=4, glow_c="#9fd3ff",
             glow_r=14, grad=("#ffffff", "#b9d4ec"), scale=1.15 - 0.15 * k, blur=(1 - k) * 8)
        w_ = G.text_w("УЖЕ В ТВОИХ ГЛАЗАХ", "osw", 44, 2) + 50
        r = skia.RRect.MakeRectXY(skia.Rect(540 - w_ / 2, 258, 540 + w_ / 2, 322), 12, 12)
        cv.drawRRect(r, paint("#070a14", 0.6 * a * k))
        cv.drawRRect(r, paint("#dfe8f5", 0.9 * a * k, stroke=2.4))
        text(cv, "УЖЕ В ТВОИХ ГЛАЗАХ", 540, 290, "osw", 44, "#eef4ff", a * k, "c", tracking=2, shadow=0)
    # шов петли: кольцо у выключателя
    age = t - LOOP_EV if t >= LOOP_EV - 0.001 else t + (T_END - LOOP_EV)
    if 0 <= age < 0.5:
        ring(cv, 880, 760, age, 0.0, dur=0.5, max_r=760, c=WHITE, width=5)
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
    sc = 1.0
    if total > 980:
        sc = 980 / total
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
# События для audio.py: (время, звук, громкость[, параметр]).
# Звуки: click, pop, shimmer(частота), hit(сила), ding, boom, riser(длина), whoosh, tick.
# Склейки, белые вспышки и шов петли audio.py озвучивает сам по SHOTS / EXTRA_WHITE / LOOP_EV.
SFX = [
    (cap(1) - 0.16, "click", 0.9),
    (cap(1) - 0.16, "pop", 0.5),
    (w("СЛЕПОЙ"), "pop", 0.35),
    (w("СЛЕПОЙ") + 0.12, "pop", 0.35),
    (cap(6) + 0.08, "pop", 0.5),
    (w("ВСПЫШКА") - 0.25, "ding", 0.6),
    (cap(53) + 0.05, "click", 0.9),
]
for _t, _f in ((w("НОЧНОЕ"), 1760), (w("АЛУКАРДА"), 2093), (w("ГЛАЗА", 2), 1568), (w("ШЕСТНАДЦАТЬ"), 1760),
               (w("СЕТЧАТКА"), 1318), (w("ПАЛОЧЕК"), 1760), (w("ФОТОН") - 0.05, 2349), (w("ТРИДЦАТЬ"), 1568),
               (w("МИЛЛИОН"), 1760), (w("НОЧНОЕ", 2), 1760), (cap(50) + 0.45, 2093), (cap(54) + 0.1, 1568)):
    SFX += [(_t, "shimmer", 1.0, _f), (_t, "hit", 0.25, 0.5)]
# интервалы, когда крутятся счётчики (тиканье)
TICKS = [(cap(2) + 0.05, cap(2) + 0.85), (w("ДВУХ"), w("МИЛЛИМЕТРОВ") + 0.2), (w("СТО"), w("ПАЛОЧЕК") + 0.1),
         (cap(31) + 0.1, w("ТРИДЦАТЬ") + 0.1), (w("СТАНОВИТСЯ") - 0.1, w("МИЛЛИОН") + 0.15)]
