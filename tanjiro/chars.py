"""Персонажи: «ты» (обычный парень) и Алукард (Hellsing). Векторная тун-графика.

Начало координат персонажа — основание шеи (x, y); масштаб s.
"""
from __future__ import annotations

import math

import skia

from gfx import (paint, path_poly, ellipse_path, shaded, glow, col, radial, linear, clamp, lin, ease_out, mix)

OUT = "#0c0812"   # цвет контура


def P(x, y, s, pts):
    return [(x + px * s, y + py * s) for px, py in pts]


def limb(pts, widths, smooth=0.8):
    """Капсула вдоль ломаной pts с ширинами widths -> замкнутый путь."""
    L, R = [], []
    n = len(pts)
    for i in range(n):
        if i == 0:
            dx, dy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
        elif i == n - 1:
            dx, dy = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        w = widths[i] / 2
        L.append((pts[i][0] + nx * w, pts[i][1] + ny * w))
        R.append((pts[i][0] - nx * w, pts[i][1] - ny * w))
    return path_poly(L + R[::-1], smooth=smooth)


def hand(cv, x, y, s, ang=0.0, skin="#f2c4a0", shade="#d4967a", glove=False, seal=False, fist=True, alpha=1.0,
         ow=5):
    base, sh = (("#f4f0e8", "#c9c2b8") if glove else (skin, shade))
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    pts = [(-26, -18), (-4, -30), (22, -26), (34, -8), (32, 16), (16, 30), (-12, 30), (-30, 14)] if fist else \
        [(-24, -10), (-20, -62), (-8, -70), (0, -40), (6, -74), (18, -70), (20, -38), (30, -60), (40, -54), (34, 0),
         (44, -22), (52, -16), (36, 26), (10, 34), (-18, 28)]
    p = path_poly([(px * s, py * s) for px, py in pts], smooth=0.7)
    shaded(cv, p, base, sh, sdx=-7 * s, sdy=-4 * s, ow=ow * s ** 0.5, alpha=alpha)
    if fist:
        for i in range(3):
            cv.drawLine((-14 + i * 14) * s, -20 * s, (-12 + i * 14) * s, -6 * s, paint(OUT, 0.7 * alpha, stroke=2.4 * s))
    if seal:
        cv.drawCircle(4 * s, 2 * s, 14 * s, paint("#c4121e", alpha, stroke=2.6 * s))
        star = [(4 * s + 12 * s * math.cos(-1.5708 + k * 2.513), 2 * s + 12 * s * math.sin(-1.5708 + k * 2.513)) for k in range(5)]
        cv.drawPath(path_poly(star), paint("#c4121e", alpha, stroke=1.8 * s))
    cv.restore()


# ============================================================================ «ТЫ»
GUY = dict(skin="#f1c3a0", skin_sh="#d29277", hair="#3b2419", hair_sh="#24150f", hair_hi="#6b4430",
           hood="#2c3b5e", hood_sh="#1a2440", pants="#1b2030", pants_sh="#10131d", shoe="#e9ecf2", iris="#5b3b28")


def guy_head(cv, x, y, s, t=0.0, look=(0, 0), blink=True, mouth="flat", eye_glow=0.0, glow_c="#5EC8FF",
             cover_eye=False, eyes_closed=(False, False), rim="#9fd3ff", rim_a=0.6, sweat=False, wide=0.0, sleepy=0.0):
    g = GUY
    # шея
    neck = path_poly(P(x, y, s, [(-30, -60), (30, -60), (34, 12), (-34, 12)]), smooth=0.2)
    shaded(cv, neck, g["skin"], g["skin_sh"], sdx=0, sdy=-22 * s, ow=5 * s ** 0.5)
    # задние волосы
    back = path_poly(P(x, y, s, [(-96, -110), (-104, -200), (-60, -262), (0, -280), (60, -262), (104, -200), (96, -110),
                                 (70, -95), (-70, -95)]), smooth=0.8)
    shaded(cv, back, g["hair_sh"], None, ow=6 * s ** 0.5)
    # уши
    for sx in (-1, 1):
        ear = ellipse_path(x + sx * 84 * s, y - 118 * s, 15 * s, 24 * s)
        shaded(cv, ear, g["skin"], g["skin_sh"], sdx=sx * 5 * s, ow=5 * s ** 0.5)
    # лицо
    face = path_poly(P(x, y, s, [(0, -236), (70, -214), (84, -150), (80, -100), (58, -58), (24, -34), (0, -30),
                                 (-24, -34), (-58, -58), (-80, -100), (-84, -150), (-70, -214)]), smooth=0.9)
    shaded(cv, face, g["skin"], g["skin_sh"], sdx=-16 * s, sdy=-4 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s,
           rim_a=rim_a)
    # румянец
    for sx in (-1, 1):
        cv.drawOval(skia.Rect.MakeXYWH(x + sx * 52 * s - 16 * s, y - 92 * s, 32 * s, 12 * s), paint("#ff8a7a", 0.25, blur=5 * s))
    # глаза
    bl = 1.0
    if blink:
        ph = (t * 0.31) % 1.0
        if ph < 0.035:
            bl = 0.08
    for i, sx in enumerate((-1, 1)):
        ex, ey = x + sx * 37 * s, y - 122 * s
        closed = eyes_closed[i] or bl < 0.2
        if cover_eye and sx == -1:
            continue
        if closed:
            cv.drawPath(path_poly([(ex - 22 * s, ey), (ex, ey + 8 * s), (ex + 22 * s, ey)], close=False, smooth=1),
                        paint(OUT, 1, stroke=5 * s ** 0.8))
            continue
        hh = (1 + wide * 0.25)
        white = ellipse_path(ex, ey + 2 * s, 23 * s, 17 * s * hh)
        cv.drawPath(white, paint("#fbf7f2"))
        cv.save()
        cv.clipPath(white, doAntiAlias=True)
        ix, iy = ex + look[0] * 6 * s, ey + 3 * s + look[1] * 4 * s
        cv.drawOval(skia.Rect.MakeXYWH(ix - 13 * s, iy - 17 * s * hh, 26 * s, 34 * s * hh),
                    paint(shader=linear(0, iy - 17 * s, 0, iy + 17 * s, [col("#1c120c"), col(g["iris"]), col("#a87a52")])))
        cv.drawOval(skia.Rect.MakeXYWH(ix - 6 * s, iy - 8 * s, 12 * s, 16 * s), paint("#090507"))
        cv.drawCircle(ix + 5 * s, iy - 8 * s, 5 * s, paint("#ffffff"))
        cv.drawCircle(ix - 5 * s, iy + 7 * s, 2.5 * s, paint("#ffffff", 0.8))
        if eye_glow > 0:
            cv.drawOval(skia.Rect.MakeXYWH(ix - 13 * s, iy - 17 * s, 26 * s, 34 * s), paint(glow_c, eye_glow * 0.7, blend="screen"))
        if sleepy > 0:   # тяжёлые веки
            cv.drawRect(skia.Rect(ex - 30 * s, ey - 24 * s, ex + 30 * s, ey - 24 * s + 30 * s * sleepy), paint(g["skin_sh"]))
            cv.drawLine(ex - 30 * s, ey - 24 * s + 30 * s * sleepy, ex + 30 * s, ey - 24 * s + 30 * s * sleepy,
                        paint(OUT, 1, stroke=5 * s ** 0.8))
        cv.restore()
        # верхнее веко
        cv.drawPath(path_poly([(ex - 26 * s, ey - 2 * s), (ex - 8 * s, ey - 16 * s * hh), (ex + 14 * s, ey - 15 * s * hh),
                               (ex + 27 * s, ey - 4 * s)], close=False, smooth=1), paint(OUT, 1, stroke=7 * s ** 0.8))
        cv.drawLine(ex - 20 * s, ey + 18 * s * hh, ex + 18 * s, ey + 18 * s * hh, paint(OUT, 0.5, stroke=2.2 * s))
        if eye_glow > 0:
            glow(cv, ix, iy, 60 * s, glow_c, 0.55 * eye_glow)
    # брови
    for sx in (-1, 1):
        cv.drawPath(path_poly([(x + sx * 18 * s, y - 158 * s - wide * 8 * s), (x + sx * 40 * s, y - 166 * s - wide * 10 * s),
                               (x + sx * 60 * s, y - 158 * s - wide * 6 * s)], close=False, smooth=1),
                    paint(g["hair_sh"], 1, stroke=8 * s ** 0.8))
    # нос и рот
    cv.drawLine(x + 2 * s, y - 100 * s, x - 4 * s, y - 84 * s, paint(g["skin_sh"], 1, stroke=4 * s ** 0.8))
    if mouth == "flat":
        cv.drawLine(x - 16 * s, y - 58 * s, x + 14 * s, y - 60 * s, paint(OUT, 0.9, stroke=4.5 * s ** 0.8))
    elif mouth == "open":
        m = ellipse_path(x, y - 58 * s, 14 * s, 12 * s)
        cv.drawPath(m, paint("#5a1a22"))
        cv.drawPath(m, paint(OUT, 1, stroke=4 * s ** 0.8))
    elif mouth == "smile":
        cv.drawPath(path_poly([(x - 20 * s, y - 64 * s), (x, y - 52 * s), (x + 20 * s, y - 64 * s)], close=False, smooth=1),
                    paint(OUT, 1, stroke=4.5 * s ** 0.8))
    # чёлка и шипы
    front = path_poly(P(x, y, s, [(-94, -96), (-112, -150), (-150, -172), (-104, -196), (-138, -248), (-74, -246),
                                  (-86, -306), (-22, -272), (2, -330), (32, -276), (90, -306), (78, -250), (140, -252),
                                  (104, -198), (146, -170), (100, -150), (94, -100), (76, -150), (66, -122), (46, -168),
                                  (20, -126), (-2, -170), (-28, -122), (-48, -168), (-66, -124), (-78, -152)]), smooth=0.35)
    shaded(cv, front, g["hair"], g["hair_sh"], sdx=-18 * s, sdy=10 * s, ow=6.5 * s ** 0.5, rim=rim, rdx=-7 * s,
           rim_a=rim_a)
    # блик на волосах
    cv.drawPath(path_poly(P(x, y, s, [(-50, -250), (-10, -262), (30, -252), (10, -244), (-30, -242)]), smooth=0.8),
                paint(g["hair_hi"], 0.7))
    if sweat:
        d = path_poly(P(x, y, s, [(96, -190), (104, -170), (98, -160), (90, -170)]), smooth=1)
        cv.drawPath(d, paint("#bfe6ff", 0.9))


