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
             cover_eye=False, eyes_closed=(False, False), rim="#9fd3ff", rim_a=0.6, sweat=False, wide=0.0):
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
        "throw": ([(-160, 70), (-300, 120), (-380, 40)], [(160, 70), (310, -10), (250, -190)]),
        "punch": ([(-160, 70), (-200, 230), (-60, 200)], [(160, 70), (340, 80), (520, 60)]),
        "rope": ([(-160, 70), (-230, 270), (-280, 410)], [(160, 70), (230, 270), (280, 410)]),
        "squat": ([(-160, 70), (-250, 220), (-330, 330)], [(160, 70), (250, 220), (330, 330)]),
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
             fist=pose not in ("switch",))
        if pose == "throw" and arm[2][1] < 0 and arm[2][0] > 0:
            cv.drawCircle(hx, hy - 38 * s, 34 * s, paint("#f4f1ea"))
            cv.drawCircle(hx, hy - 38 * s, 34 * s, paint(OUT, 1, stroke=4 * s))
            cv.drawArc(skia.Rect(hx - 26 * s, hy - 64 * s, hx + 26 * s, hy - 12 * s), 200, 140, False,
                       paint("#d62828", 1, stroke=3 * s))


def guy(cv, x, y, s, t=0.0, pose="idle", **kw):
    head_kw = {k: v for k, v in kw.items() if k in ("look", "blink", "mouth", "eye_glow", "glow_c", "cover_eye",
                                                     "eyes_closed", "rim", "rim_a", "sweat", "wide")}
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


# ============================================================================ ЛУФФИ (One Piece)
LU = dict(skin="#f4c79e", skin_sh="#d39570", hair="#14101a", hair_sh="#050307", straw="#f2c94c", straw_sh="#c4932a",
          straw_ln="#b07d20", band="#d62828", vest="#d62828", vest_sh="#8e1414", shorts="#3c6fb5", shorts_sh="#25497f",
          cuff="#5b8fd0", sash="#f2c94c", sash_sh="#c4932a", sandal="#8a5a2c", scar="#c0605a")


