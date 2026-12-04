"""Персонаж и предметы: живой человек в «живописной» 2D-манере.

Каждая форма — маска (рисуется в 2× для сглаживания) -> шейдер объёма (gfx.shade) ->
краски-детали (тени глазниц, синяки под глазами, щетина, губы, складки ткани) ->
белый контур + неоновый ореол. Готовые спрайты кэшируются, живые части (глаза,
пот, руки) рисуются каждый кадр поверх.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw

from gfx import (ADraw, Canvas2x, Layers, Sprite, Theme, catmull, clamp, compose_parts, hash01, lerp, scale_pts,
                 shade, sprite_from, tex_noise)

SKIN = np.array([206, 160, 140], np.float32)       # бледная, но живая кожа (бессонница)
SHIRT = (46, 44, 58)                                # тёмная пижама
HAIR = (30, 25, 26)


def skin_color(theme: Theme, k=1.0):
    g = SKIN.mean()
    s = SKIN * 0.84 + g * 0.16                        # лёгкая десатурация, тёплая основа
    s = s * 0.95 + np.array(theme.neon, np.float32) * 0.035
    return tuple(float(c * k) for c in s)


def blur(m, s):
    return cv2.GaussianBlur(m, (0, 0), s) if s > 0 else m


def paint(rgb, m, color, a=1.0):
    m = np.clip(m * a, 0, 1)[..., None]
    rgb *= (1 - m)
    rgb += np.array(color, np.float32)[None, None, :] * m


def darken(rgb, m, k):
    rgb *= (1 - np.clip(m * k, 0, 1))[..., None]


def lighten(rgb, m, k, col=(255, 250, 248)):
    m = np.clip(m * k, 0, 1)[..., None]
    rgb += (np.array(col, np.float32)[None, None, :] - rgb) * m


def ell(cx, cy, rx, ry):
    return (cx - rx, cy - ry, cx + rx, cy + ry)


# =========================================================================== #
# Лицо крупным планом (анфас)
# =========================================================================== #
FACE_W, FACE_H = 900, 1600   # высокий холст: плечи уходят за нижний край кадра
HEAD = [(450, 108), (592, 138), (690, 248), (722, 395), (706, 540), (664, 652), (600, 756), (526, 826),
        (450, 846), (374, 826), (300, 756), (236, 652), (194, 540), (178, 395), (210, 248), (308, 138)]
EYE_L, EYE_R = (345, 452), (555, 452)
EYE_W = 120


@lru_cache(maxsize=8)
def face_sprite(theme: Theme, mood: str = "tired", shoulders: bool = True) -> Sprite:
    """mood: calm | tired | gaunt. Глаза в спрайте НЕ нарисованы — их рисует draw_eye()."""
    w, h = FACE_W, FACE_H
    cv = Canvas2x(w, h)
    tired = {"calm": 0.25, "tired": 0.8, "gaunt": 1.0}[mood]
    gaunt = 1.0 if mood == "gaunt" else 0.0

    head_pts = catmull(HEAD, 10)
    if gaunt:  # впалые щёки: сужаем нижнюю половину
        head_pts = [(450 + (x - 450) * (1 - 0.06 * clamp((y - 520) / 200)), y) for x, y in head_pts]
    head = cv.mask(lambda d, s: d.polygon(scale_pts(head_pts, s), fill=255))
    ears = cv.mask(lambda d, s: (d.ellipse([v * s for v in ell(190, 478, 30, 68)], fill=255),
                                 d.ellipse([v * s for v in ell(710, 478, 30, 68)], fill=255)))
    neck_w = 104 if not gaunt else 88
    neck = cv.mask(lambda d, s: d.polygon(scale_pts(
        catmull([(450 - neck_w, 700), (450 + neck_w, 700), (450 + neck_w + 20, 900), (450 + neck_w + 60, 1010),
                 (450 - neck_w - 60, 1010), (450 - neck_w - 20, 900)], 6), s), fill=255))
    # неровный силуэт: пучки сверху, рваная чёлка, волосы плотно облегают череп
    hair_pts = catmull([(186, 436), (174, 330), (190, 246), (224, 182), (252, 150), (246, 118), (292, 126),
                        (338, 96), (380, 88), (404, 62), (446, 80), (498, 70), (520, 52), (552, 84), (612, 98),
                        (650, 92), (664, 128), (704, 174), (726, 246), (734, 330), (718, 436), (704, 352),
                        (684, 290), (650, 252), (612, 270), (588, 232), (548, 268), (514, 236), (478, 284),
                        (446, 240), (408, 276), (378, 236), (342, 270), (300, 244), (258, 272), (226, 318),
                        (204, 380)], 5)
    hair = cv.mask(lambda d, s: d.polygon(scale_pts(hair_pts, s), fill=255))

    skin = skin_color(theme)
    warm = (236, 230, 238)
    head_c = shade(head, skin, rim=theme.neon, rim_side=1, ambient=0.36, key=0.92, rim_k=0.75, spec=0.12,
                   tex=0.12, seed=11, cool=warm)
    ears_c = shade(ears, tuple(c * 0.85 for c in skin), rim=theme.neon, rim_side=1, ambient=0.3, tex=0.1,
                   cool=warm)
    neck_c = shade(neck, tuple(c * 0.8 for c in skin), rim=theme.neon, rim_side=1, ambient=0.3, key=0.7,
                   tex=0.12, seed=5, cool=warm)
    # тень от подбородка на шее
    chin_sh = blur(cv.mask(lambda d, s: d.ellipse([v * s for v in ell(450, 760, 150, 70)], fill=255)), 22)
    darken(neck_c, chin_sh, 0.6)
    hair_c = shade(hair, HAIR, rim=theme.neon, rim_side=1, ambient=0.55, key=0.7, rim_k=0.7, tex=0.45, seed=21)

    # ---- черты лица ----
    for ex, ey in (EYE_L, EYE_R):
        sock = blur(cv.mask(lambda d, s, ex=ex, ey=ey: d.ellipse([v * s for v in ell(ex, ey - 4, 92, 54)],
                                                                 fill=255)), 16)
        darken(head_c, sock, 0.30 + 0.18 * tired)
        circ = blur(cv.mask(lambda d, s, ex=ex, ey=ey: d.ellipse([v * s for v in ell(ex + 4, ey + 40, 66, 22)],
                                                                 fill=255)), 9)
        paint(head_c, circ, (78, 52, 92), 0.55 * tired)
        bag = blur(cv.mask(lambda d, s, ex=ex, ey=ey: d.arc([v * s for v in ell(ex + 4, ey + 30, 60, 34)],
                                                             20, 160, fill=255, width=int(3 * s))), 1.5)
        darken(head_c, bag, 0.35 * tired)
        # складка века
        crease = blur(cv.mask(lambda d, s, ex=ex, ey=ey: d.arc([v * s for v in ell(ex, ey - 6, 64, 34)],
                                                                200, 340, fill=255, width=int(3 * s))), 1.5)
        darken(head_c, crease, 0.45)
    # брови
    for sx in (-1, 1):
        bx = 450 + sx * 105
        pts = [(bx - sx * 72, 398), (bx - sx * 20, 382), (bx + sx * 40, 384), (bx + sx * 78, 400)]
        brow = cv.mask(lambda d, s, pts=pts: d.line(scale_pts(catmull(pts, 6, closed=False), s), fill=255,
                                                     width=int(17 * s), joint="curve"))
        paint(head_c, blur(brow, 1.2) * (0.6 + 0.4 * tex_noise(h, w, 31)), (44, 34, 34), 0.95)
    # нос
    nose_sh = blur(cv.mask(lambda d, s: d.polygon(scale_pts([(462, 455), (476, 455), (494, 585), (470, 600)], s),
                                                  fill=255)), 7)
    darken(head_c, nose_sh, 0.32)
    tip = blur(cv.mask(lambda d, s: d.ellipse([v * s for v in ell(446, 584, 18, 14)], fill=255)), 5)
    lighten(head_c, tip, 0.25)
    bridge = blur(cv.mask(lambda d, s: d.line(scale_pts([(444, 470), (442, 560)], s), fill=255, width=int(8 * s))), 5)
    lighten(head_c, bridge, 0.12)
    for nx_ in (424, 476):
        nost = blur(cv.mask(lambda d, s, nx_=nx_: d.ellipse([v * s for v in ell(nx_, 614, 14, 8)], fill=255)), 2)
        paint(head_c, nost, (52, 30, 32), 0.85)
        wing = blur(cv.mask(lambda d, s, nx_=nx_: d.arc([v * s for v in ell(nx_ + (nx_ - 450) * 0.3, 600, 22, 20)],
                                                         90 if nx_ < 450 else -30, 210 if nx_ < 450 else 90,
                                                         fill=255, width=int(3 * s))), 1.2)
        darken(head_c, wing, 0.4)
    # носогубные складки
    for sx in (-1, 1):
        fold = blur(cv.mask(lambda d, s, sx=sx: d.line(scale_pts(catmull(
            [(450 + sx * 40, 610), (450 + sx * 68, 650), (450 + sx * 78, 700)], 6, closed=False), s),
            fill=255, width=int(5 * s))), 4)
        darken(head_c, fold, 0.28 + 0.15 * tired)
    # губы
    up = catmull([(378, 690), (412, 676), (450, 682), (488, 676), (522, 690), (450, 694)], 6)
    lo = catmull([(382, 692), (450, 696), (518, 692), (488, 716), (450, 722), (412, 716)], 6)
    lip_u = cv.mask(lambda d, s: d.polygon(scale_pts(up, s), fill=255))
    lip_l = cv.mask(lambda d, s: d.polygon(scale_pts(lo, s), fill=255))
    paint(head_c, blur(lip_u, 1.2), (124, 78, 80), 0.55)
    paint(head_c, blur(lip_l, 1.5), (150, 98, 96), 0.40)
    mline = blur(cv.mask(lambda d, s: d.line(scale_pts(catmull([(380, 691), (420, 694), (450, 697), (480, 694),
                                                                (520, 691)], 4, closed=False), s), fill=255,
                                             width=int(4 * s))), 1)
    paint(head_c, mline, (40, 22, 26), 0.9)
    lip_hl = blur(cv.mask(lambda d, s: d.ellipse([v * s for v in ell(440, 706, 22, 5)], fill=255)), 2.5)
    lighten(head_c, lip_hl, 0.10)
    # трещинки на губах
    for i in range(7):
        x = 400 + i * 16
        cr = cv.mask(lambda d, s, x=x: d.line(scale_pts([(x, 701), (x + 2, 710)], s), fill=255, width=int(1 * s)))
        darken(head_c, cr, 0.15)
    # щетина
    stub = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(
        [(300, 640), (380, 660), (450, 650), (520, 660), (600, 640), (610, 740), (530, 818), (450, 838),
         (370, 818), (290, 740)], 6), s), fill=255))
    stub = blur(stub, 14) * (1 - blur(lip_u + lip_l, 6))
    rng = np.random.default_rng(5)
    dots = (rng.random((h, w)) > 0.55).astype(np.float32)
    darken(head_c, stub * dots, 0.22)
    darken(head_c, stub, 0.10)
    # морщины на лбу
    for i, y in enumerate((300, 326, 350)):
        wr = blur(cv.mask(lambda d, s, y=y: d.arc([v * s for v in ell(450, y + 90, 150 - i * 12, 90)],
                                                   235, 305, fill=255, width=int(2 * s))), 1.5)
        darken(head_c, wr, 0.16)
    # впалые щёки
    if gaunt:
        for sx in (-1, 1):
            hol = blur(cv.mask(lambda d, s, sx=sx: d.ellipse([v * s for v in ell(450 + sx * 175, 610, 60, 80)],
                                                              fill=255)), 26)
            darken(head_c, hol, 0.35)
    # область глаз: тёмная подложка (глаз рисуется поверх каждый кадр)
    for ex, ey in (EYE_L, EYE_R):
        alm = blur(cv.mask(lambda d, s, ex=ex, ey=ey: d.ellipse([v * s for v in ell(ex, ey, 64, 30)], fill=255)), 4)
        paint(head_c, alm, (34, 22, 26), 0.9)

    parts = [(ears, ears_c), (neck, neck_c)]
    if shoulders:
        sh = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(
            [(-40, 1660), (-40, 1150), (40, 1060), (160, 1000), (300, 955), (450, 992), (600, 955), (740, 1000),
             (860, 1060), (940, 1150), (940, 1660)], 8), s), fill=255))
        sh_c = shade(sh, SHIRT, rim=theme.neon, rim_side=1, ambient=0.45, key=0.6, tex=0.25, seed=41)
        parts.append((sh, sh_c))
    parts += [(head, head_c), (hair, hair_c)]

    def details(d, ad):
        # пряди волос: тёмные и светлые (блик от холодного ключа слева сверху)
        r = np.random.default_rng(9)
        for i in range(220):
            x0 = r.uniform(210, 690)
            y0 = r.uniform(80, 190)
            ln = r.uniform(50, 150)
            ang = math.pi / 2 + (x0 - 450) / 380 + r.uniform(-0.3, 0.3)
            pts = [(x0, y0)]
            for k in range(1, 6):
                pts.append((pts[-1][0] + math.cos(ang) * ln / 5 + r.uniform(-3, 3),
                            pts[-1][1] + math.sin(ang) * ln / 5 * 0.7))
            if i % 3 == 0 and x0 < 520:
                c = int(r.uniform(86, 132))
                d.line(pts, fill=(c, c - 8, c - 2, 70), width=int(r.uniform(1, 3)))
            else:
                c = int(r.uniform(10, 46))
                d.line(pts, fill=(c, c - 4, c - 2, 130), width=int(r.uniform(1, 3)))
        if shoulders:
            # ворот пижамы и складки
            d.line(catmull([(300, 958), (390, 1050), (450, 1120)], 6, closed=False), fill=(18, 16, 22, 255), width=6)
            d.line(catmull([(600, 958), (510, 1050), (450, 1120)], 6, closed=False), fill=(18, 16, 22, 255), width=6)
            for x0, x1 in ((160, 230), (700, 650), (250, 300), (760, 700)):
                d.line([(x0, 1070), (x1, 1300)], fill=(20, 18, 26, 150), width=4)
            for k in range(5):   # пуговицы пижамы
                d.ellipse(ell(452, 1170 + k * 110, 9, 9), fill=(70, 66, 82, 255), outline=(16, 14, 20, 255), width=2)

    def gdet(g):
        # вены на висках «просвечивают»
        for sx in (-1, 1):
            x = 450 + sx * 232
            pts = catmull([(x, 300), (x + sx * 8, 345), (x - sx * 4, 390), (x + sx * 6, 430)], 5, closed=False)
            g.line(pts, fill=theme.neon + (120,), width=3)
            g.line([(x + sx * 4, 350), (x + sx * 26, 372)], fill=theme.neon + (90,), width=2)

    anchors = {"eyeL": EYE_L, "eyeR": EYE_R, "mouth": (450, 696), "forehead": (450, 300), "chin": (450, 830),
               "neck": (450, 960), "nose": (450, 590)}
    spr = sprite_from(w, h, parts, theme, details=details, glow_details=gdet, anchors=anchors,
                      outline_w=3, glow_w=8)
    if not shoulders:
        # шея плавно растворяется в вороте торса (лицо кладётся поверх торса)
        ys = np.arange(h, dtype=np.float32)
        fade = np.clip((990 - ys) / 110, 0, 1)
        spr.alpha *= fade[:, None]
        spr.glow = (spr.glow.astype(np.float32) * fade[:, None, None]).astype(np.uint8)
    return spr


def face_on_torso(torso: Sprite, tx, ty, tscale, fsc):
    """Центр спрайта лица так, чтобы шея (y≈950 спрайта) ушла в ворот торса."""
    nx, ny = torso.anchor("neck", tx, ty, tscale)
    return nx, ny + 30 * tscale - (950 - FACE_H / 2) * fsc


# =========================================================================== #
# Живой глаз: склера, радужка, зрачок, веки, ресницы, блики
# =========================================================================== #
def _bez(p0, p1, p2, n=16):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def draw_eye(L: Layers, theme: Theme, cx, cy, s=1.0, t=0.0, pupil=0.42, open_=1.0, wide=0.0, look=(0.0, 0.0),
             veins=0.4, side=1, lashes=True, glow=True, wet=1.0):
    """Глаз шириной 120*s px. side=+1 правый (наружный угол справа), −1 левый."""
    ew = 120 * s
    eh = 50 * s * (1 + 0.35 * wide)
    op = clamp(open_)
    if op < 0.12:
        # закрытый глаз: дуга века с ресницами вниз
        pts = _bez((cx - ew / 2, cy), (cx, cy + eh * 0.25), (cx + ew / 2, cy))
        L.d.line(pts, fill=(32, 20, 24, 255), width=max(2, int(4 * s)))
        if lashes:
            for i in range(3, len(pts) - 3, 2):
                x, y = pts[i]
                L.d.line([(x, y), (x + (i - 8) * 0.5 * s, y + 8 * s)], fill=(25, 18, 20, 220), width=max(1, int(2 * s)))
        return
    top_y = cy - eh * 0.62 * op
    bot_y = cy + eh * 0.42 * op
    lc = (cx - ew / 2, cy + 2 * s)
    rc = (cx + ew / 2, cy - 1 * s)
    upper = _bez(lc, (cx - side * 0.06 * ew, top_y - eh * 0.25 * op), rc, 20)
    lower = _bez(rc, (cx + side * 0.08 * ew, bot_y + eh * 0.2 * op), lc, 20)
    almond = upper + lower

    pad = int(6 * s) + 4
    x0, y0 = int(cx - ew / 2) - pad, int(min(p[1] for p in almond)) - pad
    x1, y1 = int(cx + ew / 2) + pad, int(max(p[1] for p in almond)) + pad
    tw, th = max(4, x1 - x0), max(4, y1 - y0)
    tile = Image.new("RGB", (tw, th), (205, 192, 192))
    td = ADraw(tile, "RGBA")
    mk = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mk).polygon([(x - x0, y - y0) for x, y in almond], fill=255)
    lx, ly = cx - x0, cy - y0
    # затенение склеры к уголкам и сверху (тень века)
    for k in range(6):
        a = int(26 + k * 6)
        td.ellipse((lx - ew / 2 - 10 * s + k * 3 * s, ly - eh, lx - ew / 2 + (26 - k * 3) * s, ly + eh),
                   fill=(110, 80, 90, a))
        td.ellipse((lx + ew / 2 - (26 - k * 3) * s, ly - eh, lx + ew / 2 + 10 * s - k * 3 * s, ly + eh),
                   fill=(110, 80, 90, a))
    # прожилки
    rv = np.random.default_rng(int(cx) * 7 + int(cy))
    for k in range(int(4 + 10 * veins)):
        sx_ = lx - ew / 2 + 4 * s if k % 2 else lx + ew / 2 - 4 * s
        dirx = 1 if k % 2 else -1
        pts = [(sx_, ly + rv.uniform(-eh * 0.3, eh * 0.3))]
        for _ in range(5):
            pts.append((pts[-1][0] + dirx * rv.uniform(4, 9) * s, pts[-1][1] + rv.uniform(-3, 3) * s))
        td.line(pts, fill=(176, 58, 92, int(70 + 120 * veins)), width=max(1, int(1.3 * s)))
    # радужка
    ri = 0.23 * ew
    ix = lx + look[0] * ew * 0.18
    iy = ly - 0.04 * eh + look[1] * eh * 0.15
    td.ellipse((ix - ri, iy - ri, ix + ri, iy + ri), fill=(62, 54, 60, 255))
    rr = np.random.default_rng(3)
    for k in range(60):
        a = k / 60 * 2 * math.pi + rr.uniform(-0.03, 0.03)
        r0 = ri * (pupil * 0.95)
        c = int(rr.uniform(80, 140))
        td.line([(ix + math.cos(a) * r0, iy + math.sin(a) * r0),
                 (ix + math.cos(a) * ri * 0.92, iy + math.sin(a) * ri * 0.92)],
                fill=(c, c - 12, c - 2, 120), width=max(1, int(1.2 * s)))
    td.ellipse((ix - ri * 0.62, iy - ri * 0.62, ix + ri * 0.62, iy + ri * 0.62),
               outline=theme.mix((150, 140, 150), 0.6) + (90,), width=max(1, int(1.5 * s)))
    td.ellipse((ix - ri, iy - ri, ix + ri, iy + ri), outline=(20, 16, 20, 255), width=max(2, int(2.5 * s)))
    rp = ri * pupil
    td.ellipse((ix - rp, iy - rp, ix + rp, iy + rp), fill=(6, 4, 6, 255))
    # тень верхнего века на яблоке
    for k in range(5):
        hh = eh * (0.42 - k * 0.07)
        td.rectangle((0, 0, tw, int((ly - eh * 0.62 * op) + hh)), fill=(30, 18, 24, 34))
    # блики (ключ + контровой акцента)
    cr = max(2, ri * 0.17)
    td.ellipse((ix - ri * 0.38 - cr, iy - ri * 0.4 - cr, ix - ri * 0.38 + cr, iy - ri * 0.4 + cr),
               fill=(255, 255, 255, int(235 * wet)))
    cr2 = max(1.5, ri * 0.09)
    td.ellipse((ix + ri * 0.42 - cr2, iy + ri * 0.18 - cr2, ix + ri * 0.42 + cr2, iy + ri * 0.18 + cr2),
               fill=theme.neon + (230,))
    L.base.paste(tile, (x0, y0), mk)
    if glow:
        gx, gy = x0 + ix + ri * 0.42, y0 + iy + ri * 0.18
        L.g.ellipse((gx - cr2 * 3, gy - cr2 * 3, gx + cr2 * 3, gy + cr2 * 3), fill=theme.neon + (160,))
    # веки
    lw = max(2, int(5 * s))
    L.d.line(upper, fill=(30, 18, 22, 255), width=lw, joint="curve")
    L.d.line(lower, fill=(120, 82, 84, 200), width=max(1, int(2 * s)), joint="curve")
    wet_line = [(x, y - 1.5 * s) for x, y in lower[3:-3]]
    L.d.line(wet_line, fill=(255, 235, 235, int(110 * wet)), width=max(1, int(1.2 * s)))
    # складка века над глазом
    crease = _bez((cx - ew * 0.45, cy - eh * 0.45), (cx, top_y - eh * 0.55 * (1 + wide)), (cx + ew * 0.48, cy - eh * 0.5))
    L.d.line(crease, fill=(60, 36, 40, 120), width=max(1, int(2.2 * s)))
    if lashes:
        n = len(upper)
        for i in range(2, n - 1):
            x, y = upper[i]
            u = (i - n / 2) / n
            L.d.line([(x, y), (x + u * 14 * s + side * 2 * s, y - (7 + 4 * (1 - abs(u) * 2)) * s)],
                     fill=(18, 12, 14, 230), width=max(1, int(1.6 * s)))
        for i in range(3, len(lower) - 3, 2):
            x, y = lower[i]
            L.d.line([(x, y), (x + (i - 10) * 0.3 * s, y + 4 * s)], fill=(40, 26, 28, 150), width=max(1, int(1 * s)))


def draw_sweat(L: Layers, pts, s=1.0, t=0.0, k=1.0):
    """Капли пота с бликом; медленно сползают."""
    for i, (x, y) in enumerate(pts):
        if hash01(i, 7) > k:
            continue
        dy = ((t * (6 + 10 * hash01(i, 3)) + 40 * hash01(i, 5)) % 40) * s
        r = (4 + 4 * hash01(i, 9)) * s
        yy = y + dy
        L.d.ellipse((x - r, yy - r * 1.3, x + r, yy + r), fill=(220, 200, 205, 70))
        L.d.ellipse((x - r * 0.4, yy - r * 0.9, x + r * 0.1, yy - r * 0.3), fill=(255, 255, 255, 200))


# =========================================================================== #
# Спальня: человек лежит в кровати (общий план, вид сбоку)
# =========================================================================== #
BED_W, BED_H = 1000, 600


def _profile_head(cx, cy, r, rot=-90):
    """Профиль головы, смотрящий вправо; rot −90 = лицом вверх."""
    base = [(-10, -75), (30, -72), (58, -56), (72, -32), (77, -14), (70, -5), (78, 6), (99, 29), (84, 35),
            (85, 44), (80, 50), (84, 58), (75, 66), (78, 80), (60, 90), (30, 86), (12, 78), (0, 96),
            (-40, 92), (-62, 60), (-74, 20), (-70, -25), (-50, -58)]
    a = math.radians(rot)
    out = []
    for x, y in base:
        x, y = x * r / 75, y * r / 75
        out.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    eye = (66 * r / 75, -6 * r / 75)
    e = (cx + eye[0] * math.cos(a) - eye[1] * math.sin(a), cy + eye[0] * math.sin(a) + eye[1] * math.cos(a))
    return out, e


@lru_cache(maxsize=4)
def bed_sprite(theme: Theme, gaunt: bool = False) -> Sprite:
    w, h = BED_W, BED_H
    cv = Canvas2x(w, h)
    head_c = (215, 300)
    head_pts, eye = _profile_head(*head_c, 74, rot=-90)
    frame = cv.mask(lambda d, s: (d.rounded_rectangle([v * s for v in (40, 140, 96, 560)], int(14 * s), fill=255),
                                  d.rectangle([v * s for v in (80, 420, 980, 470)], fill=255),
                                  d.rectangle([v * s for v in (900, 300, 950, 560)], fill=255)))
    matt = cv.mask(lambda d, s: d.rounded_rectangle([v * s for v in (90, 330, 960, 430)], int(24 * s), fill=255))
    pillow = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(
        [(104, 300), (180, 268), (300, 262), (344, 300), (330, 348), (200, 356), (110, 344)], 8), s), fill=255))
    head = cv.mask(lambda d, s: d.polygon(scale_pts(head_pts, s), fill=255))
    neck = cv.mask(lambda d, s: d.polygon(scale_pts([(250, 290), (300, 282), (316, 336), (250, 340)], s), fill=255))
    chest_h = 22 if gaunt else 40
    blanket = catmull([(282, 300), (340, 300 - chest_h), (430, 300 - chest_h - 6), (520, 296), (610, 300),
                       (700, 268), (770, 290), (860, 286), (905, 264), (940, 300), (958, 360), (962, 470),
                       (940, 500), (300, 500), (282, 420)], 8)
    blk = cv.mask(lambda d, s: d.polygon(scale_pts(blanket, s), fill=255))
    arm = cv.mask(lambda d, s: d.line(scale_pts(catmull([(320, 300), (420, 292), (520, 300)], 5, closed=False), s),
                                      fill=255, width=int(44 * s), joint="curve"))
    hand = cv.mask(lambda d, s: (d.ellipse([v * s for v in ell(548, 302, 34, 22)], fill=255),
                                 d.line(scale_pts([(560, 296), (600, 300)], s), fill=255, width=int(13 * s)),
                                 d.line(scale_pts([(560, 308), (596, 314)], s), fill=255, width=int(12 * s))))
    skin = skin_color(theme)
    parts = [
        (frame, shade(frame, (60, 42, 36), rim=theme.neon, ambient=0.35, key=0.6, tex=0.45, seed=2)),
        (matt, shade(matt, (70, 68, 80), rim=theme.neon, ambient=0.35, key=0.55, tex=0.2, seed=4)),
        (pillow, shade(pillow, (120, 116, 132), rim=theme.neon, ambient=0.35, key=0.75, tex=0.2, seed=6)),
        (neck, shade(neck, tuple(c * 0.75 for c in skin), ambient=0.3, key=0.6)),
        (head, shade(head, skin, rim=theme.neon, rim_side=1, ambient=0.3, key=0.9, spec=0.15, tex=0.12)),
        (blk, shade(blk, (58, 54, 76), rim=theme.neon, rim_side=1, ambient=0.4, key=0.7, tex=0.3, seed=8)),
        (arm, shade(arm, SHIRT, rim=theme.neon, ambient=0.45, key=0.6, tex=0.25)),
        (hand, shade(hand, skin, rim=theme.neon, ambient=0.3, key=0.8, tex=0.1)),
    ]

    def details(d, ad):
        # волосы на затылке
        hx, hy = head_c
        d.chord((hx - 80, hy - 20, hx + 70, hy + 80), 20, 200, fill=(28, 22, 24, 240))
        for i in range(30):
            a = math.radians(30 + i * 5)
            d.line([(hx - 5 + math.cos(a) * 40, hy + 30 + math.sin(a) * 30),
                    (hx - 5 + math.cos(a) * 74, hy + 30 + math.sin(a) * 52)], fill=(50, 42, 44, 160), width=2)
        # складки одеяла
        r = np.random.default_rng(4)
        for i in range(14):
            x = 320 + i * 45 + r.uniform(-10, 10)
            d.line(catmull([(x, 310 + r.uniform(0, 20)), (x + 18, 380), (x + 6, 470)], 5, closed=False),
                   fill=(26, 24, 36, 150), width=3)
        # шов на подушке
        d.line(catmull([(110, 330), (200, 346), (330, 336)], 6, closed=False), fill=(70, 66, 82, 180), width=2)
        # годовые кольца на изголовье
        for k in range(6):
            d.line([(50 + k * 7, 150), (52 + k * 7, 550)], fill=(30, 20, 16, 120), width=2)
        # бровь, губы — профиль
        a = eye
        d.line([(a[0] - 10, a[1] - 14), (a[0] + 12, a[1] - 16)], fill=(36, 28, 28, 230), width=4)

    anchors = {"eye": eye, "head": head_c, "chest": (430, 260), "hand": (560, 300)}
    return sprite_from(w, h, parts, theme, details=details, anchors=anchors, outline_w=3, glow_w=8)


def draw_side_eye(L, x, y, s, open_=1.0, theme=None):
    """Глаз в профиль (лежащий человек): белый «лепесток» с тёмной точкой."""
    if open_ < 0.15:
        L.d.line([(x - 10 * s, y), (x + 10 * s, y + 2 * s)], fill=(30, 20, 22, 255), width=max(2, int(3 * s)))
        return
    L.d.polygon([(x - 11 * s, y), (x, y - 7 * s * open_), (x + 10 * s, y), (x, y + 5 * s * open_)],
                fill=(230, 220, 220, 255))
    L.d.ellipse((x - 4 * s, y - 4 * s, x + 4 * s, y + 4 * s), fill=(20, 14, 16, 255))
    L.d.line([(x - 11 * s, y), (x, y - 7 * s * open_), (x + 10 * s, y)], fill=(25, 15, 18, 255),
             width=max(2, int(2.5 * s)))
    if theme is not None:
        L.g.ellipse((x - 5 * s, y - 5 * s, x + 5 * s, y + 5 * s), fill=theme.neon + (120,))


# =========================================================================== #
# Торс анфас (средний план) + руки, которые «застёгивают пуговицы»
# =========================================================================== #
TORSO_W, TORSO_H = 1000, 1000


@lru_cache(maxsize=4)
def torso_sprite(theme: Theme, gaunt: bool = False) -> Sprite:
    w, h = TORSO_W, TORSO_H
    cv = Canvas2x(w, h)
    sw = 0.92 if gaunt else 1.0
    body_pts = catmull([(500 - 370 * sw, 260), (500 - 280 * sw, 170), (500 - 110, 120), (500 + 110, 120),
                        (500 + 280 * sw, 170), (500 + 370 * sw, 260), (500 + 400 * sw, 1040),
                        (500 - 400 * sw, 1040)], 8)
    body = cv.mask(lambda d, s: d.polygon(scale_pts(body_pts, s), fill=255))
    vneck = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(
        [(420, 118), (500, 150), (580, 118), (548, 330), (500, 470), (452, 330)], 6), s), fill=255))
    skin = skin_color(theme)
    body_c = shade(body, SHIRT, rim=theme.neon, rim_side=1, ambient=0.42, key=0.7, tex=0.3, seed=12)
    # тонкая полоска пижамы (чуть изгибается по объёму)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bend = 18 * np.sin((yy / h) * math.pi) * ((xx - 500) / 500)
    stripe = (((xx + bend) % 46) < 3.5).astype(np.float32)
    lighten(body_c, blur(stripe, 0.8), 0.13, col=(130, 120, 160))
    chest_c = shade(vneck, tuple(c * 0.9 for c in skin), rim=theme.neon, ambient=0.3, key=0.85, tex=0.14,
                    spec=0.12, bulge=0.5)
    if gaunt:  # ключицы и грудина
        for sx in (-1, 1):
            cl = blur(cv.mask(lambda d, s, sx=sx: d.line(scale_pts(catmull(
                [(500 + sx * 20, 180), (500 + sx * 60, 168), (500 + sx * 100, 176)], 5, closed=False), s),
                fill=255, width=int(7 * s))), 3)
            darken(chest_c, cl, 0.5)
        st = blur(cv.mask(lambda d, s: d.line(scale_pts([(500, 200), (500, 420)], s), fill=255, width=int(9 * s))), 5)
        darken(chest_c, st, 0.3)
    collar = cv.mask(lambda d, s: (d.polygon(scale_pts([(410, 112), (300, 170), (360, 250), (452, 330)], s), fill=255),
                                   d.polygon(scale_pts([(590, 112), (700, 170), (640, 250), (548, 330)], s), fill=255)))
    col_c = shade(collar, tuple(c * 1.2 for c in SHIRT), rim=theme.neon, ambient=0.5, key=0.7, tex=0.2)
    parts = [(body, body_c), (vneck, chest_c), (collar, col_c)]

    def details(d, ad):
        r = np.random.default_rng(12)
        for i in range(16):  # складки ткани
            x = r.uniform(170, 830)
            y = r.uniform(380, 900)
            d.line(catmull([(x, y), (x + r.uniform(-30, 30), y + 60), (x + r.uniform(-20, 20), y + 130)], 5,
                           closed=False), fill=(22, 20, 30, 140), width=int(r.uniform(2, 5)))
        # планка без пуговиц: только пустые петли
        for k in range(5):
            y = 500 + k * 95
            d.line([(488, y), (512, y)], fill=(18, 16, 22, 255), width=4)
        d.line([(500, 470), (500, 1000)], fill=(24, 22, 32, 200), width=3)

    anchors = {"neck": (500, 120), "chest": (500, 330), "heart": (560, 380), "lungL": (380, 360),
               "lungR": (620, 360)}
    # контур без горизонтали на шее: колонна шеи доходит до верхнего края спрайта
    neck_col = np.zeros((h, w), np.float32)
    neck_col[0:150, 440:561] = 1.0
    om = np.maximum.reduce([body, vneck, collar, neck_col])
    spr = sprite_from(w, h, parts, theme, details=details, anchors=anchors, outline_w=3, glow_w=6,
                      glow_alpha=0.6, outline_mask=om)
    spr.alpha[:108] = 0          # боковины колонны шеи не видны: шея лица ложится сверху
    spr.glow[:108] = 0
    return spr


def _finger(d, s, base, ang, lens, curls, width):
    pts = [base]
    a = ang
    for ln, c in zip(lens, curls):
        a += c
        pts.append((pts[-1][0] + math.cos(a) * ln, pts[-1][1] + math.sin(a) * ln))
    d.line(scale_pts(pts, s), fill=255, width=int(width * s), joint="curve")
    for i, p in enumerate(pts):
        r = width * (0.5 - 0.06 * i) * s
        d.ellipse((p[0] * s - r, p[1] * s - r, p[0] * s + r, p[1] * s + r), fill=255)
    return pts


@lru_cache(maxsize=16)
def arm_sprite(theme: Theme, side: int, pose: int, gaunt: bool = False) -> Sprite:
    """Предплечье в рукаве + кисть у груди. side −1 левая (на экране слева), +1 правая.
    pose 0..3: фазы «застёгивания» (щипок открыт/закрыт)."""
    w, h = TORSO_W, TORSO_H
    cv = Canvas2x(w, h)
    mx = lambda x: 500 + side * (x - 500)  # noqa: E731
    elbow = (mx(800), 760)
    wrist = (mx(610), 560 - pose * 6)
    sleeve = cv.mask(lambda d, s: d.line(scale_pts([elbow, wrist], s), fill=255, width=int((96 if not gaunt else 84) * s)))
    u = np.array([wrist[0] - elbow[0], wrist[1] - elbow[1]], float)
    u /= np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    pinch = [0.0, 0.35, 0.8, 0.45][pose]
    fingers_info = []

    def hand(d, s):
        wx, wy = wrist
        pw = 62
        k1 = (wx + u[0] * 70 + v[0] * pw * 0.5, wy + u[1] * 70 + v[1] * pw * 0.5)
        k2 = (wx + u[0] * 76 - v[0] * pw * 0.5, wy + u[1] * 76 - v[1] * pw * 0.5)
        d.polygon(scale_pts([(wx + v[0] * pw * 0.42, wy + v[1] * pw * 0.42), k1, k2,
                             (wx - v[0] * pw * 0.42, wy - v[1] * pw * 0.42)], s), fill=255)
        base_ang = math.atan2(u[1], u[0])
        fingers_info.clear()
        for i in range(4):
            fb = (lerp(k1[0], k2[0], i / 3), lerp(k1[1], k2[1], i / 3))
            curl = (0.5 + 0.45 * pinch) * (1 + i * 0.25) * -side * 0.9
            if i == 0:
                curl = (0.35 + 0.6 * pinch) * -side
            lens = [30 - i * 2, 22 - i * 2, 17 - i * 2]
            fingers_info.append(_finger(d, s, fb, base_ang + side * 0.1 * (i - 1.5), lens,
                                        [curl * 0.3, curl * 0.6, curl * 0.6], 17 - i * 1.2))
        tb = (wx + u[0] * 20 + v[0] * pw * 0.55 * -side * -1, wy + u[1] * 20 + v[1] * pw * 0.55 * -side * -1)
        t_ang = base_ang + side * (0.9 - 0.7 * pinch)
        fingers_info.append(_finger(d, s, tb, t_ang, [30, 26], [-side * 0.2, -side * (0.3 + 0.4 * pinch)], 19))

    hmask = cv.mask(hand)  # заодно заполняет fingers_info (координаты в 1×)
    skin = skin_color(theme)
    parts = [(sleeve, shade(sleeve, SHIRT, rim=theme.neon, rim_side=side, ambient=0.45, key=0.65, tex=0.3)),
             (hmask, shade(hmask, skin, rim=theme.neon, rim_side=side, ambient=0.32, key=0.9, tex=0.12, spec=0.12))]
    tips = [f[-1] for f in fingers_info]

    def details(d, ad):
        for f in fingers_info:  # ногти и складки суставов
            if len(f) >= 3:
                x, y = f[-1]
                d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(220, 190, 185, 150))
                for p in f[1:-1]:
                    d.line([(p[0] - 5, p[1] - 3), (p[0] + 5, p[1] + 3)], fill=(90, 60, 60, 140), width=2)
        # сухожилия на тыльной стороне
        wx, wy = wrist
        for k in (-1, 0, 1):
            d.line([(wx + v[0] * 12 * k, wy + v[1] * 12 * k),
                    (wx + u[0] * 60 + v[0] * 20 * k, wy + u[1] * 60 + v[1] * 20 * k)], fill=(120, 90, 90, 90), width=2)
        # манжета
        d.line([(wrist[0] - v[0] * 48, wrist[1] - v[1] * 48), (wrist[0] + v[0] * 48, wrist[1] + v[1] * 48)],
               fill=(20, 18, 26, 255), width=8)

    anchors = {"pinch": tips[0] if tips else wrist, "thumb": tips[-1] if tips else wrist, "wrist": wrist}
    return sprite_from(w, h, parts, theme, details=details, anchors=anchors, outline_w=2, glow_w=6)


# =========================================================================== #
# Голова в профиль с мозгом (рентген)
# =========================================================================== #
PROF_W, PROF_H = 1000, 1100


@lru_cache(maxsize=4)
def brain_sprite(theme: Theme) -> Sprite:
    """Тёмный силуэт головы с белым контуром; внутри — мозг из неоновых извилин."""
    w, h = PROF_W, PROF_H
    cv = Canvas2x(w, h)
    pts, eye = _profile_head(470, 500, 330, rot=0)
    head = cv.mask(lambda d, s: d.polygon(scale_pts(catmull(pts, 6), s), fill=255))
    head_c = shade(head, (34, 26, 40), rim=theme.neon, rim_side=1, ambient=0.6, key=0.35, tex=0.25, seed=17)
    rgb, alpha, glow, _ = compose_parts(w, h, [(head, head_c)], theme, outline_w=3, glow_w=9)
    im = Image.fromarray(rgb.astype(np.uint8))
    gim = Image.fromarray(np.clip(glow, 0, 255).astype(np.uint8))
    d = ADraw(im, "RGBA")
    g = ADraw(gim, "RGBA")
    # мозг
    brain = catmull([(300, 300), (420, 220), (580, 220), (700, 290), (760, 400), (740, 520), (650, 600),
                     (560, 640), (420, 660), (300, 620), (220, 520), (225, 390)], 10)
    cereb = catmull([(300, 620), (400, 660), (430, 720), (360, 770), (270, 740), (240, 670)], 8)
    stem = [(440, 640), (480, 640), (500, 820), (520, 980), (440, 980), (440, 820)]
    d.polygon(brain, fill=(52, 36, 66, 230))
    d.polygon(cereb, fill=(46, 32, 58, 230))
    d.polygon(stem, fill=(40, 30, 50, 230))
    bm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(bm).polygon(brain, fill=255)
    # извилины: случайные блуждающие кривые внутри маски мозга
    gy = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gy)
    r = np.random.default_rng(23)
    for _ in range(46):
        x, y = r.uniform(250, 740), r.uniform(240, 640)
        a = r.uniform(0, 2 * math.pi)
        p = [(x, y)]
        for _k in range(9):
            a += r.uniform(-1.3, 1.3)
            x += math.cos(a) * 22
            y += math.sin(a) * 22
            p.append((x, y))
        gd.line(catmull(p, 4, closed=False), fill=(255, 255, 255, 255), width=4)
    gmask = Image.composite(gy, Image.new("RGBA", (w, h), (0, 0, 0, 0)), bm)
    gl_a = np.asarray(gmask, np.float32)[..., 3:4] / 255.0
    arr = np.asarray(im, np.float32)
    arr = arr * (1 - gl_a * 0.55) + np.array(theme.neon, np.float32) * 0.55 * gl_a * 0.9 + 255 * gl_a * 0.2
    garr = np.asarray(gim, np.float32) + np.array(theme.neon, np.float32) * gl_a * 0.55
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    gim = Image.fromarray(np.clip(garr, 0, 255).astype(np.uint8))
    d = ADraw(im, "RGBA")
    g = ADraw(gim, "RGBA")
    d.line(brain + [brain[0]], fill=(255, 255, 255, 230), width=3)
    g.line(brain + [brain[0]], fill=theme.neon + (255,), width=8)
    for k in range(5):
        y = 650 + k * 22
        d.arc((250, y - 40, 420, y + 30), 10, 170, fill=theme.neon + (150,), width=2)
    d.line(cereb + [cereb[0]], fill=(255, 255, 255, 200), width=2)
    d.line(stem[:3], fill=(255, 255, 255, 140), width=2)
    # глаз профиля (закрыть нельзя: он открыт)
    ex, ey = eye
    d.polygon([(ex - 22, ey), (ex, ey - 13), (ex + 16, ey), (ex, ey + 9)], fill=(220, 210, 215, 255))
    d.ellipse((ex - 6, ey - 6, ex + 6, ey + 6), fill=(10, 6, 10, 255))
    anchors = {"thalamus": (505, 450), "eye": eye, "brain": (490, 430)}
    return Sprite(np.asarray(im, np.float32), alpha, np.asarray(gim, np.float32), anchors=anchors)


# =========================================================================== #
# Кожа вокруг глаза для сверхкрупного плана
# =========================================================================== #
@lru_cache(maxsize=2)
def eye_ecu_skin(theme: Theme) -> Sprite:
    """Кожа вокруг глаза на весь кадр (холст выше экрана, чтобы при наезде не было краёв)."""
    w, h, oy = 1080, 2000, 500
    cv = Canvas2x(w, h)
    full = np.ones((h, w), np.float32)
    skin = skin_color(theme)
    col = shade(cv.mask(lambda d, s: d.ellipse((-400 * s, -300 * s, 1480 * s, 2300 * s), fill=255)), skin,
                rim=theme.neon, ambient=0.36, key=0.9, tex=0.22, seed=44, spec=0.2, cool=(236, 230, 238))
    # бровь
    brow = cv.mask(lambda d, s: d.line(scale_pts(catmull([(140, 230 + oy), (420, 150 + oy), (760, 160 + oy),
                                                          (980, 250 + oy)], 8, closed=False), s), fill=255,
                                       width=int(70 * s), joint="curve"))
    noise = tex_noise(h, w, 61, 0.3)
    paint(col, blur(brow, 3) * (0.5 + 0.5 * (noise > 0.45)), (40, 30, 30), 0.92)
    # глазница, синяк, мешок
    darken(col, blur(cv.mask(lambda d, s: d.ellipse([v * s for v in ell(540, 520 + oy, 420, 230)], fill=255)), 50),
           0.35)
    paint(col, blur(cv.mask(lambda d, s: d.ellipse([v * s for v in ell(560, 760 + oy, 380, 90)], fill=255)), 36),
          (80, 52, 96), 0.55)
    darken(col, blur(cv.mask(lambda d, s: d.arc([v * s for v in ell(560, 700 + oy, 360, 160)], 20, 160, fill=255,
                                                 width=int(10 * s))), 6), 0.4)
    # поры
    rng = np.random.default_rng(8)
    pores = (rng.random((h, w)) > 0.985).astype(np.float32)
    darken(col, blur(pores, 0.8), 0.5)
    rgb, alpha, glow, _ = compose_parts(w, h, [(full, col)], theme, outline_w=0)
    return Sprite(rgb, alpha, glow, anchors={"eye": (540, 520 + oy)})


# =========================================================================== #
# Кожа крупно (без глаза) и раскрытая ладонь — для эпизодов про кожные симптомы
# =========================================================================== #
@lru_cache(maxsize=2)
def skin_closeup(theme: Theme) -> Sprite:
    """Участок кожи на весь кадр: объём, поры, мелкие складки и пушковые волоски."""
    w, h = 1080, 2000
    cv = Canvas2x(w, h)
    full = np.ones((h, w), np.float32)
    skin = skin_color(theme)
    col = shade(cv.mask(lambda d, s: d.ellipse((-500 * s, -400 * s, 1580 * s, 2400 * s), fill=255)), skin,
                rim=theme.neon, ambient=0.40, key=0.85, tex=0.28, seed=71, spec=0.08, cool=(236, 230, 238))
    rng = np.random.default_rng(3)
    for _ in range(26):   # кожный рисунок: пологие складки
        x, y = rng.uniform(-100, w + 100), rng.uniform(0, h)
        a = rng.uniform(-0.5, 0.5)
        pts = [(x + math.cos(a) * k * 90, y + math.sin(a) * k * 90 + rng.uniform(-6, 6)) for k in range(-4, 5)]
        fold = blur(cv.mask(lambda d, s, pts=pts: d.line(scale_pts(catmull(pts, 4, closed=False), s), fill=255,
                                                          width=int(3 * s))), 2.5)
        darken(col, fold, 0.10)
    pores = (rng.random((h, w)) > 0.982).astype(np.float32)
    darken(col, blur(pores, 0.9), 0.45)
    rgb, alpha, glow, _ = compose_parts(w, h, [(full, col)], theme, outline_w=0)
    im = Image.fromarray(rgb.astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    for _ in range(160):  # пушковые волоски
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(0.3, 1.2)
        ln = rng.uniform(14, 34)
        d.line([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)], fill=(70, 50, 44, 90), width=1)
    return Sprite(np.asarray(im, np.float32), alpha, glow, anchors={"c": (540, 1000)})


@lru_cache(maxsize=4)
def palm_sprite(theme: Theme, side: int = 1) -> Sprite:
    """Раскрытая ладонь (вид на ладонь), side=-1 — зеркальная (левая)."""
    w, h = 900, 1300
    cv = Canvas2x(w, h)
    fingers = [((372, 640), (332, 300), 84), ((462, 612), (452, 232), 88), ((552, 626), (574, 276), 82),
               ((630, 668), (690, 420), 70)]

    def shape(d, s):
        d.polygon(scale_pts(catmull([(360, 1300), (330, 1060), (300, 860), (318, 680), (420, 610), (560, 614),
                                     (660, 660), (690, 820), (660, 1020), (610, 1300)], 8), s), fill=255)
        for (x0, y0), (x1, y1), wd in fingers:
            d.line(scale_pts([(x0, y0), (x1, y1)], s), fill=255, width=int(wd * s))
            d.ellipse([v * s for v in ell(x1, y1, wd / 2, wd / 2)], fill=255)
        d.line(scale_pts([(360, 930), (238, 790), (180, 660)], s), fill=255, width=int(96 * s), joint="curve")
        d.ellipse([v * s for v in ell(180, 660, 48, 48)], fill=255)

    m = cv.mask(shape)
    skin = skin_color(theme, 1.05)
    col = shade(m, skin, rim=theme.neon, rim_side=1, ambient=0.38, key=0.85, tex=0.16, seed=81, spec=0.06,
                cool=(236, 230, 238))
    # ладонные линии и сгибы пальцев
    lines = [[(300, 820), (420, 790), (560, 800), (690, 840)], [(318, 890), (430, 900), (540, 940)],
             [(330, 880), (380, 980), (420, 1100), (440, 1220)]]
    for pts in lines:
        ln = blur(cv.mask(lambda d, s, pts=pts: d.line(scale_pts(catmull(pts, 6, closed=False), s), fill=255,
                                                         width=int(5 * s))), 2)
        darken(col, ln, 0.35)
    for (x0, y0), (x1, y1), wd in fingers:
        for k in (0.35, 0.65):
            cx_, cy_ = lerp(x0, x1, k), lerp(y0, y1, k)
            cr = blur(cv.mask(lambda d, s, cx_=cx_, cy_=cy_, wd=wd: d.line(
                scale_pts([(cx_ - wd * 0.35, cy_), (cx_ + wd * 0.35, cy_)], s), fill=255, width=int(3 * s))), 1.5)
            darken(col, cr, 0.3)
    spr = sprite_from(w, h, [(m, col)], theme, anchors={"palm": (490, 860), "thumb": (190, 680)},
                      outline_w=3, glow_w=7)
    if side < 0:
        spr = Sprite(spr.rgb[:, ::-1].astype(np.float32), spr.alpha[:, ::-1], spr.glow[:, ::-1].astype(np.float32),
                     anchors={k: (w - x, y) for k, (x, y) in spr.anchors.items()})
    return spr