def guy_body(cv, x, y, s, t=0.0, pose="idle", rim="#9fd3ff", rim_a=0.55, prop_fn=None):
    g = GUY
    br = math.sin(t * 2.2) * 2.5 * s
    # ноги
    for sx in (-1, 1):
        leg = path_poly(P(x, y, s, [(sx * 10, 500), (sx * 150, 500), (sx * 138, 1000), (sx * 40, 1000)]), smooth=0.15)
        shaded(cv, leg, g["pants"], g["pants_sh"], sdx=sx * 14 * s, ow=6 * s ** 0.5, rim=rim, rdx=-5 * s, rim_a=rim_a * 0.6)
        shoe = path_poly(P(x, y, s, [(sx * 28, 990), (sx * 150, 990), (sx * 165, 1045), (sx * 20, 1045)]), smooth=0.5)
        shaded(cv, shoe, g["shoe"], "#aab2c4", sdy=-8 * s, ow=6 * s ** 0.5)
    # капюшон за шеей
    hood = path_poly(P(x, y + br, s, [(-110, 20), (-70, -40), (0, -50), (70, -40), (110, 20), (0, 40)]), smooth=0.8)
    shaded(cv, hood, g["hood_sh"], None, ow=6 * s ** 0.5)
    torso = path_poly(P(x, y + br, s, [(-50, -6), (50, -6), (150, 30), (178, 110), (170, 540), (-170, 540), (-178, 110),
                                       (-150, 30)]), smooth=0.5)
    shaded(cv, torso, g["hood"], g["hood_sh"], sdx=-30 * s, sdy=0, ow=6.5 * s ** 0.5, rim=rim, rdx=-7 * s, rim_a=rim_a)
    # молния, карман, шнурки
    cv.drawLine(x, y + 40 * s + br, x, y + 540 * s, paint("#121a30", 1, stroke=4 * s))
    pocket = path_poly(P(x, y + br, s, [(-110, 360), (110, 360), (130, 470), (-130, 470)]), smooth=0.3)
    cv.drawPath(pocket, paint("#121a30", 0.9, stroke=4 * s))
    for sx in (-1, 1):
        cv.drawLine(x + sx * 22 * s, y + 20 * s + br, x + sx * 28 * s, y + 150 * s + br, paint("#d9dfe8", 1, stroke=5 * s))
        cv.drawCircle(x + sx * 28 * s, y + 156 * s + br, 7 * s, paint("#d9dfe8"))
    # руки
    arms = {
        "idle": ([(-160, 70), (-190, 290), (-176, 470)], [(160, 70), (190, 290), (176, 470)]),
        "switch": ([(-160, 70), (-190, 290), (-176, 470)], [(160, 70), (290, 200), (330, 40)]),
        "phone": ([(-160, 70), (-180, 280), (-40, 250)], [(160, 70), (180, 280), (40, 250)]),
        "torch": ([(-160, 70), (-190, 290), (-176, 470)], [(160, 70), (230, 260), (110, 300)]),
        "cover": ([(-160, 70), (-190, 290), (-176, 470)], [(160, 70), (230, 230), (60, 40)]),
        "flex": ([(-160, 70), (-300, 60), (-260, -110)], [(160, 70), (300, 60), (260, -110)]),
        "catch": ([(-160, 70), (-190, 290), (-176, 470)], [(160, 70), (300, 20), (360, -150)]),
        "punch": ([(-160, 70), (-200, 230), (-60, 200)], [(160, 70), (340, 80), (520, 60)]),
        "guard": ([(-160, 70), (-230, 200), (-110, 40)], [(160, 70), (230, 200), (110, 40)]),
        "shoot": ([(-160, 70), (-120, -60), (-40, -200)], [(160, 70), (120, -60), (40, -200)]),
    }[pose]
    hands = []
    for arm in arms:
        pts = P(x, y + br, s, arm)
        sleeve = limb(pts, [92 * s, 82 * s, 70 * s])
        shaded(cv, sleeve, g["hood"], g["hood_sh"], sdx=-16 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
        hands.append(pts[-1])
    if prop_fn:
        prop_fn(cv, hands)
    for (hx, hy), arm in zip(hands, arms):
        ang = math.atan2(arm[2][1] - arm[1][1], arm[2][0] - arm[1][0]) - 1.5708
        hand(cv, hx, hy + 14 * s * math.cos(ang), s * 1.15, ang=ang, skin=g["skin"], shade=g["skin_sh"],
             fist=pose not in ("switch", "catch"))


def guy(cv, x, y, s, t=0.0, pose="idle", **kw):
    head_kw = {k: v for k, v in kw.items() if k in ("look", "blink", "mouth", "eye_glow", "glow_c", "cover_eye",
                                                     "eyes_closed", "rim", "rim_a", "sweat", "wide", "sleepy")}
    guy_body(cv, x, y, s, t, pose, rim=kw.get("rim", "#9fd3ff"), rim_a=kw.get("rim_a", 0.55), prop_fn=kw.get("prop_fn"))
    guy_head(cv, x, y + math.sin(t * 2.2) * 2.5 * s, s, t, **head_kw)


def guy_back(cv, x, y, s, t=0.0, rim="#9fd3ff", rim_a=0.6, look_x=0.0):
    g = GUY
    for sx in (-1, 1):
        leg = path_poly(P(x, y, s, [(sx * 10, 500), (sx * 150, 500), (sx * 138, 1000), (sx * 40, 1000)]), smooth=0.15)
        shaded(cv, leg, g["pants"], g["pants_sh"], sdx=sx * 14 * s, ow=6 * s ** 0.5, rim=rim, rim_a=rim_a * 0.5)
    torso = path_poly(P(x, y, s, [(-50, -6), (50, -6), (150, 30), (178, 110), (170, 540), (-170, 540), (-178, 110),
                                  (-150, 30)]), smooth=0.5)
    shaded(cv, torso, g["hood"], g["hood_sh"], sdx=24 * s, ow=6.5 * s ** 0.5, rim=rim, rdx=6 * s, rim_a=rim_a)
    for sx in (-1, 1):
        arm = limb(P(x, y, s, [(sx * 160, 70), (sx * 190, 290), (sx * 176, 470)]), [92 * s, 82 * s, 70 * s])
        shaded(cv, arm, g["hood"], g["hood_sh"], sdx=sx * 14 * s, ow=6 * s ** 0.5, rim=rim, rim_a=rim_a)
    hood = path_poly(P(x, y, s, [(-120, 30), (-80, -40), (0, -60), (80, -40), (120, 30), (60, 120), (0, 160), (-60, 120)]),
                     smooth=0.8)
    shaded(cv, hood, g["hood"], g["hood_sh"], sdy=-20 * s, ow=6 * s ** 0.5)
    hx = x + look_x * 18 * s
    for sx in (-1, 1):
        ear = ellipse_path(hx + sx * 84 * s, y - 118 * s, 15 * s, 24 * s)
        shaded(cv, ear, g["skin"], g["skin_sh"], ow=5 * s ** 0.5)
    back = path_poly(P(hx, y, s, [(-92, -70), (-112, -150), (-150, -176), (-106, -200), (-140, -250), (-74, -248),
                                  (-86, -306), (-22, -274), (2, -330), (32, -278), (90, -306), (78, -252), (140, -254),
                                  (104, -200), (146, -174), (102, -150), (92, -70), (40, -40), (-40, -40)]), smooth=0.35)
    shaded(cv, back, g["hair"], g["hair_sh"], sdx=18 * s, sdy=12 * s, ow=6.5 * s ** 0.5, rim=rim, rdx=7 * s, rim_a=rim_a)


# ============================================================================ АЛУКАРД
AL = dict(skin="#f2e5dc", skin_sh="#c6aea4", coat="#b0111c", coat_sh="#650812", coat_hi="#e0303a",
          hat="#a80f1a", hat_sh="#5c0710", band="#2a0508", hair="#0e0c14", hair_sh="#05040a", suit="#14101a",
          suit_sh="#08060c", glass="#ff9a2a", eye="#ff2a2a")


def alucard_head(cv, x, y, s, t=0.0, eye_glow=1.0, grin=1.0, glasses=True, hat=True, rim="#ff6060", rim_a=0.6,
                 glint=0.0, laugh=0.0):
    a = AL
    neck = path_poly(P(x, y, s, [(-26, -60), (26, -60), (30, 14), (-30, 14)]), smooth=0.2)
    shaded(cv, neck, a["skin"], a["skin_sh"], sdy=-26 * s, ow=5 * s ** 0.5)
    # длинные волосы сзади
    back = path_poly(P(x, y, s, [(-88, -200), (-112, -110), (-124, -10), (-150, 120), (-108, 80), (-96, 150), (-60, 40),
                                 (60, 40), (96, 150), (108, 80), (150, 120), (124, -10), (112, -110), (88, -200),
                                 (0, -250)]), smooth=0.45)
    shaded(cv, back, a["hair"], None, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a * 0.6)
    face = path_poly(P(x, y, s, [(0, -238), (66, -214), (76, -150), (70, -96), (44, -50), (14, -26), (0, -22),
                                 (-14, -26), (-44, -50), (-70, -96), (-76, -150), (-66, -214)]), smooth=0.85)
    shaded(cv, face, a["skin"], a["skin_sh"], sdx=-18 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # тень от шляпы на лице
    if hat:
        cv.save()
        cv.clipPath(face, doAntiAlias=True)
        cv.drawRect(skia.Rect(x - 100 * s, y - 260 * s, x + 100 * s, y - 150 * s), paint("#3a1820", 0.55, blur=6 * s))
        cv.restore()
    # глаза (красные, светятся)
    for sx in (-1, 1):
        ex, ey = x + sx * 34 * s, y - 128 * s
        eye = path_poly([(ex - sx * 24 * s, ey + 3 * s), (ex - sx * 4 * s, ey - 10 * s), (ex + sx * 22 * s, ey - 12 * s),
                         (ex + sx * 12 * s, ey + 6 * s)], smooth=0.8)
        cv.drawPath(eye, paint("#2a0306"))
        cv.drawPath(eye, paint(a["eye"], 0.55 + 0.45 * eye_glow))
        cv.drawCircle(ex + sx * 2 * s, ey - 2 * s, 6 * s, paint("#fff2e6", 0.6 + 0.4 * eye_glow))
        cv.drawCircle(ex + sx * 2 * s, ey - 2 * s, 2.5 * s, paint("#300004"))
        if eye_glow > 0:
            glow(cv, ex, ey, 80 * s * (0.7 + 0.5 * eye_glow), a["eye"], 0.8 * eye_glow)
        cv.drawPath(path_poly([(ex - sx * 28 * s, ey - 4 * s), (ex - sx * 2 * s, ey - 15 * s), (ex + sx * 28 * s, ey - 18 * s)],
                              close=False, smooth=1), paint(OUT, 1, stroke=5 * s ** 0.8))
    # нос
    cv.drawPath(path_poly([(x + 4 * s, y - 112 * s), (x - 2 * s, y - 84 * s), (x + 8 * s, y - 80 * s)], close=False,
                          smooth=0.6), paint(a["skin_sh"], 1, stroke=4 * s ** 0.8))
    # ухмылка с клыками
    if grin > 0:
        op = 10 + 16 * laugh
        mouth = path_poly(P(x, y, s, [(-58, -78), (-30, -66), (0, -63), (30, -66), (58, -78), (40, -64 + op * 0.8),
                                      (0, -56 + op), (-40, -64 + op * 0.8)]), smooth=0.7)
        cv.drawPath(mouth, paint("#3a060c"))
        cv.save()
        cv.clipPath(mouth, doAntiAlias=True)
        cv.drawPath(path_poly(P(x, y, s, [(-60, -80), (0, -66), (60, -80), (40, -60), (0, -55), (-40, -60)]), smooth=0.6),
                    paint("#fbf6ee"))
        for sx in (-1, 1):
            fang = path_poly(P(x, y, s, [(sx * 18, -64), (sx * 30, -66), (sx * 25, -44)]))
            cv.drawPath(fang, paint("#ffffff"))
        for k in range(-5, 6):
            yy = -66 - abs(k) * 1.4
            cv.drawLine(x + k * 9 * s, y + (yy - 6) * s, x + k * 9 * s, y + (yy + 6) * s, paint("#bfb3a8", 0.9, stroke=1.6 * s))
        cv.restore()
        cv.drawPath(mouth, paint(OUT, 1, stroke=4 * s ** 0.8))
    # чёлка — острые пряди
    bangs = path_poly(P(x, y, s, [(-84, -180), (-98, -110), (-70, -160), (-62, -96), (-40, -170), (-26, -112), (-10, -176),
                                  (8, -118), (22, -178), (44, -108), (52, -170), (72, -100), (76, -164), (98, -112),
                                  (86, -190), (40, -238), (-40, -238)]), smooth=0.3)
    shaded(cv, bangs, a["hair"], a["hair_sh"], sdx=10 * s, sdy=10 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # очки
    if glasses:
        for sx in (-1, 1):
            gx, gy = x + sx * 36 * s, y - 128 * s
            lens = ellipse_path(gx, gy, 30 * s, 28 * s)
            cv.drawPath(lens, paint(shader=linear(gx - 20 * s, gy - 30 * s, gx + 20 * s, gy + 30 * s,
                                                  [col("#ffc36a", 0.55), col(a["glass"], 0.42), col("#c25a10", 0.5)])))
            cv.save()
            cv.clipPath(lens, doAntiAlias=True)
            ox = (glint * 2 - 1) * 60 * s
            cv.drawLine(gx - 40 * s + ox, gy + 40 * s, gx + 10 * s + ox, gy - 40 * s, paint("#ffffff", 0.75, stroke=9 * s))
            cv.drawLine(gx - 20 * s + ox, gy + 40 * s, gx + 22 * s + ox, gy - 30 * s, paint("#ffffff", 0.4, stroke=4 * s))
            cv.restore()
            cv.drawPath(lens, paint("#2b1a10", 1, stroke=4.5 * s ** 0.8))
            if eye_glow > 0:
                glow(cv, gx, gy, 46 * s, a["eye"], 0.5 * eye_glow)
        cv.drawLine(x - 7 * s, y - 132 * s, x + 7 * s, y - 132 * s, paint("#2b1a10", 1, stroke=4 * s))
    # шляпа
    if hat:
        crown = path_poly(P(x, y, s, [(-92, -226), (-84, -330), (-30, -350), (0, -336), (30, -350), (84, -330),
                                      (92, -226)]), smooth=0.5)
        shaded(cv, crown, a["hat"], a["hat_sh"], sdx=-22 * s, ow=6.5 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
        band = path_poly(P(x, y, s, [(-92, -262), (92, -262), (93, -228), (-93, -228)]), smooth=0.2)
        cv.drawPath(band, paint(a["band"]))
        brim = path_poly(P(x, y, s, [(-232, -222), (-150, -252), (0, -262), (150, -252), (232, -222), (150, -200),
                                     (0, -192), (-150, -200)]), smooth=0.9)
        shaded(cv, brim, a["hat"], a["hat_sh"], sdy=-10 * s, ow=6.5 * s ** 0.5, rim=rim, rdy=-5 * s, rim_a=rim_a)


def alucard_body(cv, x, y, s, t=0.0, rim="#ff6060", rim_a=0.55, flare=0.0, arms="down"):
    a = AL
    sw = math.sin(t * 1.6) * 10 * s * (1 + flare)
    # полы плаща (сзади)
    tails = path_poly(P(x, y, s, [(-170, 120), (-260 - flare * 60, 1050), (-150, 1010 + sw / s), (-40, 1060),
                                  (40, 1060), (150, 1010 - sw / s), (260 + flare * 60, 1050), (170, 120)]), smooth=0.35)
    shaded(cv, tails, a["coat_sh"], "#3c050b", sdx=0, sdy=-40 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a * 0.6)
    # ноги и сапоги
    for sx in (-1, 1):
        leg = path_poly(P(x, y, s, [(sx * 8, 560), (sx * 98, 560), (sx * 92, 1010), (sx * 30, 1010)]), smooth=0.15)
        shaded(cv, leg, a["suit"], a["suit_sh"], sdx=sx * 10 * s, ow=6 * s ** 0.5)
        boot = path_poly(P(x, y, s, [(sx * 22, 990), (sx * 102, 990), (sx * 118, 1052), (sx * 14, 1052)]), smooth=0.4)
        shaded(cv, boot, "#16121a", "#08060a", sdy=-6 * s, ow=6 * s ** 0.5, rim=rim, rim_a=0.4)
    # костюм в вырезе
    suit = path_poly(P(x, y, s, [(-70, 0), (70, 0), (96, 600), (-96, 600)]), smooth=0.2)
    shaded(cv, suit, a["suit"], a["suit_sh"], ow=5 * s ** 0.5)
    # плащ (перёд)
    for sx in (-1, 1):
        side = path_poly(P(x, y, s, [(sx * 48, -8), (sx * 160, 30), (sx * 196, 200), (sx * (220 + flare * 40), 1000),
                                     (sx * 70, 1030 + sw / s * sx), (sx * 86, 520), (sx * 58, 120)]), smooth=0.25)
        shaded(cv, side, a["coat"], a["coat_sh"], sdx=sx * 26 * s, ow=6.5 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
        # пуговицы
        for k in range(3):
            cv.drawCircle(x + sx * 72 * s, y + (330 + k * 90) * s, 8 * s, paint("#1a0a0c"))
    # пелерина
    cape = path_poly(P(x, y, s, [(-56, -14), (-200, 40), (-262 - flare * 40, 300), (-180, 262), (-120, 318), (-70, 250),
                                 (0, 240), (70, 250), (120, 318), (180, 262), (262 + flare * 40, 300), (200, 40),
                                 (56, -14)]), smooth=0.35)
    shaded(cv, cape, a["coat"], a["coat_sh"], sdy=-30 * s, ow=6.5 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # воротник
    for sx in (-1, 1):
        coll = path_poly(P(x, y, s, [(sx * 40, -70), (sx * 110, -40), (sx * 96, 40), (sx * 44, 10)]), smooth=0.3)
        shaded(cv, coll, a["coat_hi"], a["coat"], sdx=sx * 10 * s, ow=6 * s ** 0.5)
    # шейный платок
    crav = path_poly(P(x, y, s, [(-36, -6), (36, -6), (46, 40), (24, 120), (0, 96), (-24, 120), (-46, 40)]), smooth=0.6)
    shaded(cv, crav, "#f6f1e8", "#c8bfb2", sdx=-8 * s, sdy=-6 * s, ow=5 * s ** 0.5)
    rib = path_poly(P(x, y, s, [(-24, 14), (0, 26), (24, 14), (18, 40), (0, 32), (-18, 40)]), smooth=0.5)
    shaded(cv, rib, "#c0121e", "#700810", ow=4 * s ** 0.5)
    # руки
    if arms == "down":
        A = ([(-190, 110), (-222, 360), (-200, 580)], [(190, 110), (222, 360), (200, 580)])
    else:  # разведены
        A = ([(-205, 120), (-330, 330), (-380, 520)], [(205, 120), (330, 330), (380, 520)])
    for arm in A:
        pts = P(x, y, s, arm)
        sl = limb(pts, [74 * s, 64 * s, 58 * s])
        shaded(cv, sl, a["coat"], a["coat_sh"], sdx=-18 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
        cuff = limb([pts[2], (pts[2][0] + (pts[2][0] - pts[1][0]) * 0.05, pts[2][1] + 12 * s)], [66 * s, 66 * s])
        shaded(cv, cuff, a["coat_sh"], None, ow=5 * s ** 0.5)
        ang = math.atan2(arm[2][1] - arm[1][1], arm[2][0] - arm[1][0]) - 1.5708
        hand(cv, pts[2][0], pts[2][1] + 30 * s, s * 1.2, ang=ang, glove=True, seal=True, fist=False)


def alucard(cv, x, y, s, t=0.0, eye_glow=1.0, grin=1.0, flare=0.0, rim="#ff6060", rim_a=0.55, glint=0.0,
            arms="down", laugh=0.0):
    alucard_body(cv, x, y, s, t, rim=rim, rim_a=rim_a, flare=flare, arms=arms)
    alucard_head(cv, x, y, s, t, eye_glow=eye_glow, grin=grin, rim=rim, rim_a=rim_a, glint=glint, laugh=laugh)


# ============================================================================ реквизит
def phone(cv, x, y, s, on=0.0):
    r = skia.RRect.MakeRectXY(skia.Rect(x - 46 * s, y - 86 * s, x + 46 * s, y + 86 * s), 14 * s, 14 * s)
    cv.drawRRect(r, paint("#141824"))
    cv.drawRRect(r, paint(OUT, 1, stroke=5 * s))
    scr = skia.RRect.MakeRectXY(skia.Rect(x - 38 * s, y - 76 * s, x + 38 * s, y + 76 * s), 9 * s, 9 * s)
    cv.drawRRect(scr, paint(mix("#0c1220", "#eaf4ff", on)))
    if on > 0:
        glow(cv, x, y, 260 * s * (0.5 + on), "#dff0ff", 0.65 * on)


def torch(cv, x, y, s, ang=-0.6, on=1.0, c="#ff2a2a"):
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    body = path_poly([(-18 * s, -10 * s), (90 * s, -14 * s), (120 * s, -26 * s), (120 * s, 26 * s), (90 * s, 14 * s),
                      (-18 * s, 10 * s)])
    shaded(cv, body, "#2a2d36", "#15171e", sdy=-6 * s, ow=5 * s ** 0.5)
    cv.drawOval(skia.Rect(112 * s, -24 * s, 128 * s, 24 * s), paint(c, on))
    cv.restore()


def light_switch(cv, x, y, s, on=True):
    r = skia.RRect.MakeRectXY(skia.Rect(x - 40 * s, y - 60 * s, x + 40 * s, y + 60 * s), 10 * s, 10 * s)
    cv.drawRRect(r, paint("#e9e4da"))
    cv.drawRRect(r, paint(OUT, 1, stroke=4 * s))
    k = skia.RRect.MakeRectXY(skia.Rect(x - 16 * s, y - 30 * s + (0 if on else 24 * s), x + 16 * s,
                                        y + 6 * s + (0 if on else 24 * s)), 5 * s, 5 * s)
    cv.drawRRect(k, paint("#cfc8bb"))
    cv.drawRRect(k, paint(OUT, 1, stroke=3 * s))


# ============================================================================ ИТАЧИ (Naruto)
IT = dict(skin="#f1d6c0", skin_sh="#c9a690", hair="#141018", hair_sh="#050307", cloak="#15121c", cloak_sh="#07060b",
          lining="#b3121c", cloud="#c8121f", band="#2a3346", plate="#c9ced8", plate_sh="#8a92a2", iris="#d10f1c")


def sharingan_eye(cv, cx, cy, r, rot=0.0, glow_k=1.0, tomoe=3):
    """радужка Шарингана: красная, чёрное кольцо, зрачок, томоэ (rot — градусы поворота)"""
    if glow_k > 0:
        glow(cv, cx, cy, r * 2.4, "#ff2a2a", 0.55 * glow_k)
    cv.drawCircle(cx, cy, r, paint(shader=radial(cx, cy - r * 0.2, r * 1.1,
                                                [col("#ff5a4a"), col(IT["iris"]), col("#6a0008")], [0, 0.6, 1])))
    cv.drawCircle(cx, cy, r, paint("#120004", 1, stroke=max(2, r * 0.08)))
    cv.drawCircle(cx, cy, r * 0.58, paint("#3a0006", 0.8, stroke=max(1.2, r * 0.035)))
    cv.drawCircle(cx, cy, r * 0.2, paint("#0a0002"))
    rr = r * 0.58
    for k in range(tomoe):
        a0 = math.radians(rot + k * 360 / tomoe)
        hx, hy = cx + math.cos(a0) * rr, cy + math.sin(a0) * rr
        outer, inner = [], []
        for i in range(13):
            q = i / 12
            ang = a0 + q * 0.9
            wd = r * 0.13 * (1 - q) ** 1.2
            outer.append((cx + math.cos(ang) * (rr + wd), cy + math.sin(ang) * (rr + wd)))
            inner.append((cx + math.cos(ang) * (rr - wd * 0.6), cy + math.sin(ang) * (rr - wd * 0.6)))
        cv.drawPath(path_poly(outer + inner[::-1], smooth=0.6), paint("#0a0002"))
        cv.drawCircle(hx, hy, r * 0.13, paint("#0a0002"))
    cv.drawCircle(cx - r * 0.3, cy - r * 0.32, r * 0.13, paint("#ffffff", 0.75))


def leaf_plate(cv, x, y, s):
    """налобная пластина с символом Листа и царапиной"""
    I = IT
    plate = skia.RRect.MakeRectXY(skia.Rect(x - 62 * s, y - 26 * s, x + 62 * s, y + 26 * s), 8 * s, 8 * s)
    cv.drawRRect(plate, paint(shader=linear(x, y - 26 * s, x, y + 26 * s, [col("#eef1f6"), col(I["plate"]), col(I["plate_sh"])])))
    cv.drawRRect(plate, paint(OUT, 1, stroke=4 * s ** 0.6))
    for dx in (-50, 50):
        cv.drawCircle(x + dx * s, y, 4 * s, paint("#6a7282"))
    # символ Листа: спираль + треугольный кончик слева снизу
    pts = []
    for i in range(40):
        th = i / 39 * 2.6 * math.pi
        r_ = (1.5 + 13.5 * i / 39) * s
        pts.append((x + 2 * s + r_ * math.cos(th + 1.2), y - 2 * s + r_ * math.sin(th + 1.2)))
    pts += [(x - 26 * s, y + 18 * s), (x + 4 * s, y + 14 * s)]
    cv.drawPath(path_poly(pts, close=False, smooth=0.2), paint("#3a4252", 1, stroke=3.2 * s ** 0.8))
    cv.drawLine(x - 52 * s, y - 2 * s, x + 54 * s, y + 4 * s, paint("#2a303c", 1, stroke=3.2 * s ** 0.8))  # царапина


def red_cloud(cv, x, y, s, rot=0.0):
    """облако Акацуки: 4–5 круглых «комков» с белой обводкой"""
    lobes = [(-58, 8, 30), (-24, -22, 38), (22, -26, 34), (56, 4, 28), (6, 14, 34), (-30, 18, 26), (34, 18, 24)]
    cv.save()
    cv.translate(x, y)
    cv.rotate(rot)
    for lx, ly, lr in lobes:
        cv.drawCircle(lx * s, ly * s, (lr + 7) * s, paint("#f4f0ea"))
    for lx, ly, lr in lobes:
        cv.drawCircle(lx * s, ly * s, lr * s, paint(IT["cloud"]))
    cv.restore()


def itachi_head(cv, x, y, s, t=0.0, eyes="sharingan", spin=0.0, eye_glow=1.0, rim="#ff6a6a", rim_a=0.5,
                closed=False, collar=True):
    I = IT
    back = path_poly(P(x, y, s, [(-92, -120), (-104, -200), (-66, -260), (0, -278), (66, -260), (104, -200), (92, -120),
                                 (80, -60), (-80, -60)]), smooth=0.8)
    shaded(cv, back, I["hair_sh"], None, ow=6 * s ** 0.5)
    neck = path_poly(P(x, y, s, [(-28, -60), (28, -60), (32, 12), (-32, 12)]), smooth=0.2)
    shaded(cv, neck, I["skin"], I["skin_sh"], sdy=-22 * s, ow=5 * s ** 0.5)
    face = path_poly(P(x, y, s, [(0, -236), (68, -214), (80, -150), (74, -98), (48, -54), (16, -32), (0, -28),
                                 (-16, -32), (-48, -54), (-74, -98), (-80, -150), (-68, -214)]), smooth=0.9)
    shaded(cv, face, I["skin"], I["skin_sh"], sdx=-16 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # глаза
    for sx in (-1, 1):
        ex, ey = x + sx * 34 * s, y - 124 * s
        if closed:
            cv.drawPath(path_poly([(ex - 22 * s, ey), (ex, ey + 6 * s), (ex + 22 * s, ey)], close=False, smooth=1),
                        paint(OUT, 1, stroke=5 * s ** 0.8))
        else:
            eye = path_poly([(ex - sx * 26 * s, ey + 2 * s), (ex - sx * 4 * s, ey - 12 * s), (ex + sx * 24 * s, ey - 8 * s),
                             (ex + sx * 10 * s, ey + 8 * s)], smooth=0.8)
            cv.drawPath(eye, paint("#f8f2ec"))
            cv.save()
            cv.clipPath(eye, doAntiAlias=True)
            if eyes == "sharingan":
                sharingan_eye(cv, ex + sx * 1 * s, ey - 1 * s, 12 * s, rot=spin * (1 if sx > 0 else -1), glow_k=0)
            else:
                cv.drawCircle(ex, ey - 1 * s, 11 * s, paint("#1c1418"))
                cv.drawCircle(ex - 3 * s, ey - 5 * s, 3 * s, paint("#ffffff", 0.8))
            cv.restore()
            if eyes == "sharingan" and eye_glow > 0:
                glow(cv, ex, ey, 60 * s * (0.7 + 0.5 * eye_glow), "#ff2a2a", 0.55 * eye_glow)
            cv.drawPath(path_poly([(ex - sx * 30 * s, ey - 2 * s), (ex - sx * 2 * s, ey - 16 * s), (ex + sx * 28 * s, ey - 12 * s)],
                                  close=False, smooth=1), paint(OUT, 1, stroke=5.5 * s ** 0.8))
        # линии под глазами (слёзные бороздки)
        cv.drawPath(path_poly([(x + sx * 24 * s, y - 110 * s), (x + sx * 30 * s, y - 94 * s), (x + sx * 34 * s, y - 78 * s)],
                              close=False, smooth=1), paint("#9a7266", 0.8, stroke=3.2 * s ** 0.8))
        # брови
        cv.drawLine(x + sx * 18 * s, y - 152 * s, x + sx * 56 * s, y - 156 * s, paint(I["hair"], 1, stroke=5 * s ** 0.8))
    cv.drawLine(x + 2 * s, y - 100 * s, x - 3 * s, y - 84 * s, paint(I["skin_sh"], 1, stroke=4 * s ** 0.8))
    cv.drawLine(x - 14 * s, y - 56 * s, x + 14 * s, y - 56 * s, paint(OUT, 0.9, stroke=4 * s ** 0.8))
    # волосы над повязкой и длинные боковые пряди
    top = path_poly(P(x, y, s, [(-88, -200), (-74, -258), (0, -282), (74, -258), (88, -200), (40, -212), (0, -216),
                                (-40, -212)]), smooth=0.5)
    shaded(cv, top, I["hair"], I["hair_sh"], sdx=8 * s, sdy=8 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    for sx in (-1, 1):
        strand = path_poly(P(x, y, s, [(sx * 58, -200), (sx * 92, -196), (sx * 96, -120), (sx * 84, -20),
                                       (sx * 70, -40), (sx * 70, -120), (sx * 56, -180)]), smooth=0.6)
        shaded(cv, strand, I["hair"], I["hair_sh"], sdx=sx * 6 * s, ow=5 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # налобная повязка с пластиной
    band = path_poly(P(x, y, s, [(-86, -212), (0, -220), (86, -212), (88, -176), (0, -184), (-88, -176)]), smooth=0.4)
    shaded(cv, band, I["band"], "#161c28", sdy=-6 * s, ow=5 * s ** 0.5)
    leaf_plate(cv, x, y - 198 * s, s)
    if collar:
        for sx in (-1, 1):
            col_ = path_poly(P(x, y, s, [(sx * 20, 30), (sx * 120, 10), (sx * 132, -80), (sx * 70, -66), (sx * 34, -20)]),
                             smooth=0.3)
            shaded(cv, col_, I["cloak"], I["cloak_sh"], sdx=sx * 10 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
            inner = path_poly(P(x, y, s, [(sx * 34, -16), (sx * 70, -60), (sx * 118, -70), (sx * 112, -40), (sx * 60, -30)]),
                              smooth=0.3)
            cv.drawPath(inner, paint(I["lining"]))
        red_cloud(cv, x + 90 * s, y - 20 * s, 0.32 * s, rot=-15)


def itachi_body(cv, x, y, s, t=0.0, hand_up=0.0, rim="#ff6a6a", rim_a=0.5):
    I = IT
    sw = math.sin(t * 1.4) * 8 * s
    for sx in (-1, 1):
        leg = path_poly(P(x, y, s, [(sx * 14, 900), (sx * 70, 900), (sx * 66, 1010), (sx * 22, 1010)]), smooth=0.2)
        shaded(cv, leg, "#1c2030", "#0c0e16", ow=5 * s ** 0.5)
        sand = path_poly(P(x, y, s, [(sx * 12, 1000), (sx * 86, 1000), (sx * 96, 1046), (sx * 6, 1046)]), smooth=0.4)
        shaded(cv, sand, "#2a2e3a", "#141620", sdy=-6 * s, ow=5 * s ** 0.5)
    cloak = path_poly(P(x, y, s, [(-60, -10), (60, -10), (170, 40), (210, 300), (236, 940), (60, 960 + sw / s), (0, 950),
                                  (-60, 960 - sw / s), (-236, 940), (-210, 300), (-170, 40)]), smooth=0.3)
    shaded(cv, cloak, I["cloak"], I["cloak_sh"], sdx=-30 * s, ow=6.5 * s ** 0.5, rim=rim, rdx=-7 * s, rim_a=rim_a)
    cv.drawLine(x, y + 80 * s, x, y + 950 * s, paint("#000000", 0.9, stroke=4 * s))
    for (cx, cy, sc, r) in ((-120, 300, 0.9, -10), (110, 520, 0.8, 12), (-80, 760, 0.85, 5), (140, 860, 0.6, -8),
                            (150, 180, 0.55, 8)):
        red_cloud(cv, x + cx * s, y + cy * s, sc * s, rot=r)
    if hand_up > 0:
        hx, hy = x + 30 * s, y + (330 - 120 * hand_up) * s
        sl = limb([(x + 10 * s, y + 420 * s), (hx, hy)], [70 * s, 60 * s])
        shaded(cv, sl, I["cloak"], I["cloak_sh"], ow=5 * s ** 0.5)
        hand(cv, hx, hy - 20 * s, s * 1.15, ang=0.0, skin=I["skin"], shade=I["skin_sh"], fist=False)


def itachi(cv, x, y, s, t=0.0, eyes="sharingan", spin=0.0, eye_glow=1.0, hand_up=0.0, rim="#ff6a6a", rim_a=0.5):
    itachi_body(cv, x, y, s, t, hand_up=hand_up, rim=rim, rim_a=rim_a)
    itachi_head(cv, x, y, s, t, eyes=eyes, spin=spin, eye_glow=eye_glow, rim=rim, rim_a=rim_a)


# ============================================================================ Танджиро (Demon Slayer)
TJ = dict(skin="#f6d2b4", skin_sh="#d9a184", hair="#2a0c10", hair_sh="#14050a", hair_tip="#a3242a",
          eye="#a3262c", eye_dk="#3a080c", uni="#14161e", uni_sh="#07080c", belt="#e8e4dc",
          chk_a="#1f8a5a", chk_b="#0c0e12", wrap="#eeeae2", scar="#9a2a2a")


def hanafuda(cv, x, y, s, a=1.0):
    """серьга-ханафуда: белая карточка с красным солнцем"""
    cv.drawLine(x, y - 10 * s, x, y + 2 * s, paint("#2a2a30", a, stroke=2 * s))
    r = skia.Rect(x - 9 * s, y, x + 9 * s, y + 34 * s)
    cv.drawRect(r, paint("#f4f0e6", a))
    cv.drawCircle(x, y + 12 * s, 6.5 * s, paint("#d8262c", a))
    for k in range(3):
        cv.drawLine(x - 7 * s, y + (24 + k * 3.5) * s, x + 7 * s, y + (24 + k * 3.5) * s, paint("#2a2a30", a, stroke=1.4 * s))
    cv.drawRect(r, paint("#1a1a20", a, stroke=1.8 * s))


def tj_spikes(x, y, s, cx, cy, r0, r1, n, a0, a1, jitter=0.0):
    pts = []
    for i in range(n * 2 + 1):
        a = a0 + (a1 - a0) * i / (n * 2)
        rr = r1 if i % 2 else r0
        if i % 2:
            rr += jitter * ((i * 37) % 7 - 3)
        pts.append((x + (cx + math.cos(a) * rr) * s, y + (cy + math.sin(a) * rr) * s))
    return pts


def tanjiro_head(cv, x, y, s, t=0.0, mouth="flat", look=(0.0, 0.0), closed=False, rim="#7fd8ff", rim_a=0.55,
                 eye_glow=0.0, glow_c="#5ec8ff", blink=True, puff=0.0):
    J = TJ
    # задние волосы — колючий силуэт
    back = path_poly(P(x, y, s, [(-86, -86), (-114, -104), (-94, -136), (-134, -158), (-102, -184), (-132, -222),
                                 (-94, -236), (-108, -278), (-62, -272), (-52, -314), (-12, -292), (20, -320), (42, -288),
                                 (86, -302), (86, -264), (124, -262), (100, -228), (136, -208), (102, -186), (132, -156),
                                 (96, -138), (114, -106), (86, -86)]), smooth=0.12)
    cv.drawPath(back, paint(shader=radial(x, y - 175 * s, 150 * s, [col(J["hair"]), col(J["hair"]), col(J["hair_tip"])],
                                          [0, 0.66, 1])))
    cv.drawPath(back, paint("#050203", 1, stroke=6 * s ** 0.5))
    neck = path_poly(P(x, y, s, [(-26, -60), (26, -60), (30, 12), (-30, 12)]), smooth=0.2)
    shaded(cv, neck, J["skin"], J["skin_sh"], sdy=-22 * s, ow=5 * s ** 0.5)
    face = path_poly(P(x, y, s, [(0, -232), (70, -212), (84, -150), (78, -100), (54, -58), (20, -36), (0, -32),
                                 (-20, -36), (-54, -58), (-78, -100), (-84, -150), (-70, -212)]), smooth=0.9)
    shaded(cv, face, J["skin"], J["skin_sh"], sdx=-14 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # уши + серьги
    for sx in (-1, 1):
        ear = path_poly(P(x, y, s, [(sx * 80, -140), (sx * 96, -146), (sx * 98, -116), (sx * 82, -102)]), smooth=0.8)
        shaded(cv, ear, J["skin"], J["skin_sh"], ow=4 * s ** 0.5)
        hanafuda(cv, x + sx * 90 * s, y - 100 * s + math.sin(t * 3 + sx) * 1.5 * s, s)
    # шрам-ожог на лбу (его левая сторона = справа в кадре)
    scar = path_poly(P(x, y, s, [(26, -200), (44, -214), (62, -206), (66, -188), (54, -176), (58, -164), (40, -168),
                                 (30, -178)]), smooth=0.6)
    cv.drawPath(scar, paint(J["scar"], 0.85))
    # глаза
    lx, ly = look
    bl = 1.0
    if blink and not closed:
        ph = (t % 3.7) / 3.7
        if ph > 0.96:
            bl = 0.15
    for sx in (-1, 1):
        ex, ey = x + sx * 36 * s, y - 128 * s
        if closed or bl < 0.5:
            cv.drawPath(path_poly([(ex - 22 * s, ey + 2 * s), (ex, ey + 8 * s), (ex + 22 * s, ey + 2 * s)], close=False,
                                  smooth=1), paint("#140608", 1, stroke=5 * s ** 0.8))
        else:
            eye = path_poly([(ex - 24 * s, ey - 2 * s), (ex - 8 * s, ey - 20 * s), (ex + 16 * s, ey - 20 * s),
                             (ex + 26 * s, ey - 4 * s), (ex + 12 * s, ey + 18 * s), (ex - 14 * s, ey + 18 * s)], smooth=0.8)
            cv.drawPath(eye, paint("#fbf6f0"))
            cv.save()
            cv.clipPath(eye, doAntiAlias=True)
            ix, iy = ex + lx * 7 * s, ey + 2 * s + ly * 5 * s
            cv.drawCircle(ix, iy, 15 * s, paint(shader=radial(ix, iy + 6 * s, 16 * s, [col("#e05a4a"), col(J["eye"]),
                                                                                        col(J["eye_dk"])])))
            cv.drawCircle(ix, iy, 7 * s, paint("#1a0204"))
            cv.drawCircle(ix - 5 * s, iy - 6 * s, 4 * s, paint("#ffffff", 0.95))
            cv.drawCircle(ix + 5 * s, iy + 6 * s, 2 * s, paint("#ffffff", 0.7))
            cv.restore()
            cv.drawPath(path_poly([(ex - 26 * s, ey - 1 * s), (ex - 8 * s, ey - 22 * s), (ex + 16 * s, ey - 22 * s),
                                   (ex + 28 * s, ey - 4 * s)], close=False, smooth=1), paint("#140608", 1, stroke=6 * s ** 0.8))
            if eye_glow > 0:
                glow(cv, ex, ey, 46 * s, glow_c, 0.5 * eye_glow)
        # брови — решительные
        cv.drawLine(x + sx * 16 * s, y - 158 * s, x + sx * 58 * s, y - 166 * s, paint(J["hair"], 1, stroke=7 * s ** 0.8))
    cv.drawLine(x + 2 * s, y - 104 * s, x - 2 * s, y - 92 * s, paint(J["skin_sh"], 1, stroke=4 * s ** 0.8))
    # рот
    my = y - 64 * s
    if mouth == "open":
        m = path_poly([(x - 16 * s, my - 4 * s), (x + 16 * s, my - 4 * s), (x + 10 * s, my + 12 * s), (x - 10 * s, my + 12 * s)],
                      smooth=0.7)
        cv.drawPath(m, paint("#5a1018"))
        cv.drawPath(m, paint("#140608", 1, stroke=3.5 * s ** 0.8))
    elif mouth == "smile":
        cv.drawPath(path_poly([(x - 16 * s, my - 2 * s), (x, my + 7 * s), (x + 16 * s, my - 2 * s)], close=False, smooth=1),
                    paint("#140608", 1, stroke=4 * s ** 0.8))
    elif mouth == "blow":      # выдох трубочкой
        cv.drawOval(skia.Rect(x - 7 * s, my - 6 * s, x + 7 * s, my + 8 * s), paint("#5a1018"))
        cv.drawOval(skia.Rect(x - 7 * s, my - 6 * s, x + 7 * s, my + 8 * s), paint("#140608", 1, stroke=3 * s ** 0.8))
    else:
        cv.drawLine(x - 14 * s, my, x + 14 * s, my, paint("#140608", 0.95, stroke=4 * s ** 0.8))
    if puff > 0:   # щёки при задержке дыхания
        for sx in (-1, 1):
            glow(cv, x + sx * 50 * s, y - 86 * s, 26 * s, "#ff7a7a", 0.45 * puff)
    # чёлка: острые пряди с красными кончиками
    bangs = [(-92, -206), (-86, -146), (-70, -196), (-54, -150), (-38, -204), (-20, -156), (-4, -208), (12, -162),
             (24, -214), (40, -222), (64, -218), (78, -206), (90, -150), (96, -212), (82, -264), (0, -298), (-82, -264)]
    bp = path_poly(P(x, y, s, bangs), smooth=0.12)
    cv.drawPath(bp, paint(shader=linear(x, y - 300 * s, x, y - 146 * s, [col(J["hair"]), col(J["hair"]), col(J["hair_tip"])],
                                        [0, 0.6, 1])))
    cv.drawPath(bp, paint("#050203", 1, stroke=6 * s ** 0.5))
    if rim_a > 0:
        cv.save()
        cv.clipPath(bp, doAntiAlias=True)
        cv.translate(-6 * s, 0)
        cv.drawPath(bp, paint(rim, rim_a * 0.35, stroke=3 * s))
        cv.restore()
    for (ax, ay, bx, by) in ((-56, -262, -54, -170), (-10, -280, -14, -176), (40, -276, 30, -226)):
        cv.drawLine(x + ax * s, y + ay * s, x + bx * s, y + by * s, paint("#6a1a20", 0.8, stroke=3 * s ** 0.8))


def checker_fill(cv, path, x0, y0, x1, y1, cell, a="#1f8a5a", b="#0c0e12", rot=0.0):
    cv.save()
    cv.clipPath(path, doAntiAlias=True)
    cv.drawRect(skia.Rect(x0, y0, x1, y1), paint(b))
    i = 0
    yy = y0
    while yy < y1:
        xx = x0 + (cell if i % 2 else 0)
        while xx < x1:
            cv.drawRect(skia.Rect(xx, yy, xx + cell, yy + cell), paint(a))
            xx += 2 * cell
        yy += cell
        i += 1
    cv.restore()


def katana(cv, x, y, s, ang, length=560, glow_c=None, glow_k=0.0):
    """чёрный клинок ничирин Танджиро: (x, y) — гарда, ang — направление клинка (рад)"""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    L = length * s
    if glow_c and glow_k > 0:
        cv.drawRect(skia.Rect(10 * s, -14 * s, L, 14 * s), paint(glow_c, 0.5 * glow_k, blur=18 * s, blend="screen"))
    blade = path_poly([(10 * s, -9 * s), (L - 40 * s, -9 * s), (L, 6 * s), (L - 40 * s, 9 * s), (10 * s, 9 * s)], smooth=0.0)
    cv.drawPath(blade, paint(shader=linear(0, -9 * s, 0, 9 * s, [col("#3a3e4a"), col("#0a0b10"), col("#1a1c24")])))
    cv.drawLine(14 * s, 4 * s, L - 40 * s, 4 * s, paint("#8a90a0", 0.8, stroke=1.6 * s))
    cv.drawPath(blade, paint("#000000", 1, stroke=3 * s))
    # гарда-шестиугольник и рукоять
    hexp = path_poly([(math.cos(k / 6 * 6.283) * 22 * s, math.sin(k / 6 * 6.283) * 22 * s) for k in range(6)])
    cv.drawPath(hexp, paint("#1a1a1e"))
    cv.drawPath(hexp, paint("#6a6e78", 1, stroke=2.5 * s))
    grip = skia.Rect(-150 * s, -11 * s, -6 * s, 11 * s)
    cv.drawRect(grip, paint("#0e0f14"))
    for k in range(7):
        gx = -142 * s + k * 20 * s
        cv.drawPath(path_poly([(gx, -11 * s), (gx + 10 * s, 0), (gx, 11 * s), (gx - 10 * s, 0)]), paint("#8a1f24"))
    cv.drawRect(grip, paint("#000000", 1, stroke=2.5 * s))
    cv.restore()


def tanjiro_body(cv, x, y, s, t=0.0, pose="idle", rim="#7fd8ff", rim_a=0.5, sword_glow=None, sword_k=0.0, breath=0.0):
    J = TJ
    ow = 6 * s ** 0.5
    bk = 1.0 + 0.04 * breath     # грудь на вдохе
    for sx in (-1, 1):
        leg = path_poly(P(x, y, s, [(sx * 10, 520), (sx * 96, 520), (sx * 92, 840), (sx * 24, 840)]), smooth=0.25)
        shaded(cv, leg, J["uni"], J["uni_sh"], sdx=sx * 10 * s, ow=ow)
        wrap = path_poly(P(x, y, s, [(sx * 24, 820), (sx * 90, 820), (sx * 84, 990), (sx * 30, 990)]), smooth=0.2)
        shaded(cv, wrap, J["wrap"], "#bdb8ae", sdx=sx * 6 * s, ow=ow)
        for k in range(4):
            yy = y + (850 + k * 36) * s
            cv.drawLine(x + sx * 30 * s, yy, x + sx * 86 * s, yy + 14 * s, paint("#a8a298", 1, stroke=2.4 * s))
        foot = path_poly(P(x, y, s, [(sx * 20, 984), (sx * 100, 984), (sx * 110, 1030), (sx * 14, 1030)]), smooth=0.4)
        shaded(cv, foot, "#3a2a20", "#1e140e", sdy=-6 * s, ow=ow)
    # торс-униформа
    torso = path_poly(P(x, y, s, [(-60 * bk, -6), (60 * bk, -6), (140 * bk, 30), (150 * bk, 300), (120, 540), (-120, 540),
                                  (-150 * bk, 300), (-140 * bk, 30)]), smooth=0.3)
    shaded(cv, torso, J["uni"], J["uni_sh"], sdx=-20 * s, ow=ow)
    for k in range(4):
        cv.drawCircle(x, y + (90 + k * 90) * s, 6 * s, paint("#c8b070"))
    belt = path_poly(P(x, y, s, [(-128, 400), (128, 400), (126, 446), (-126, 446)]), smooth=0.1)
    shaded(cv, belt, J["belt"], "#b8b2a6", sdy=-6 * s, ow=4 * s ** 0.5)
    # хаори в клетку: две полы
    sw = math.sin(t * 1.6) * 10
    for sx in (-1, 1):
        flap = path_poly(P(x, y, s, [(sx * 46, -4), (sx * 150 * bk, 26), (sx * 196, 280), (sx * (210 + sw * sx * 0.3), 700),
                                     (sx * 92, 712), (sx * 80, 300)]), smooth=0.25)
        checker_fill(cv, flap, x - 240 * s, y - 20 * s, x + 240 * s, y + 740 * s, 34 * s, J["chk_a"], J["chk_b"])
        cv.drawPath(flap, paint("#000000", 0.25, blur=0))
        cv.save()
        cv.clipPath(flap, doAntiAlias=True)
        cv.drawRect(skia.Rect(x - 240 * s, y - 20 * s, x + 240 * s, y + 740 * s),
                    paint(shader=linear(x - sx * 40 * s, 0, x + sx * 220 * s, 0, [col("#000000", 0.0), col("#000000", 0.45)])))
        cv.restore()
        cv.drawPath(flap, paint("#020304", 1, stroke=ow))
        if rim_a > 0 and sx < 0:
            cv.drawPath(flap, paint(rim, rim_a * 0.5, stroke=4 * s))
    # руки
    sk = dict(skin=J["skin"], shade=J["skin_sh"])
    if pose == "sword":      # двумя руками за рукоять, клинок вверх-вправо
        ang = math.radians(-62)
        dx, dy = math.cos(ang), math.sin(ang)
        gx, gy = x + 70 * s, y + 170 * s
        h1 = (gx - dx * 46 * s, gy - dy * 46 * s)
        h2 = (gx - dx * 112 * s, gy - dy * 112 * s)
        for sx, (hx, hy) in ((-1, h2), (1, h1)):
            arm = limb([(x + sx * 150 * s, y + 50 * s), (x + sx * 110 * s, y + 250 * s), (hx, hy)],
                       [64 * s, 56 * s, 48 * s])
            checker_fill(cv, arm, x - 260 * s, y, x + 260 * s, y + 400 * s, 34 * s, J["chk_a"], J["chk_b"])
            cv.drawPath(arm, paint("#020304", 1, stroke=ow))
        katana(cv, gx, gy, s, ang, glow_c=sword_glow, glow_k=sword_k)
        hand(cv, *h2, s * 1.1, ang=ang + 1.57, **sk)
        hand(cv, *h1, s * 1.1, ang=ang + 1.57, **sk)
    elif pose == "chest":    # ладонь на груди (дыхание)
        for sx, (ex, ey) in ((-1, (-150, 360)), (1, (20, 170))):
            arm = limb([(x + sx * 150 * s, y + 50 * s), (x + (sx * 160 if sx < 0 else 110) * s, y + 230 * s),
                        (x + ex * s, y + ey * s)], [64 * s, 56 * s, 48 * s])
            checker_fill(cv, arm, x - 260 * s, y, x + 260 * s, y + 500 * s, 34 * s, J["chk_a"], J["chk_b"])
            cv.drawPath(arm, paint("#020304", 1, stroke=ow))
            hand(cv, x + ex * s, y + ey * s, s * 1.1, ang=0.0 if sx < 0 else 1.2, fist=sx < 0, **sk)
    else:                    # руки вдоль тела
        for sx in (-1, 1):
            arm = limb([(x + sx * 150 * s, y + 50 * s), (x + sx * 176 * s, y + 250 * s), (x + sx * 170 * s, y + 430 * s)],
                       [64 * s, 56 * s, 50 * s])
            checker_fill(cv, arm, x - 260 * s, y, x + 260 * s, y + 500 * s, 34 * s, J["chk_a"], J["chk_b"])
            cv.drawPath(arm, paint("#020304", 1, stroke=ow))
            hand(cv, x + sx * 170 * s, y + 450 * s, s * 1.1, ang=0.0, **sk)


def tanjiro(cv, x, y, s, t=0.0, pose="idle", mouth="flat", look=(0.0, 0.0), closed=False, rim="#7fd8ff", rim_a=0.5,
            sword_glow=None, sword_k=0.0, breath=0.0, eye_glow=0.0, glow_c="#5ec8ff"):
    tanjiro_body(cv, x, y, s, t, pose=pose, rim=rim, rim_a=rim_a, sword_glow=sword_glow, sword_k=sword_k, breath=breath)
    tanjiro_head(cv, x, y, s, t, mouth=mouth, look=look, closed=closed, rim=rim, rim_a=rim_a, eye_glow=eye_glow,
                 glow_c=glow_c)