def straw_hat(cv, x, y, s, rim="#ffd27a", rim_a=0.5, tilt=0.0):
    """соломенная шляпа: купол, красная лента, широкие поля"""
    L = LU
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(tilt))
    brim = path_poly([(px * s, py * s) for px, py in [(-205, -228), (-140, -258), (0, -268), (140, -258), (205, -228),
                                                      (140, -196), (0, -188), (-140, -196)]], smooth=0.9)
    shaded(cv, brim, L["straw"], L["straw_sh"], sdy=-12 * s, ow=6 * s ** 0.5, rim=rim, rdy=-5 * s, rim_a=rim_a)
    cv.save()
    cv.clipPath(brim, doAntiAlias=True)
    for k in range(-8, 9):
        cv.drawLine(k * 26 * s, -268 * s, k * 30 * s, -188 * s, paint(L["straw_ln"], 0.35, stroke=2 * s))
    cv.restore()
    crown = path_poly([(px * s, py * s) for px, py in [(-104, -240), (-100, -300), (-70, -346), (0, -362), (70, -346),
                                                       (100, -300), (104, -240)]], smooth=0.7)
    shaded(cv, crown, L["straw"], L["straw_sh"], sdx=-20 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    cv.save()
    cv.clipPath(crown, doAntiAlias=True)
    for k in range(6):
        yy = (-350 + k * 18) * s
        cv.drawLine(-110 * s, yy, 110 * s, yy + 4 * s, paint(L["straw_ln"], 0.3, stroke=2 * s))
    cv.restore()
    band = path_poly([(px * s, py * s) for px, py in [(-104, -276), (0, -282), (104, -276), (104, -244), (0, -238),
                                                      (-104, -244)]], smooth=0.4)
    shaded(cv, band, L["band"], "#9a1414", sdx=-14 * s, ow=5 * s ** 0.5)
    cv.restore()


def luffy_head(cv, x, y, s, t=0.0, grin=1.0, laugh=0.0, hat=True, rim="#ffd27a", rim_a=0.55, look=(0, 0),
               eyes="open", determined=0.0):
    L = LU
    neck = path_poly(P(x, y, s, [(-30, -60), (30, -60), (34, 12), (-34, 12)]), smooth=0.2)
    shaded(cv, neck, L["skin"], L["skin_sh"], sdy=-22 * s, ow=5 * s ** 0.5)
    back = path_poly(P(x, y, s, [(-98, -120), (-120, -170), (-100, -230), (-60, -266), (0, -280), (60, -266),
                                 (100, -230), (120, -170), (98, -120), (70, -100), (-70, -100)]), smooth=0.7)
    shaded(cv, back, L["hair_sh"], None, ow=6 * s ** 0.5)
    for sx in (-1, 1):
        ear = ellipse_path(x + sx * 86 * s, y - 120 * s, 16 * s, 24 * s)
        shaded(cv, ear, L["skin"], L["skin_sh"], sdx=sx * 5 * s, ow=5 * s ** 0.5)
    face = path_poly(P(x, y, s, [(0, -238), (72, -216), (88, -150), (84, -100), (60, -58), (26, -34), (0, -30),
                                 (-26, -34), (-60, -58), (-84, -100), (-88, -150), (-72, -216)]), smooth=0.95)
    shaded(cv, face, L["skin"], L["skin_sh"], sdx=-16 * s, sdy=-4 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # глаза: крупные чёрные с бликом
    for sx in (-1, 1):
        ex, ey = x + sx * 36 * s, y - 128 * s
        if eyes == "closed" or laugh > 0.6:
            cv.drawPath(path_poly([(ex - 20 * s, ey + 4 * s), (ex, ey - 10 * s), (ex + 20 * s, ey + 4 * s)], close=False,
                                  smooth=1), paint(OUT, 1, stroke=6 * s ** 0.8))
            continue
        ix, iy = ex + look[0] * 5 * s, ey + look[1] * 4 * s
        cv.drawOval(skia.Rect.MakeXYWH(ix - 15 * s, iy - 19 * s, 30 * s, 38 * s), paint("#fbf7f2"))
        cv.drawOval(skia.Rect.MakeXYWH(ix - 11 * s, iy - 15 * s, 22 * s, 30 * s), paint("#0b0810"))
        cv.drawCircle(ix + 4 * s, iy - 7 * s, 5 * s, paint("#ffffff"))
        cv.drawOval(skia.Rect.MakeXYWH(ix - 15 * s, iy - 19 * s, 30 * s, 38 * s), paint(OUT, 1, stroke=3.5 * s ** 0.8))
        # брови
        by = y - (168 + 6 * determined) * s
        cv.drawLine(ex - 20 * s, by - sx * 2 * s * determined * 4, ex + 20 * s, by + sx * 2 * s * determined * 4,
                    paint(L["hair"], 1, stroke=7 * s ** 0.8))
    # шрам под левым глазом (справа на экране)
    sx0, sy0 = x + 36 * s, y - 92 * s
    cv.drawPath(path_poly([(sx0 - 22 * s, sy0 - 2 * s), (sx0, sy0 + 5 * s), (sx0 + 22 * s, sy0 - 2 * s)], close=False,
                          smooth=1), paint(L["scar"], 1, stroke=3.5 * s ** 0.8))
    for k in (-1, 0, 1):
        cv.drawLine(sx0 + k * 12 * s, sy0 - 6 * s + abs(k) * 2 * s, sx0 + k * 12 * s, sy0 + 8 * s, paint(L["scar"], 1,
                                                                                                      stroke=2.6 * s ** 0.8))
    cv.drawLine(x + 2 * s, y - 104 * s, x - 3 * s, y - 90 * s, paint(L["skin_sh"], 1, stroke=4 * s ** 0.8))
    # улыбка до ушей
    if grin > 0:
        op = 14 + 20 * laugh
        mouth = path_poly(P(x, y, s, [(-60, -74), (-30, -66), (0, -64), (30, -66), (60, -74), (44, -64 + op * 0.7),
                                      (0, -56 + op), (-44, -64 + op * 0.7)]), smooth=0.75)
        cv.drawPath(mouth, paint("#5a1018"))
        cv.save()
        cv.clipPath(mouth, doAntiAlias=True)
        cv.drawPath(path_poly(P(x, y, s, [(-62, -78), (0, -66), (62, -78), (44, -58), (0, -52), (-44, -58)]), smooth=0.6),
                    paint("#fbf6ee"))
        cv.drawOval(skia.Rect.MakeXYWH(x - 24 * s, y - (60 - op * 0.6) * s, 48 * s, 18 * s), paint("#e0606a"))
        for k in range(-5, 6):
            cv.drawLine(x + k * 10 * s, y - 76 * s, x + k * 10 * s, y - 60 * s, paint("#c9bfb4", 0.8, stroke=1.6 * s))
        cv.restore()
        cv.drawPath(mouth, paint(OUT, 1, stroke=4.5 * s ** 0.8))
    else:
        cv.drawLine(x - 18 * s, y - 60 * s, x + 18 * s, y - 62 * s, paint(OUT, 1, stroke=5 * s ** 0.8))
    # лохматая чёлка
    front = path_poly(P(x, y, s, [(-96, -110), (-118, -160), (-96, -176), (-120, -214), (-80, -222), (-74, -258),
                                  (-30, -246), (0, -262), (30, -246), (74, -258), (80, -222), (120, -214), (96, -176),
                                  (118, -160), (96, -110), (80, -150), (64, -134), (52, -178), (28, -146), (8, -184),
                                  (-14, -146), (-38, -182), (-56, -138), (-70, -168), (-82, -132)]), smooth=0.35)
    shaded(cv, front, L["hair"], L["hair_sh"], sdx=10 * s, sdy=10 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s,
           rim_a=rim_a)
    if hat:
        straw_hat(cv, x, y + 34 * s, s, rim=rim, rim_a=rim_a)


def rubber_arm(cv, pts, w0, w1, s, skin=None, shade=None):
    """резиновая рука вдоль ломаной: тоньше в середине при растяжении"""
    L = LU
    n = len(pts)
    ws = [w0 + (w1 - w0) * i / (n - 1) for i in range(n)]
    if n > 2:
        mid = n // 2
        ws = [w * (0.72 if 0 < i < n - 1 else 1.0) for i, w in enumerate(ws)]
    path = limb(pts, ws, smooth=0.6)
    shaded(cv, path, skin or L["skin"], shade or L["skin_sh"], sdx=0, sdy=-10 * s, ow=6 * s ** 0.5, rim="#ffd27a",
           rdy=-5 * s, rim_a=0.5)


def luffy_body(cv, x, y, s, t=0.0, pose="idle", stretch=0.0, rim="#ffd27a", rim_a=0.55, punch_k=0.0):
    L = LU
    br = math.sin(t * 2.4) * 3 * s
    for sx in (-1, 1):
        shin = path_poly(P(x, y, s, [(sx * 30, 620), (sx * 112, 620), (sx * 104, 990), (sx * 46, 990)]), smooth=0.2)
        shaded(cv, shin, L["skin"], L["skin_sh"], sdx=sx * 10 * s, ow=6 * s ** 0.5, rim=rim, rim_a=rim_a * 0.6)
        sand = path_poly(P(x, y, s, [(sx * 30, 985), (sx * 128, 985), (sx * 140, 1040), (sx * 22, 1040)]), smooth=0.5)
        shaded(cv, sand, L["sandal"], "#5a3a1c", sdy=-6 * s, ow=6 * s ** 0.5)
        cv.drawLine(x + sx * 50 * s, y + 990 * s, x + sx * 90 * s, y + 1010 * s, paint("#3a2410", 1, stroke=5 * s))
    shorts = path_poly(P(x, y + br, s, [(-150, 440), (150, 440), (170, 640), (20, 650), (0, 560), (-20, 650), (-170, 640)]),
                       smooth=0.3)
    shaded(cv, shorts, L["shorts"], L["shorts_sh"], sdx=-20 * s, ow=6 * s ** 0.5, rim=rim, rim_a=rim_a)
    for sx in (-1, 1):
        cuff = path_poly(P(x, y + br, s, [(sx * 18, 610), (sx * 172, 600), (sx * 176, 650), (sx * 16, 658)]), smooth=0.3)
        shaded(cv, cuff, L["cuff"], L["shorts_sh"], sdy=-6 * s, ow=5 * s ** 0.5)
    torso = path_poly(P(x, y + br, s, [(-46, -6), (46, -6), (140, 30), (160, 110), (150, 450), (-150, 450), (-160, 110),
                                       (-140, 30)]), smooth=0.5)
    shaded(cv, torso, L["skin"], L["skin_sh"], sdx=-24 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    # X-шрам на груди
    cx_, cy_ = x, y + 150 * s + br
    for d in (-1, 1):
        cv.drawLine(cx_ - 60 * s, cy_ - 50 * s * d, cx_ + 60 * s, cy_ + 50 * s * d, paint(L["scar"], 0.85, stroke=8 * s))
    # мышцы пресса
    for k in range(3):
        cv.drawLine(x - 30 * s, y + (300 + k * 40) * s + br, x - 6 * s, y + (304 + k * 40) * s + br,
                    paint(L["skin_sh"], 0.8, stroke=3 * s))
        cv.drawLine(x + 30 * s, y + (300 + k * 40) * s + br, x + 6 * s, y + (304 + k * 40) * s + br,
                    paint(L["skin_sh"], 0.8, stroke=3 * s))
    # жилет
    for sx in (-1, 1):
        side = path_poly(P(x, y + br, s, [(sx * 44, -8), (sx * 146, 28), (sx * 166, 110), (sx * 156, 450), (sx * 92, 450),
                                          (sx * 86, 240), (sx * 66, 80)]), smooth=0.25)
        shaded(cv, side, L["vest"], L["vest_sh"], sdx=sx * 20 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)
    sash = path_poly(P(x, y + br, s, [(-156, 420), (156, 420), (158, 470), (-158, 470)]), smooth=0.2)
    shaded(cv, sash, L["sash"], L["sash_sh"], sdy=-8 * s, ow=5 * s ** 0.5)
    # руки
    if pose == "idle":
        arms = [[(-150, 70), (-196, 280), (-188, 450)], [(150, 70), (196, 280), (188, 450)]]
    elif pose == "open":
        arms = [[(-150, 70), (-320, 40), (-420, -120)], [(150, 70), (320, 40), (420, -120)]]
    elif pose == "stretch":     # правая (на экране левая) рука оттянута далеко назад
        far = -260 - 900 * stretch
        arms = [[(-150, 70), (-200 + (far + 200) * 0.5, 50 - 40 * stretch), (far, 20 - 60 * stretch)],
                [(150, 70), (220, 220), (110, 300)]]
    elif pose == "punch":       # кулак летит в камеру
        arms = [[(-150, 70), (-196, 280), (-188, 450)], [(150, 70), (140 - 60 * punch_k, 80), (40 - 40 * punch_k, 60)]]
    else:
        arms = [[(-150, 70), (-196, 280), (-188, 450)], [(150, 70), (196, 280), (188, 450)]]
    for arm in arms:
        pts = P(x, y + br, s, arm)
        rubber_arm(cv, pts, 74 * s, 60 * s, s)
        ang = math.atan2(arm[2][1] - arm[1][1], arm[2][0] - arm[1][0]) - 1.5708
        hand(cv, pts[2][0], pts[2][1], s * 1.25, ang=ang, skin=L["skin"], shade=L["skin_sh"], fist=True)
    # рукава-плечи жилета поверх плеч
    for sx in (-1, 1):
        sh = path_poly(P(x, y + br, s, [(sx * 60, -10), (sx * 150, 26), (sx * 176, 100), (sx * 130, 112), (sx * 96, 60)]),
                       smooth=0.4)
        shaded(cv, sh, L["vest"], L["vest_sh"], sdx=sx * 12 * s, ow=6 * s ** 0.5, rim=rim, rdx=-6 * s, rim_a=rim_a)


def luffy(cv, x, y, s, t=0.0, pose="idle", stretch=0.0, grin=1.0, laugh=0.0, rim="#ffd27a", rim_a=0.55, look=(0, 0),
          determined=0.0, punch_k=0.0):
    luffy_body(cv, x, y, s, t, pose=pose, stretch=stretch, rim=rim, rim_a=rim_a, punch_k=punch_k)
    luffy_head(cv, x, y + math.sin(t * 2.4) * 3 * s, s, t, grin=grin, laugh=laugh, rim=rim, rim_a=rim_a, look=look,
               determined=determined)


def big_fist(cv, x, y, R, skin=None, shade=None):
    """кулак в камеру (ракурс): круг с костяшками"""
    L = LU
    skin, shade = skin or L["skin"], shade or L["skin_sh"]
    p = path_poly([(x + math.cos(a) * R * (1 + 0.08 * math.sin(a * 3)), y + math.sin(a) * R * 0.86)
                   for a in [i / 20 * 6.283 for i in range(20)]], smooth=0.9)
    shaded(cv, p, skin, shade, sdx=-R * 0.12, sdy=-R * 0.1, ow=max(5, R * 0.03), rim="#ffd27a", rdx=-R * 0.04, rim_a=0.5)
    for k in range(4):
        kx = x - R * 0.55 + k * R * 0.37
        cv.drawOval(skia.Rect.MakeXYWH(kx - R * 0.16, y - R * 0.62, R * 0.32, R * 0.36), paint(shade, 0.8))
        cv.drawOval(skia.Rect.MakeXYWH(kx - R * 0.16, y - R * 0.62, R * 0.32, R * 0.36), paint(OUT, 0.8, stroke=R * 0.02))
    for k in range(3):
        kx = x - R * 0.36 + k * R * 0.37
        cv.drawLine(kx, y - R * 0.3, kx, y + R * 0.2, paint(OUT, 0.7, stroke=R * 0.025))
    thumb = path_poly([(x - R * 0.7, y + R * 0.05), (x + R * 0.2, y + R * 0.1), (x + R * 0.35, y + R * 0.35),
                       (x - R * 0.6, y + R * 0.42)], smooth=0.7)
    shaded(cv, thumb, skin, shade, sdy=-R * 0.06, ow=max(4, R * 0.025))
